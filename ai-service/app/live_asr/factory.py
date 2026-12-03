"""Selection of the ASR engine from configuration."""

from __future__ import annotations

from pathlib import Path

import structlog

from app.core.config import AISettings
from app.live_asr.fake import FakeAsrEngine
from app.live_asr.protocols import AsrEngine
from app.live_asr.sherpa import SherpaAsrEngine

logger = structlog.get_logger(__name__)


def model_files_present(settings: AISettings) -> bool:
    """Whether every sherpa model file named in the settings exists.

    Args:
        settings: Service configuration.

    Returns:
        True when encoder, decoder, joiner and tokens are all readable files.
    """
    paths = (
        settings.live_asr_encoder,
        settings.live_asr_decoder,
        settings.live_asr_joiner,
        settings.live_asr_tokens,
    )
    return all(path and Path(path).is_file() for path in paths)


def build_asr_engine(settings: AISettings) -> AsrEngine | None:
    """Create the ASR engine, or None when none is configured.

    Args:
        settings: Service configuration.

    Returns:
        The sherpa engine when its model files exist, the fake engine in development mock mode
        or when forced, otherwise None (the live endpoints then report the engine unavailable).

    Raises:
        ValueError: If the fake engine is forced in production, or sherpa is forced without model files.
    """
    choice = settings.live_asr_engine
    if choice == "off":
        return None
    if choice == "fake" or (choice == "auto" and not model_files_present(settings) and settings.use_mock_engine):
        if settings.is_production:
            raise ValueError("The fake ASR engine is disabled in production.")
        return FakeAsrEngine()
    if choice == "sherpa" and not model_files_present(settings):
        raise ValueError("LIVE_ASR_ENGINE=sherpa but the model files are not configured or missing.")
    if not model_files_present(settings):
        logger.warning("live_asr_unavailable", reason="no model files configured")
        return None
    return SherpaAsrEngine(
        encoder=settings.live_asr_encoder,
        decoder=settings.live_asr_decoder,
        joiner=settings.live_asr_joiner,
        tokens=settings.live_asr_tokens,
        num_threads=settings.live_asr_num_threads,
        decoding_method=settings.live_asr_decoding_method,
        endpoint_silence_seconds=settings.live_asr_endpoint_silence_seconds,
        max_utterance_seconds=settings.live_asr_max_utterance_seconds,
    )
