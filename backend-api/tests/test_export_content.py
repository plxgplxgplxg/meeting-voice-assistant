import io
import uuid
from datetime import UTC, datetime

import pytest
from docx import Document

from app.services.export.document import ActionItemView, MeetingDocument, SegmentView
from app.services.export.filename import build_export_filename, clean_title, fold_to_ascii
from app.services.export.markdown_docx import markdown_to_docx
from app.services.export.minutes import (
    SectionKind,
    build_minutes_plan,
    clean_key_points,
    format_duration,
)
from app.services.export.renderers import DocxRenderer, TxtRenderer

CREATED_AT = datetime(2026, 12, 7, 18, 24, tzinfo=UTC)


def make_document(**overrides: object) -> MeetingDocument:
    fields: dict[str, object] = {
        "meeting_id": uuid.UUID("2d66ac23-0000-0000-0000-000000000000"),
        "title": "Tiến độ thử 2",
        "status": "completed",
        "created_at": CREATED_AT,
        "duration_seconds": 228.0,
        "revision": 1,
        "segments": [
            SegmentView(uuid.uuid4(), "MCK", 0.0, 29.0, "Xin chào."),
            SegmentView(uuid.uuid4(), "Thùy", 31.0, 40.0, "Chào bạn."),
            SegmentView(uuid.uuid4(), "MCK", 41.0, 50.0, "Hôm nay nói về rap."),
        ],
        "executive_summary": "Cuộc trò chuyện về âm nhạc.",
    }
    fields.update(overrides)
    return MeetingDocument(**fields)  # type: ignore[arg-type]


def headings(plan_doc: MeetingDocument) -> list[str]:
    return [section.heading for section in build_minutes_plan(plan_doc).sections]


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Tiến độ thử 2", "Tien do thu 2"),
        ("Họp Đội/Nhóm: Q1 \\ 2026?", "Hop Doi Nhom Q1 2026"),
        ("  ///  ", "Khong ten"),
        ("", "Khong ten"),
        ("Báo cáo --- tuần ___ 3", "Bao cao --- tuan ___ 3"),
    ],
)
def test_clean_title_folds_diacritics_and_drops_special_characters(title: str, expected: str) -> None:
    assert clean_title(title) == expected


def test_clean_title_cuts_long_titles_at_a_word_boundary() -> None:
    result = clean_title("từ " * 40)
    assert len(result) <= 60
    assert result.endswith("tu")
    assert "  " not in result


def test_fold_to_ascii_maps_d_with_stroke() -> None:
    assert fold_to_ascii("Đường đi") == "Duong di"


def test_build_export_filename_has_prefix_title_date_and_extension() -> None:
    name = build_export_filename("Tiến độ thử 2", CREATED_AT, "DOCX")
    assert name == "Tai lieu ban ghi - Tien do thu 2 - 2026-12-07.docx"
    assert name.isascii()
    assert "/" not in name and '"' not in name


def test_summary_is_always_the_only_required_section() -> None:
    doc = make_document(segments=[], executive_summary=None)
    plan = build_minutes_plan(doc)
    assert [s.kind for s in plan.sections] == [SectionKind.SUMMARY]
    assert plan.sections[0].heading == "I. TÓM TẮT NỘI DUNG"
    assert plan.summary == "Chưa có tóm tắt cho bản ghi này."


def test_optional_sections_appear_only_with_data_and_headings_renumber() -> None:
    assert headings(make_document()) == [
        "I. NGƯỜI PHÁT BIỂU",
        "II. TÓM TẮT NỘI DUNG",
        "III. PHIÊN ÂM THEO NGƯỜI NÓI",
    ]
    item = ActionItemView(uuid.uuid4(), "Gửi báo cáo", "Thùy", "pending")
    full = make_document(key_points=["Ý một", "  ", None], action_items=[item])
    assert headings(full) == [
        "I. NGƯỜI PHÁT BIỂU",
        "II. TÓM TẮT NỘI DUNG",
        "III. Ý CHÍNH",
        "IV. VIỆC CẦN LÀM",
        "V. PHIÊN ÂM THEO NGƯỜI NÓI",
    ]
    only_points = make_document(key_points=["Ý một"])
    assert "IV. VIỆC CẦN LÀM" not in headings(only_points)


