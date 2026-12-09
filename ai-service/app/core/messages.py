import re

NOT_FOUND_ANSWER = "Tôi không tìm thấy thông tin này trong bản phiên âm."
READ_ONLY_ANSWER = (
    "Ở chế độ hỏi đáp tôi chỉ đọc bản phiên âm, không thể chỉnh sửa hay tạo tài liệu. "
    "Bạn vẫn xuất được transcript dạng TXT hoặc JSON ở nút Xuất; biên bản Word (DOCX), "
    "bảng việc cần làm Excel (XLSX), ghi chú Markdown và trợ lý chỉnh sửa có ở gói Chuyên Nghiệp trở lên."
)

_REFUSAL_FILLER = re.compile(r"[\s\"'`*_.!]+")


def _normalize(text: str) -> str:
    return _REFUSAL_FILLER.sub(" ", text).strip().lower()


_NORMALIZED_NOT_FOUND = _normalize(NOT_FOUND_ANSWER)
_NORMALIZED_READ_ONLY = _normalize(READ_ONLY_ANSWER)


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


def is_read_only_answer(answer: str) -> bool:
    """Tell whether an answer is the standard "cannot edit in Q&A mode" reply.

    Args:
        answer: Raw answer text returned by the model.

    Returns:
        True when the whole answer is the standard read-only sentence, ignoring case,
        quotes, markdown emphasis and trailing punctuation.
    """
    return _normalize(answer) == _NORMALIZED_READ_ONLY
