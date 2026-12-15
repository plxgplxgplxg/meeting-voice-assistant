import uuid
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from app.services.search.query_parser import parse, trigram_similarity

ZONE = ZoneInfo("Asia/Ho_Chi_Minh")
NOW = datetime(2026, 12, 16, 3, 0, tzinfo=UTC)  # Wednesday 10:00 local
PROJECTS = {
    uuid.UUID(int=1): "Thiết kế giao diện",
    uuid.UUID(int=2): "Hạ tầng",
}


def local(value: datetime | None) -> str | None:
    return value.astimezone(ZONE).strftime("%Y-%m-%d") if value else None


def span(query: str) -> tuple[str | None, str | None, str | None]:
    parsed = parse(query, NOW)
    start, end = parsed.period or (None, None)
    return parsed.period_key, local(start), local(end)


@pytest.mark.parametrize(
    ("query", "terms"),
    [
        ("hop tuan truoc ve thiet ke", ["thiet", "ke"]),
        ("họp tuần trước về thiết kế", ["thiet", "ke"]),
        ("desgin meeting last week", ["desgin"]),
        ("design review", ["design", "review"]),
        ("Đăng nhập Google", ["dang", "nhap", "google"]),
        ("dang nhap", ["dang", "nhap"]),
        ("  nhiều   khoảng   trắng  ", ["nhieu", "khoang", "trang"]),
        ("API-first", ["api-first"]),
        ("", []),
        ("   ", []),
        ("là và của", []),
        ("a b c", []),
        ("ngân sách quý 4", ["ngan", "sach", "quy"]),
        ("Hà Nội", ["ha", "noi"]),
        ("kế hoạch triển khai", ["ke", "hoach", "trien", "khai"]),
    ],
)
def test_terms_are_folded_and_stopwords_removed(query: str, terms: list[str]) -> None:
    assert parse(query, NOW).terms == terms


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("hôm nay", ("today", "2026-12-16", "2026-12-17")),
        ("hom nay", ("today", "2026-12-16", "2026-12-17")),
        ("today", ("today", "2026-12-16", "2026-12-17")),
        ("hôm qua", ("yesterday", "2026-12-15", "2026-12-16")),
        ("yesterday", ("yesterday", "2026-12-15", "2026-12-16")),
        ("tuần này", ("this_week", "2026-12-14", "2026-12-21")),
        ("this week", ("this_week", "2026-12-14", "2026-12-21")),
        ("tuần trước", ("last_week", "2026-12-07", "2026-12-14")),
        ("tuan truoc", ("last_week", "2026-12-07", "2026-12-14")),
        ("tuần rồi", ("last_week", "2026-12-07", "2026-12-14")),
        ("last week", ("last_week", "2026-12-07", "2026-12-14")),
        ("tháng này", ("this_month", "2026-12-01", "2027-01-01")),
        ("tháng trước", ("last_month", "2026-11-01", "2026-12-01")),
        ("thang truoc", ("last_month", "2026-11-01", "2026-12-01")),
        ("last month", ("last_month", "2026-11-01", "2026-12-01")),
        ("tháng 11", ("month", "2026-11-01", "2026-12-01")),
        ("thang 12", ("month", "2026-12-01", "2027-01-01")),
        ("tháng 1", ("month", "2026-01-01", "2026-02-01")),
        ("month 3", ("month", "2026-03-01", "2026-04-01")),
        ("thứ 6 tuần trước", ("weekday", "2026-12-11", "2026-12-12")),
        ("thu sau tuan truoc", ("weekday", "2026-12-11", "2026-12-12")),
        ("thứ 2 tuần này", ("weekday", "2026-12-14", "2026-12-15")),
        ("thứ tư", ("weekday", "2026-12-16", "2026-12-17")),
        ("thứ sáu", ("weekday", "2026-12-11", "2026-12-12")),
        ("chủ nhật", ("weekday", "2026-12-13", "2026-12-14")),
        ("friday last week", ("weekday", "2026-12-11", "2026-12-12")),
        ("7 ngày qua", ("last_7_days", "2026-12-10", "2026-12-17")),
        ("30 ngay qua", ("last_30_days", "2026-11-17", "2026-12-17")),
    ],
)
def test_time_expressions_in_vietnamese_unaccented_and_english(
    query: str, expected: tuple[str, str, str]
) -> None:
    assert span(query) == expected


