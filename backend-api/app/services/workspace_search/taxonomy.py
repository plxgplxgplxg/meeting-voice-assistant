MEETING_CATEGORIES: tuple[str, ...] = (
    "internal_ops",
    "project_tech",
    "sales_customer",
    "hr_recruiting",
    "training_education",
    "finance",
    "entertainment_personal",
    "other",
)

CATEGORY_LABELS: dict[str, str] = {
    "internal_ops": "Nội bộ / vận hành",
    "project_tech": "Dự án / kỹ thuật",
    "sales_customer": "Khách hàng / kinh doanh",
    "hr_recruiting": "Nhân sự / tuyển dụng",
    "training_education": "Đào tạo / học tập",
    "finance": "Tài chính",
    "entertainment_personal": "Giải trí / cá nhân",
    "other": "Khác",
}


def normalize_category(value: object) -> str:
    """Map any model output onto the fixed taxonomy.

    Args:
        value: Category text produced by the summary model.

    Returns:
        A taxonomy key, or ``other`` for anything unknown.
    """
    text = str(value or "").strip().lower()
    return text if text in MEETING_CATEGORIES else "other"
