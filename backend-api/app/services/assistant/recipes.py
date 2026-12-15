"""Built-in assistant recipes and their conversation scope rules."""

import uuid
from dataclasses import dataclass

from app.core.errors import NotFoundError, ValidationFailedError


@dataclass(frozen=True, slots=True)
class Recipe:
    """Localized shortcut and its trusted model instruction."""

    id: str
    scope: str
    group: str
    label_vi: str
    label_en: str
    prompt: str


RECIPES = (
    Recipe(
        "sofar",
        "live",
        "during",
        "Tóm tắt đến giờ",
        "Summary so far",
        "Tóm tắt 1–2 ý và cam kết mỗi lượt. Ghi [S#] ngay sau từng ý từ phiên âm.",
    ),
    Recipe(
        "missed",
        "live",
        "during",
        "Phần tôi bỏ lỡ",
        "What I missed",
        "Gọi get_room_state rồi get_live_window với since=missed_since. "
        "Khi thiếu mốc, dùng last_minutes=5. Dòng đầu bắt đầu đúng mẫu 'Từ HH:MM đến giờ' theo mốc "
        "đã dùng, sau đó liệt kê tối đa 5 ý và ghi [S#] sau mỗi ý.",
    ),
    Recipe(
        "actions",
        "live",
        "during",
        "Việc và quyết định",
        "Tasks and decisions",
        "Tách quyết định đã chốt và cam kết.",
    ),
    Recipe("open", "live", "during", "Câu hỏi còn treo", "Open questions", "Tìm câu hỏi chưa được trả lời."),
    Recipe(
        "mention",
        "live",
        "during",
        "Có ai nhắc tới tôi?",
        "Was I mentioned?",
        "Gọi find_mentions cho tôi. Nêu câu nhắc tên và việc được giao, có nguồn.",
    ),
    Recipe(
        "prepare",
        "one",
        "before",
        "Chuẩn bị cuộc họp",
        "Prepare for meeting",
        "Tổng hợp bối cảnh và đề xuất agenda ngắn.",
    ),
    Recipe("minutes", "one", "after", "Biên bản", "Minutes", "Tóm tắt quyết định và việc, kèm nguồn."),
    Recipe(
        "follow_up",
        "one",
        "after",
        "Email tiếp nối",
        "Follow-up email",
        "Soạn nháp email tiếp nối. Không tự gửi.",
    ),
    Recipe("tags", "one", "after", "Gợi ý tag", "Suggested tags", "Gợi ý tối đa 5 tag ngắn."),
    Recipe(
        "weekly",
        "many",
        "across",
        "Tổng kết tuần",
        "Weekly recap",
        "Tổng hợp quyết định và việc trong tuần này.",
    ),
    Recipe(
        "commitments",
        "many",
        "across",
        "Cam kết của tôi",
        "My commitments",
        "Tìm các việc đang mở được giao cho tôi.",
    ),
    Recipe(
        "compare",
        "many",
        "across",
        "So sánh cuộc họp",
        "Compare meetings",
        "So sánh các quyết định đã thay đổi theo thời gian.",
    ),
)
BY_ID = {recipe.id: recipe for recipe in RECIPES}
SCOPES = {"live_meeting": "live", "meeting": "one", "workspace": "many", "meeting_set": "many"}


def resolve_recipe(recipe_id: str | None, scope: str) -> str | None:
    """Return the instruction for a recipe after checking its conversation scope."""
    if recipe_id is None:
        return None
    recipe = BY_ID.get(recipe_id)
    if recipe is None:
        raise NotFoundError("Recipe not found.", code="RECIPE_NOT_FOUND")
    if recipe.scope != SCOPES[scope]:
        raise ValidationFailedError("Recipe does not match this conversation.", code="RECIPE_SCOPE_MISMATCH")
    return recipe.prompt


def recipe_uuid(recipe: Recipe) -> uuid.UUID:
    """Return the stable ID used for the built-in recipe row."""
    return uuid.uuid5(uuid.NAMESPACE_URL, "voiceassistant/recipe/" + recipe.id)
