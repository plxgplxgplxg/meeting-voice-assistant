"""Deterministic ASR engine for tests and the development mock mode."""

from __future__ import annotations

import numpy as np

from app.live_asr.protocols import SAMPLE_RATE, AsrUpdate

SECONDS_PER_WORD = 0.64
WORDS_PER_SENTENCE = 4


class FakeAsrStream:
    """Emits one numbered word per 0.64 s of audio and closes a sentence every four words."""

    def __init__(self) -> None:
        self._samples = 0
        self._words_emitted = 0
        self._sentence_words: list[str] = []
        self._sentence_start = 0.0

    def accept(self, pcm: np.ndarray) -> list[AsrUpdate]:
        """Advance the stream clock and emit the words that became due.

        Args:
            pcm: Audio samples; only their count matters.

        Returns:
            Partial updates for new words and a final update when a sentence completes.
        """
        self._samples += len(pcm)
        now = self._samples / SAMPLE_RATE
        updates: list[AsrUpdate] = []
        while (self._words_emitted + 1) * SECONDS_PER_WORD <= now:
            self._words_emitted += 1
            if not self._sentence_words:
                self._sentence_start = (self._words_emitted - 1) * SECONDS_PER_WORD
            self._sentence_words.append(f"từ{self._words_emitted}")
            end = self._words_emitted * SECONDS_PER_WORD
            text = " ".join(self._sentence_words)
            if len(self._sentence_words) >= WORDS_PER_SENTENCE:
                updates.append(AsrUpdate("final", text.capitalize(), self._sentence_start, end))
                self._sentence_words = []
            else:
                updates.append(AsrUpdate("partial", text, self._sentence_start, end))
        return updates

    def finish(self) -> list[AsrUpdate]:
        """Close the sentence in progress.

        Returns:
            A final update, or nothing when no words are pending.
        """
        if not self._sentence_words:
            return []
        text = " ".join(self._sentence_words).capitalize()
        update = AsrUpdate("final", text, self._sentence_start, self._samples / SAMPLE_RATE)
        self._sentence_words = []
        return [update]


class FakeAsrEngine:
    """Engine producing :class:`FakeAsrStream` sessions."""

    name = "fake"

    def new_stream(self) -> FakeAsrStream:
        """Open a fake session.

        Returns:
            A stream at time zero.
        """
        return FakeAsrStream()
