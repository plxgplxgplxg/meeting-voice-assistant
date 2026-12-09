"""Evaluation metrics shared by the benchmark scripts: Vietnamese text normalization, WER/CER, DER and ranking metrics."""

from __future__ import annotations

import math
import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from scipy.optimize import linear_sum_assignment

DIGITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def _read_below_100(n: int, full: bool) -> str:
    if n < 10:
        return DIGITS[n] if full or n else ""
    if n < 20:
        return "mười" + ("" if n == 10 else " " + ("lăm" if n == 15 else DIGITS[n - 10]))
    tens, unit = divmod(n, 10)
    text = DIGITS[tens] + " mươi"
    if unit == 0:
        return text
    if unit == 1:
        return text + " mốt"
    if unit == 5:
        return text + " lăm"
    return text + " " + DIGITS[unit]


def _read_below_1000(n: int, full: bool) -> str:
    hundreds, rest = divmod(n, 100)
    if hundreds == 0:
        return _read_below_100(rest, full)
    text = DIGITS[hundreds] + " trăm"
    if rest == 0:
        return text
    if rest < 10:
        return text + " linh " + DIGITS[rest]
    return text + " " + _read_below_100(rest, True)


def number_to_words(n: int) -> str:
    """Read a non-negative integer in Vietnamese.

    Args:
        n: Integer to read.

    Returns:
        Space-separated Vietnamese words, for example ``hai mươi chín``.
    """
    if n == 0:
        return "không"
    groups = []
    units = ["", "nghìn", "triệu", "tỷ"]
    index = 0
    while n > 0:
        n, chunk = divmod(n, 1000)
        groups.append((chunk, units[index] if index < len(units) else ""))
        index += 1
    parts: list[str] = []
    for position, (chunk, unit) in enumerate(reversed(groups)):
        if chunk == 0:
            continue
        leading = position == 0
        text = _read_below_1000(chunk, leading)
        if not leading and chunk < 100 and parts:
            text = "không trăm " + (("linh " + DIGITS[chunk]) if chunk < 10 else text)
        parts.append(f"{text} {unit}".strip())
    return " ".join(parts)


_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})\b")
_DECIMAL = re.compile(r"\b(\d+),(\d+)\b")
_THOUSANDS = re.compile(r"\b\d{1,3}(?:\.\d{3})+\b")
_NUMBER = re.compile(r"\d+")

_SYNONYMS = {"lẻ": "linh"}

_TONE_OLD_TO_NEW = {
    "oá": "óa", "oà": "òa", "oả": "ỏa", "oã": "õa", "oạ": "ọa",
    "oé": "óe", "oè": "òe", "oẻ": "ỏe", "oẽ": "õe", "oẹ": "ọe",
    "uý": "úy", "uỳ": "ùy", "uỷ": "ủy", "uỹ": "ũy", "uỵ": "ụy",
}
_TONE_PATTERN = re.compile("(?<!q)(" + "|".join(_TONE_OLD_TO_NEW) + ")")


def unify_tone_marks(text: str) -> str:
    """Rewrite old-style tone placement (hoà, thuý) to the modern one (hòa, thúy).

    Two orthographic conventions are in use, so an ASR output and a reference can differ only in where
    the diacritic sits. Both sides are rewritten to the same convention before scoring.
    """
    return _TONE_PATTERN.sub(lambda m: _TONE_OLD_TO_NEW[m.group(1)], text)


def normalize_vi(text: str) -> list[str]:
    """Normalize text for WER: lowercase, spell out numbers, drop punctuation.

    Args:
        text: Raw reference or hypothesis text.

    Returns:
        Word tokens. Digits become Vietnamese words, ``%`` becomes ``phần trăm``, a date such as
        ``29/3`` becomes ``hai mươi chín tháng ba`` and punctuation is removed.
    """
    text = unify_tone_marks(unicodedata.normalize("NFC", text).lower())
    text = _DATE.sub(lambda m: f"{m.group(1)} tháng {m.group(2)}", text)
    text = _THOUSANDS.sub(lambda m: m.group(0).replace(".", ""), text)
    text = _DECIMAL.sub(lambda m: f"{m.group(1)} phẩy {' '.join(m.group(2))}", text)
    text = text.replace("%", " phần trăm ").replace("ms", " mili giây ")
    text = _NUMBER.sub(lambda m: " " + number_to_words(int(m.group(0))) + " ", text)
    text = re.sub(r"[^\w\s]|_", " ", text)
    return [_SYNONYMS.get(token, token) for token in text.split()]


