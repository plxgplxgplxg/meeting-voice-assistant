"""Streaming recognition with sherpa-onnx transducer models (Zipformer)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from app.live_asr.protocols import SAMPLE_RATE, AsrUpdate


class ModelFilesMissingError(RuntimeError):
    """Raised when a configured model file does not exist."""


def capitalize_sentence(text: str) -> str:
    """Upper-case the first letter of a sentence, lower-casing text a model emitted in capitals.

    Args:
        text: Recognised text, usually lower case (some models output upper case only).

    Returns:
        The text with its first character capitalised.
    """
    if text.isupper():
        text = text.lower()
    return text[:1].upper() + text[1:]


class SherpaAsrStream:
    """One sherpa-onnx online stream with sentence timing derived from the audio clock."""

    def __init__(self, recognizer: Any) -> None:
        """Open the stream.

        Args:
            recognizer: Shared ``sherpa_onnx.OnlineRecognizer``.
        """
        self._recognizer = recognizer
        self._stream = recognizer.create_stream()
        self._samples = 0
        self._sentence_start: float | None = None
        self._floor = 0.0
        self._last_text = ""

    def _read_text(self) -> str:
        result = self._recognizer.get_result(self._stream)
        text = result if isinstance(result, str) else getattr(result, "text", "")
        return " ".join(text.split())

    def _decode(self) -> None:
        while self._recognizer.is_ready(self._stream):
            self._recognizer.decode_stream(self._stream)

    def accept(self, pcm: np.ndarray) -> list[AsrUpdate]:
        """Feed audio, decode, and report partial text or a closed sentence.

        Args:
            pcm: Mono float32 samples at 16 kHz.

        Returns:
            A partial update when the text changed, a final update at a sentence endpoint.
        """
        self._stream.accept_waveform(SAMPLE_RATE, pcm.astype(np.float32, copy=False))
        self._samples += len(pcm)
        self._decode()
        now = self._samples / SAMPLE_RATE
        text = self._read_text()
        if text and self._sentence_start is None:
            self._sentence_start = max(self._floor, now - len(pcm) / SAMPLE_RATE)
        updates: list[AsrUpdate] = []
        if self._recognizer.is_endpoint(self._stream):
            if text:
                updates.append(self._close(text, now))
            else:
                self._recognizer.reset(self._stream)
            self._floor = now
            return updates
        if text and text != self._last_text:
            self._last_text = text
            updates.append(AsrUpdate("partial", capitalize_sentence(text), self._sentence_start or 0.0, now))
        return updates

    def finish(self) -> list[AsrUpdate]:
        """Signal the end of audio and flush the pending sentence.

        Returns:
            A final update when text was pending.
        """
        self._stream.input_finished()
        self._decode()
        text = self._read_text()
        now = self._samples / SAMPLE_RATE
        if not text:
            return []
        if self._sentence_start is None:
            self._sentence_start = self._floor
        return [self._close(text, now)]

    def _close(self, text: str, now: float) -> AsrUpdate:
        update = AsrUpdate("final", capitalize_sentence(text), self._sentence_start or 0.0, now)
        self._recognizer.reset(self._stream)
        self._sentence_start = None
        self._last_text = ""
        return update


class SherpaAsrEngine:
    """Loads one transducer model and hands out streams."""

    name = "sherpa"

    def __init__(
        self,
        encoder: str,
        decoder: str,
        joiner: str,
        tokens: str,
        num_threads: int = 2,
        decoding_method: str = "greedy_search",
        endpoint_silence_seconds: float = 0.8,
        max_utterance_seconds: float = 15.0,
    ) -> None:
        """Load the model.

        Args:
            encoder: Path of the encoder ONNX file.
            decoder: Path of the decoder ONNX file.
            joiner: Path of the joiner ONNX file.
            tokens: Path of ``tokens.txt``.
            num_threads: ONNX Runtime threads per decode call.
            decoding_method: ``greedy_search`` or ``modified_beam_search``.
            endpoint_silence_seconds: Trailing silence that closes a sentence.
            max_utterance_seconds: Longest sentence before a forced cut.

        Raises:
            ModelFilesMissingError: If any model file is missing.
        """
        for path in (encoder, decoder, joiner, tokens):
            if not Path(path).is_file():
                raise ModelFilesMissingError(f"ASR model file not found: {path}")
        import sherpa_onnx

        self._recognizer = sherpa_onnx.OnlineRecognizer.from_transducer(
            tokens=tokens,
            encoder=encoder,
            decoder=decoder,
            joiner=joiner,
            num_threads=num_threads,
            sample_rate=SAMPLE_RATE,
            feature_dim=80,
            decoding_method=decoding_method,
            enable_endpoint_detection=True,
            rule1_min_trailing_silence=max(endpoint_silence_seconds * 2, 1.6),
            rule2_min_trailing_silence=endpoint_silence_seconds,
            rule3_min_utterance_length=max_utterance_seconds,
        )

    def new_stream(self) -> SherpaAsrStream:
        """Open a session.

        Returns:
            A stream at time zero.
        """
        return SherpaAsrStream(self._recognizer)
