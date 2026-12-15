from datetime import UTC, datetime, timedelta
from email import policy
from email.parser import BytesParser
from pathlib import Path

import pytest

from app.services.invitations.ics import IcsEvent, build_ics, escape_text, fold_line, format_utc
from app.services.mailer import Attachment, FileMailer, OutgoingEmail

START = datetime(2026, 12, 16, 7, 0, tzinfo=UTC)


def test_ics_contains_utc_times_attendees_and_cancel_method() -> None:
    event = IcsEvent(
        uid="abc",
        title="Họp; tuần, 1",
        start=START,
        end=START + timedelta(minutes=30),
        organizer_email="host@x.test",
        attendees=["a@x.test", "b@x.test"],
        location="Phòng 3",
    )

    text = build_ics(event, now=START).decode()

    assert text.endswith("\r\n") and "\r\n" in text
    assert "DTSTART:20261216T070000Z" in text and "DTEND:20261216T073000Z" in text
    assert r"SUMMARY:Họp\; tuần\, 1" in text
    assert text.count("ATTENDEE;") == 2
    assert "METHOD:REQUEST" in text and "STATUS:CONFIRMED" in text
    cancelled = build_ics(IcsEvent(**{**event.__dict__, "method": "CANCEL"}), now=START).decode()
    assert "METHOD:CANCEL" in cancelled and "STATUS:CANCELLED" in cancelled


def test_naive_start_is_read_as_utc_and_other_zones_are_converted() -> None:
    plus7 = datetime(2026, 12, 16, 14, 0, tzinfo=UTC) + timedelta(0)
    assert format_utc(datetime(2026, 12, 16, 7, 0)) == "20261216T070000Z"
    assert format_utc(plus7) == "20261216T140000Z"


def test_long_lines_are_folded_to_75_octets() -> None:
    line = "DESCRIPTION:" + "á" * 120
    folded = fold_line(line)
    assert len(folded) > 1
    assert all(len(part.encode()) <= 75 for part in folded)
    assert "".join(folded[:1] + [p[1:] for p in folded[1:]]) == line


def test_escape_text_handles_newlines_and_backslashes() -> None:
    assert escape_text("a\\b\nc") == "a\\\\b\\nc"


@pytest.mark.asyncio
async def test_file_mailer_writes_a_parseable_eml_with_attachment(tmp_path: Path) -> None:
    mailer = FileMailer(tmp_path)
    await mailer.send_message(
        OutgoingEmail(
            to="minh@example.com",
            subject="Lời mời họp",
            text="xin chào",
            html="<p>xin chào</p>",
            attachments=[Attachment("invite.ics", b"BEGIN:VCALENDAR\r\n", "text/calendar")],
            kind="invite",
        )
    )

    files = list(tmp_path.glob("*.eml"))
    assert len(files) == 1 and files[0].name.endswith("-minh@example.com-invite.eml")
    parsed = BytesParser(policy=policy.default).parsebytes(files[0].read_bytes())
    assert parsed["To"] == "minh@example.com" and parsed["X-MVA-Kind"] == "invite"
    assert parsed["Subject"] == "Lời mời họp"
    attachments = list(parsed.iter_attachments())
    assert [a.get_filename() for a in attachments] == ["invite.ics"]
    assert parsed.get_body(preferencelist=("plain",)).get_content().strip() == "xin chào"


@pytest.mark.asyncio
async def test_file_mailer_plain_send_is_supported(tmp_path: Path) -> None:
    await FileMailer(tmp_path).send("a@x.test", "Mã OTP", "123456")
    assert len(list(tmp_path.glob("*.eml"))) == 1