def edit_counts(reference: Sequence[str], hypothesis: Sequence[str]) -> tuple[int, int, int, int]:
    """Levenshtein alignment counts.

    Args:
        reference: Reference tokens.
        hypothesis: Hypothesis tokens.

    Returns:
        Tuple of substitutions, deletions, insertions and reference length.
    """
    rows, cols = len(reference), len(hypothesis)
    cost = np.zeros((rows + 1, cols + 1), dtype=np.int32)
    cost[:, 0] = np.arange(rows + 1)
    cost[0, :] = np.arange(cols + 1)
    for i in range(1, rows + 1):
        for j in range(1, cols + 1):
            diagonal = cost[i - 1, j - 1] + (reference[i - 1] != hypothesis[j - 1])
            cost[i, j] = min(diagonal, cost[i - 1, j] + 1, cost[i, j - 1] + 1)
    i, j = rows, cols
    subs = dels = inss = 0
    while i > 0 or j > 0:
        if i > 0 and j > 0 and cost[i, j] == cost[i - 1, j - 1] + (reference[i - 1] != hypothesis[j - 1]):
            subs += reference[i - 1] != hypothesis[j - 1]
            i, j = i - 1, j - 1
        elif i > 0 and cost[i, j] == cost[i - 1, j] + 1:
            dels += 1
            i -= 1
        else:
            inss += 1
            j -= 1
    return int(subs), int(dels), int(inss), rows


@dataclass(frozen=True)
class ErrorRate:
    """Aggregated error counts.

    Attributes:
        substitutions: Substituted tokens.
        deletions: Deleted tokens.
        insertions: Inserted tokens.
        reference_length: Reference tokens.
    """

    substitutions: int
    deletions: int
    insertions: int
    reference_length: int

    @property
    def rate(self) -> float:
        """Error rate as a fraction of the reference length."""
        return (self.substitutions + self.deletions + self.insertions) / max(1, self.reference_length)

    def __add__(self, other: "ErrorRate") -> "ErrorRate":
        return ErrorRate(
            self.substitutions + other.substitutions,
            self.deletions + other.deletions,
            self.insertions + other.insertions,
            self.reference_length + other.reference_length,
        )


def word_error(reference: str, hypothesis: str) -> ErrorRate:
    """WER counts between two raw texts after normalization."""
    return ErrorRate(*edit_counts(normalize_vi(reference), normalize_vi(hypothesis)))


def char_error(reference: str, hypothesis: str) -> ErrorRate:
    """CER counts between two raw texts after normalization (spaces removed)."""
    ref = list("".join(normalize_vi(reference)))
    hyp = list("".join(normalize_vi(hypothesis)))
    return ErrorRate(*edit_counts(ref, hyp))


Segment = tuple[str, float, float]


@dataclass(frozen=True)
class DiarizationResult:
    """Diarization error components in seconds.

    Attributes:
        missed: Reference speech not covered by the hypothesis.
        false_alarm: Hypothesis speech where the reference is silent.
        confusion: Speech attributed to the wrong speaker after optimal mapping.
        total: Total reference speech (counting overlap per speaker).
        mapping: Hypothesis label to reference label.
    """

    missed: float
    false_alarm: float
    confusion: float
    total: float
    mapping: dict[str, str]

    @property
    def der(self) -> float:
        """Diarization error rate."""
        return (self.missed + self.false_alarm + self.confusion) / max(1e-9, self.total)


