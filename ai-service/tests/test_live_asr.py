import json
import shutil
import wave
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.core.config import AISettings, ai_settings
from app.live_asr.factory import build_asr_engine
from app.live_asr.fake import FakeAsrEngine, FakeAsrStream
from app.live_asr.pcm import s16le_to_float32
from app.live_asr.session_registry import SessionRegistry
from app.live_asr.sherpa import ModelFilesMissingError, SherpaAsrEngine
from app.main import app

TOKEN = {"X-Service-Token": "test-service-token"}
SECOND_OF_PCM = (np.zeros(16000, dtype="<i2")).tobytes()


@pytest.fixture
def client():
    app.state.asr_engine = FakeAsrEngine()
    app.state.asr_sessions = SessionRegistry(2)
    yield TestClient(app)
    app.state.asr_engine = None


def test_fake_stream_emits_partials_then_a_final_every_four_words() -> None:
    stream = FakeAsrStream()
    updates = stream.accept(np.zeros(int(16000 * 2.56), dtype=np.float32))
    assert [u.kind for u in updates] == ["partial", "partial", "partial", "final"]
    assert updates[-1].text == "Từ1 từ2 từ3 từ4"
    assert updates[-1].start == 0.0
    assert updates[-1].end == pytest.approx(2.56)


def test_fake_stream_finish_flushes_the_pending_sentence() -> None:
    stream = FakeAsrStream()
    stream.accept(np.zeros(int(16000 * 1.3), dtype=np.float32))
    final = stream.finish()
    assert [u.text for u in final] == ["Từ1 từ2"]
    assert stream.finish() == []


def test_s16le_conversion_drops_a_trailing_odd_byte() -> None:
    samples = s16le_to_float32(np.array([0, 16384, -32768], dtype="<i2").tobytes() + b"\x01")
    assert samples.tolist() == [0.0, 0.5, -1.0]


def test_registry_enforces_its_limit_and_frees_slots() -> None:
    registry = SessionRegistry(1)
    assert registry.try_acquire()
    assert not registry.try_acquire()
    registry.release()
    assert registry.try_acquire()


def test_websocket_rejects_a_bad_service_token(client: TestClient) -> None:
    with pytest.raises(WebSocketDisconnect) as closed:
        with client.websocket_connect("/internal/live-asr", headers={"X-Service-Token": "wrong"}):
            pass
    assert closed.value.code == 1008


def test_websocket_streams_partial_and_final_text_then_done(client: TestClient) -> None:
    with client.websocket_connect("/internal/live-asr", headers=TOKEN) as socket:
        received = []
        for _ in range(3):
            socket.send_bytes(SECOND_OF_PCM)
        socket.send_text(json.dumps({"type": "finish"}))
        while True:
            message = socket.receive_json()
            received.append(message)
            if message["type"] == "done":
                break
    kinds = [m["type"] for m in received]
    assert kinds[-1] == "done"
    assert "partial" in kinds and "final" in kinds
    assert all(m["text"] for m in received if m["type"] in {"partial", "final"})


def test_websocket_reports_capacity_when_every_slot_is_busy(client: TestClient) -> None:
    app.state.asr_sessions = SessionRegistry(0)
    with client.websocket_connect("/internal/live-asr", headers=TOKEN) as socket:
        assert socket.receive_json()["code"] == "LIVE_CAPACITY"


def test_websocket_reports_an_unconfigured_engine(client: TestClient) -> None:
    app.state.asr_engine = None
    with client.websocket_connect("/internal/live-asr", headers=TOKEN) as socket:
        assert socket.receive_json()["code"] == "LIVE_ASR_UNAVAILABLE"


def test_websocket_rejects_an_oversized_frame(client: TestClient) -> None:
    with client.websocket_connect("/internal/live-asr", headers=TOKEN) as socket:
        socket.send_bytes(b"\x00" * (64 * 1024 + 2))
        assert socket.receive_json()["code"] == "FRAME_TOO_LARGE"


def test_websocket_releases_its_slot_after_disconnect(client: TestClient) -> None:
    with client.websocket_connect("/internal/live-asr", headers=TOKEN):
        assert app.state.asr_sessions.active == 1
    assert app.state.asr_sessions.active == 0


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is required to decode the draft audio")
def test_draft_transcribe_streams_finals_as_ndjson(client: TestClient, tmp_path: Path) -> None:
    key = "draft/tone.wav"
    path = Path(ai_settings.storage_root) / key
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(16000)
        handle.writeframes(np.zeros(16000 * 6, dtype="<i2").tobytes())
    ai_settings.audio_pipeline_engine = "mock"
    response = client.post("/audio/draft-transcribe", json={"storage_key": key}, headers=TOKEN)
    assert response.status_code == 200
    lines = [json.loads(line) for line in response.text.splitlines()]
    assert lines[-1] == {"type": "done"}
    finals = [line for line in lines if line["type"] == "final"]
    assert [f["text"] for f in finals][0] == "Từ1 từ2 từ3 từ4"
    assert app.state.asr_sessions.active == 0


def test_draft_transcribe_requires_the_service_token(client: TestClient) -> None:
    assert client.post("/audio/draft-transcribe", json={"storage_key": "a.wav"}).status_code == 401


def test_draft_transcribe_reports_capacity(client: TestClient) -> None:
    app.state.asr_sessions = SessionRegistry(0)
    response = client.post("/audio/draft-transcribe", json={"storage_key": "a.wav"}, headers=TOKEN)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "LIVE_CAPACITY"


def settings(**overrides) -> AISettings:
    return AISettings(_env_file=None, **overrides)


def test_factory_returns_none_without_model_files_outside_mock_mode() -> None:
    assert build_asr_engine(settings()) is None


def test_factory_uses_the_fake_engine_in_mock_mode() -> None:
    assert isinstance(build_asr_engine(settings(audio_pipeline_engine="mock")), FakeAsrEngine)


def test_factory_can_be_switched_off() -> None:
    assert build_asr_engine(settings(audio_pipeline_engine="mock", live_asr_engine="off")) is None


def test_factory_rejects_sherpa_without_model_files() -> None:
    with pytest.raises(ValueError, match="model files"):
        build_asr_engine(settings(live_asr_engine="sherpa"))


def test_sherpa_engine_names_the_missing_model_file(tmp_path: Path) -> None:
    with pytest.raises(ModelFilesMissingError, match="encoder.onnx"):
        SherpaAsrEngine(str(tmp_path / "encoder.onnx"), "d", "j", "t")
