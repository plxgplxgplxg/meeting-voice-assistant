from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager

import httpx
import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.agent.checkpoint import open_checkpointer
from app.agent.graph import build_graph
from app.agent.llm import build_chat_model
from app.agent.profiles import LIVE_PROFILE, MEETING_PROFILE, WORKSPACE_PROFILE
from app.agent.proofread import LlmProofreader
from app.agent.redaction_scan import LlmRedactionScanner
from app.agent.runner import AgentTurnRunner
from app.core.config import ai_settings
from app.core.errors import ProviderNotConfiguredError, ServiceError
from app.core.logging import configure_logging
from app.deps import build_embedder
from app.live_asr.factory import build_asr_engine
from app.live_asr.session_registry import SessionRegistry
from app.routers import agent, audio, embeddings, live_asr, rag

configure_logging(json_logs=ai_settings.is_production)
logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create process-wide resources once: HTTP client and embedding provider."""
    app.state.http = httpx.AsyncClient(timeout=60.0)
    app.state.embedder = build_embedder(app.state.http)
    app.state.embedder_error = None
    app.state.agent_runner = None
    app.state.agent_error = None
    app.state.asr_engine = build_asr_engine(ai_settings)
    app.state.asr_sessions = SessionRegistry(ai_settings.live_asr_max_sessions)

    async with AsyncExitStack() as stack:
        try:
            checkpointer = await stack.enter_async_context(
                open_checkpointer(ai_settings.agent_checkpoint_db_url)
            )
        except Exception:
            if ai_settings.is_production:
                raise
            logger.warning("agent_checkpointer_unavailable", exc_info=True)
            checkpointer = await stack.enter_async_context(open_checkpointer(""))
        try:
            model = build_chat_model()
            graph = build_graph(model, MEETING_PROFILE.tools, checkpointer, MEETING_PROFILE.system_prompt)
            workspace_graph = build_graph(
                model, WORKSPACE_PROFILE.tools, checkpointer, WORKSPACE_PROFILE.system_prompt
            )
            app.state.agent_runner = AgentTurnRunner(
                graph,
                ai_settings.agent_recursion_limit,
                LlmProofreader(model),
                LlmRedactionScanner(model),
                workspace_graph=workspace_graph,
                live_graph=build_graph(model, LIVE_PROFILE.tools, checkpointer, LIVE_PROFILE.system_prompt),
            )
        except ProviderNotConfiguredError as exc:
            app.state.agent_error = exc.message
        yield
    await app.state.http.aclose()


app = FastAPI(
    title=ai_settings.app_name,
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if ai_settings.is_production else "/docs",
    redoc_url=None,
    openapi_url=None if ai_settings.is_production else "/openapi.json",
)

@app.middleware("http")
async def bind_request_id(request: Request, call_next):
    """Bind the caller's X-Request-ID to the log context and echo it back."""
    request_id = request.headers.get("X-Request-ID", "")
    structlog.contextvars.clear_contextvars()
    if request_id:
        structlog.contextvars.bind_contextvars(request_id=request_id)
    response = await call_next(request)
    if request_id:
        response.headers["X-Request-ID"] = request_id
    return response


app.include_router(audio.router)
app.include_router(live_asr.router)
app.include_router(live_asr.ws_router)
app.include_router(embeddings.router)
app.include_router(rag.router)
app.include_router(agent.router)


@app.exception_handler(ServiceError)
async def handle_service_error(request: Request, exc: ServiceError) -> JSONResponse:
    """Map service errors to the standard error envelope."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message, "path": request.url.path}},
    )


def collect_degraded_reasons(request: Request) -> list[str]:
    """List why the service cannot fully serve requests, empty when healthy."""
    reasons: list[str] = []
    if not ai_settings.use_mock_engine:
        if not ai_settings.gladia_api_key:
            reasons.append("ASR provider not configured")
        if not ai_settings.llm_api_key:
            reasons.append("LLM provider not configured")
        if not ai_settings.openai_api_key:
            reasons.append("OpenAI embedding provider not configured")
    embedder_error = getattr(request.app.state, "embedder_error", None)
    if embedder_error:
        reasons.append(embedder_error)
    return reasons


def collect_unready_reasons(request: Request) -> list[str]:
    """List why the service cannot take traffic yet, empty when it is ready.

    Unlike degraded reasons (provider keys), these are process resources that must exist
    before any request can succeed.
    """
    reasons: list[str] = []
    state = request.app.state
    if getattr(state, "agent_runner", None) is None:
        reasons.append(getattr(state, "agent_error", None) or "Agent is not initialised")
    return reasons


@app.get("/health/live", tags=["Health"])
async def liveness() -> dict[str, str]:
    """Report that the process is running, without checking any resource."""
    return {"status": "healthy", "service": "ai-service"}


@app.get("/health/ready", tags=["Health"])
async def readiness(request: Request) -> JSONResponse:
    """Report whether the embedding model and agent are ready; 503 with reasons otherwise."""
    reasons = collect_unready_reasons(request)
    return JSONResponse(
        status_code=503 if reasons else 200,
        content={
            "status": "not_ready" if reasons else "ready",
            "service": "ai-service",
            "reasons": reasons,
        },
    )


@app.get("/health", tags=["Health"])
async def health_check(request: Request) -> dict[str, object]:
    """Health probe reporting ``degraded`` with reasons when a provider is unavailable."""
    reasons = collect_degraded_reasons(request)
    return {
        "status": "degraded" if reasons else "healthy",
        "service": "ai-service",
        "reasons": reasons,
        "llm_model": ai_settings.effective_llm_model,
        "agent_llm_model": ai_settings.effective_agent_model,
        "audio_pipeline_engine": ai_settings.audio_pipeline_engine,
    }