def test_month_in_the_future_of_this_year_means_last_year() -> None:
    november = datetime(2026, 10, 5, tzinfo=UTC)
    start, end = parse("tháng 11", november).period
    assert (local(start), local(end)) == ("2025-11-01", "2025-12-01")


def test_period_words_are_removed_from_the_terms() -> None:
    parsed = parse("họp tháng 11 ngân sách", NOW)
    assert parsed.terms == ["ngan", "sach"] and parsed.period_key == "month"


def test_naive_now_is_read_as_utc() -> None:
    assert parse("hôm nay", NOW.replace(tzinfo=None)).period == parse("hôm nay", NOW).period


@pytest.mark.parametrize(
    ("query", "tags", "terms"),
    [
        ("#giao-ban", ["giao-ban"], []),
        ("#Giao-Ban kế hoạch", ["giao-ban"], ["ke", "hoach"]),
        ("#thiết-kế", ["thiet-ke"], []),
        ("#a #b #a", ["a", "b"], []),
        ("giao#ban", [], ["giao", "ban"]),
    ],
)
def test_tags(query: str, tags: list[str], terms: list[str]) -> None:
    parsed = parse(query, NOW)
    assert (parsed.tags, parsed.terms) == (tags, terms)


@pytest.mark.parametrize(
    ("query", "people", "terms"),
    [
        ("@Minh", ["minh"], []),
        ("@Minh thiết kế", ["minh"], ["thiet", "ke"]),
        ("@ha.nguyen deadline", ["ha.nguyen"], ["deadline"]),
        ("email a@b.com", [], ["email", "com"]),
    ],
)
def test_people(query: str, people: list[str], terms: list[str]) -> None:
    parsed = parse(query, NOW)
    assert (parsed.people, parsed.terms) == (people, terms)


def test_project_names_match_with_small_typos_and_without_accents() -> None:
    for query in ("hạ tầng tuần trước", "ha tang", "ha tan"):
        parsed = parse(query, NOW, projects=PROJECTS)
        assert parsed.project_ids == [uuid.UUID(int=2)], query
        assert parsed.project_labels == ["Hạ tầng"]


def test_project_phrase_is_removed_from_terms_and_unrelated_words_stay() -> None:
    parsed = parse("thiết kế giao diện đăng nhập", NOW, projects=PROJECTS)
    assert parsed.project_ids == [uuid.UUID(int=1)] and parsed.terms == ["dang", "nhap"]


def test_a_query_unlike_any_project_matches_none() -> None:
    assert parse("ngân sách quý 4", NOW, projects=PROJECTS).project_ids == []


def test_all_filters_together() -> None:
    parsed = parse("họp tuần trước @Minh #giao-ban hạ tầng lỗi", NOW, projects=PROJECTS)
    assert parsed.period_key == "last_week" and parsed.people == ["minh"] and parsed.tags == ["giao-ban"]
    assert parsed.project_ids == [uuid.UUID(int=2)] and parsed.terms == ["loi"]
    assert parsed.has_filters and parsed.text == "loi"


def test_plain_query_has_no_filters() -> None:
    assert parse("thiết kế", NOW).has_filters is False


def test_trigram_similarity_matches_the_postgres_definition() -> None:
    assert trigram_similarity("word", "word") == 1.0
    assert trigram_similarity("word", "two words") == pytest.approx(0.363636, abs=0.01)
    assert trigram_similarity("", "x") == 0.0
