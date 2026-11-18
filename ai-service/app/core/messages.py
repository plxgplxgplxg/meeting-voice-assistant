import re

NOT_FOUND_ANSWER = "Tôi không tìm thấy thông tin này trong nội dung cuộc họp."

_REFUSAL_FILLER = re.compile(r"[\s\"'`*_.!]+")


def _normalize(text: str) -> str:
    return _REFUSAL_FILLER.sub(" ", text).strip().lower()


_NORMALIZED_NOT_FOUND = _normalize(NOT_FOUND_ANSWER)


def is_not_found_answer(answer: str) -> bool:
    """Tell whether an answer is the standard refusal rather than a substantive reply.

    The comparison ignores case, surrounding quotes, markdown emphasis and trailing
    punctuation so a model that decorates the refusal is still recognised, but a
    longer answer that merely contains the phrase is not treated as a refusal.

    Args:
        answer: Raw answer text returned by the model.

    Returns:
        True when the whole answer is the standard "not found" sentence.
    """
    return _normalize(answer) == _NORMALIZED_NOT_FOUND