def test_speakers_are_ordered_by_turns() -> None:
    plan = build_minutes_plan(make_document())
    assert [(s.name, s.turns) for s in plan.speakers] == [("MCK", 2), ("Thùy", 1)]


def test_clean_key_points_and_duration_format() -> None:
    assert clean_key_points([" a ", "", None, 3]) == ("a", "3")
    assert format_duration(228) == "3,8 phút"
    assert format_duration(-5) == "0,0 phút"


def test_docx_follows_the_sample_layout() -> None:
    item = ActionItemView(uuid.uuid4(), "Gửi báo cáo", "Thùy", "completed")
    data = DocxRenderer().render(make_document(key_points=["Ý một"], action_items=[item]))
    document = Document(io.BytesIO(data))

    section = document.sections[0]
    assert (section.page_width, section.page_height) == (7560310, 10692130)
    assert "Tài liệu bản ghi – Tiến độ thử 2" in section.header.paragraphs[0].text
    assert "PAGE" in section.footer._element.xml and "NUMPAGES" in section.footer._element.xml

    texts = [p.text for p in document.paragraphs]
    assert texts[0] == "TÀI LIỆU BẢN GHI" and texts[1] == "Tiến độ thử 2"
    heading_texts = [p.text for p in document.paragraphs if p.style.name == "Heading 1"]
    assert heading_texts == [
        "I. NGƯỜI PHÁT BIỂU",
        "II. TÓM TẮT NỘI DUNG",
        "III. Ý CHÍNH",
        "IV. VIỆC CẦN LÀM",
        "V. PHIÊN ÂM THEO NGƯỜI NÓI",
    ]
    assert "Ý một" in texts

    meta, speakers, actions, transcript = document.tables
    assert [c.text for c in meta.rows[0].cells] == ["Ngày tạo", "07/12/2026 18:24", "Thời lượng", "3,8 phút"]
    assert [c.text for c in meta.rows[1].cells] == ["Mã bản ghi", "2d66ac23", "Số lượt phát biểu", "3"]
    assert [c.text for c in speakers.rows[1].cells] == ["1", "MCK", "2"]
    assert [c.text for c in actions.rows[1].cells] == ["1", "Gửi báo cáo", "Thùy", "Chưa đặt", "Hoàn thành"]
    assert [c.text for c in transcript.rows[0].cells] == ["Thời gian", "Người nói", "Nội dung"]
    assert [c.text for c in transcript.rows[2].cells] == ["00:00:31", "Thùy", "Chào bạn."]
    assert 'w:fill="1F3864"' in transcript.rows[0].cells[0]._tc.xml
    assert "w:tblHeader" in transcript.rows[0]._tr.xml
    table_properties = [child.tag.split("}")[1] for child in transcript._tbl.tblPr]
    assert table_properties.index("tblW") < table_properties.index("tblLayout")


def test_docx_without_optional_data_has_no_empty_sections() -> None:
    document = Document(io.BytesIO(DocxRenderer().render(make_document())))
    heading_texts = [p.text for p in document.paragraphs if p.style.name == "Heading 1"]
    assert not any("Ý CHÍNH" in h or "VIỆC CẦN LÀM" in h for h in heading_texts)
    assert len(document.tables) == 3


def test_docx_survives_control_characters_in_content() -> None:
    doc = make_document(executive_summary="Tóm tắt\x00 có ký tự lạ\x0b.")
    document = Document(io.BytesIO(DocxRenderer().render(doc)))
    assert any("Tóm tắt có ký tự lạ." in p.text for p in document.paragraphs)


def test_txt_mirrors_the_docx_sections() -> None:
    text = TxtRenderer().render(make_document(key_points=["Ý một"])).decode("utf-8")
    assert text.startswith("TÀI LIỆU BẢN GHI\nTiến độ thử 2")
    assert "III. Ý CHÍNH" in text and "- Ý một" in text
    assert "VIỆC CẦN LÀM" not in text
    assert "[00:00:31] Thùy: Chào bạn." in text


def test_markdown_artifact_uses_the_minutes_theme() -> None:
    document = Document(io.BytesIO(markdown_to_docx("Biên bản", "# Mục 1\n- một\n\nNội dung **đậm**")))
    assert "Biên bản" in document.sections[0].header.paragraphs[0].text
    assert [p.text for p in document.paragraphs if p.style.name == "Heading 1"] == ["Mục 1"]
