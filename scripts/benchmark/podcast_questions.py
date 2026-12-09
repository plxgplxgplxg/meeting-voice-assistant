"""Hand-written questions over the podcast fixture (``data/fixtures/haveasip117/golden.json``).

Each entry is the question and the indexes of the transcript segments that contain the answer. The
questions were written from the transcript, independently of the agent evaluation scenarios.
"""

from __future__ import annotations

PODCAST_QUESTIONS: tuple[tuple[str, tuple[int, ...]], ...] = (
    ("Khách mời chọn đồ uống gì khi đến chương trình?", (17, 19, 20)),
    ("Vì sao khách mời bị gầy?", (28, 29)),
    ("Biệt danh hồi bé của khách mời là gì?", (52,)),
    ("Em họ của khách mời tên là gì?", (53,)),
    ("Buổi ra mắt album của MCK diễn ra ở đâu?", (57, 58)),
    ("Hồi trước khách mời định học nghề gì?", (63,)),
    ("Ở Nhật khách mời học chuyên ngành gì?", (69,)),
    ("Trước khi sang Nhật, khách mời học trường nào?", (73, 74)),
    ("Khách mời còn nói được tiếng Đức không?", (80, 81)),
    ("Bố mẹ lo lắng điều gì khi khách mời theo nghề sân khấu?", (105, 106, 108, 110, 112)),
    ("Hiện tại khách mời có chăm lo cho gia đình không?", (123, 124, 125)),
    ("Khách mời nghĩ gì về công bằng và bình đẳng?", (136, 137, 140, 145, 146, 147)),
    ("Học kinh tế một năm khách mời nhận ra điều gì?", (150, 152, 155)),
    ("Vì sao khách mời không muốn học kinh tế?", (156, 157, 158, 159)),
    ("Điều gì khiến khách mời phải ở lại Việt Nam?", (165, 168, 170)),
    ("Chương trình nào xuất hiện khi khách mời ở lại Việt Nam?", (172, 173)),
    ("Khách mời nói gì về chuyện rap chọn mình?", (185, 186, 187)),
    ("Khách mời ví tình yêu với rap như thế nào?", (190, 191, 192)),
    ("Chương trình Have A Sip phát sóng vào lúc nào?", (3, 4)),
    ("Người dẫn chương trình vừa đi chuyến nào về?", (11,)),
    ("Vì sao khách mời thích ăn ngọt?", (43, 44, 45)),
    ("Hồi bé khách mời là đứa trẻ như thế nào?", (84, 85, 86)),
    ("Khách mời làm gì để giữ đứa trẻ trong mình?", (87, 88)),
    ("Ai nói là mình dễ bị tiểu đường?", (25,)),
    ("Gia đình phản ứng thế nào khi khách mời theo nghề rap?", (100, 101)),
)