def diarization_error(
    reference: Sequence[Segment],
    hypothesis: Sequence[Segment],
    collar: float = 0.25,
    step: float = 0.01,
    horizon: float | None = None,
) -> DiarizationResult:
    """Frame-based DER with an optimal one-to-one speaker mapping.

    Frames within ``collar`` seconds of a reference segment boundary are ignored, as in the NIST
    convention, because annotators cannot place boundaries more precisely than that.

    Args:
        reference: Reference segments ``(speaker, start, end)``; overlaps are allowed.
        hypothesis: Hypothesis segments in the same form.
        collar: Half-width in seconds of the no-score zone around each reference boundary.
        step: Frame length in seconds.
        horizon: Duration of the recording; defaults to the latest segment end.

    Returns:
        The error components and the mapping used.
    """
    end = horizon or max([e for _, _, e in reference] + [e for _, _, e in hypothesis])
    frames = int(math.ceil(end / step)) + 1
    ref_labels = sorted({s for s, _, _ in reference})
    hyp_labels = sorted({s for s, _, _ in hypothesis})

    def activity(segments: Sequence[Segment], labels: list[str]) -> np.ndarray:
        grid = np.zeros((len(labels), frames), dtype=bool)
        index = {label: i for i, label in enumerate(labels)}
        for label, start, stop in segments:
            grid[index[label], int(round(start / step)) : int(round(stop / step))] = True
        return grid

    ref = activity(reference, ref_labels)
    hyp = activity(hypothesis, hyp_labels)
    scored = np.ones(frames, dtype=bool)
    if collar > 0:
        for _, start, stop in reference:
            for edge in (start, stop):
                lo = max(0, int(round((edge - collar) / step)))
                hi = min(frames, int(round((edge + collar) / step)) + 1)
                scored[lo:hi] = False
    ref, hyp = ref[:, scored], hyp[:, scored]

    overlap = (ref[:, None, :] & hyp[None, :, :]).sum(axis=2) * step
    rows, cols = linear_sum_assignment(-overlap) if overlap.size else ([], [])
    mapping = {hyp_labels[c]: ref_labels[r] for r, c in zip(rows, cols, strict=True)}

    n_ref = ref.sum(axis=0)
    n_hyp = hyp.sum(axis=0)
    correct = np.zeros(ref.shape[1], dtype=np.int32)
    for r, c in zip(rows, cols, strict=True):
        correct += ref[r] & hyp[c]
    missed = np.maximum(0, n_ref - n_hyp).sum() * step
    false_alarm = np.maximum(0, n_hyp - n_ref).sum() * step
    confusion = (np.minimum(n_ref, n_hyp) - correct).sum() * step
    return DiarizationResult(float(missed), float(false_alarm), float(confusion), float(n_ref.sum() * step), mapping)


def recall_at_k(ranked: Sequence[Sequence[int]], gold: Sequence[set[int]], k: int) -> float:
    """Fraction of queries whose top-k contains at least one gold item (hit rate)."""
    hits = sum(1 for items, truth in zip(ranked, gold, strict=True) if truth & set(items[:k]))
    return hits / max(1, len(gold))


def full_recall_at_k(ranked: Sequence[Sequence[int]], gold: Sequence[set[int]], k: int) -> float:
    """Mean fraction of each query's gold items found in its top-k."""
    values = [len(truth & set(items[:k])) / len(truth) for items, truth in zip(ranked, gold, strict=True) if truth]
    return sum(values) / max(1, len(values))


def mrr(ranked: Sequence[Sequence[int]], gold: Sequence[set[int]]) -> float:
    """Mean reciprocal rank of the first gold item."""
    total = 0.0
    for items, truth in zip(ranked, gold, strict=True):
        for position, item in enumerate(items, start=1):
            if item in truth:
                total += 1.0 / position
                break
    return total / max(1, len(gold))


def ndcg_at_k(ranked: Sequence[Sequence[int]], gold: Sequence[set[int]], k: int) -> float:
    """Binary-relevance nDCG@k."""
    scores = []
    for items, truth in zip(ranked, gold, strict=True):
        dcg = sum(1.0 / math.log2(i + 2) for i, item in enumerate(items[:k]) if item in truth)
        ideal = sum(1.0 / math.log2(i + 2) for i in range(min(k, len(truth))))
        scores.append(dcg / ideal if ideal else 0.0)
    return sum(scores) / max(1, len(scores))


def bootstrap_interval(values: Sequence[float], samples: int = 2000, seed: int = 0) -> tuple[float, float]:
    """95% percentile bootstrap interval of the mean."""
    rng = np.random.default_rng(seed)
    data = np.asarray(values, dtype=float)
    means = rng.choice(data, size=(samples, len(data)), replace=True).mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))
