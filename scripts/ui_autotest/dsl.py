"""Row model and step helpers for the UI autotest case sources.

The helpers only concatenate strings: the generated CSV contains fully expanded steps, so the LLM
runner never needs to know about them.
"""

from __future__ import annotations

from dataclasses import dataclass

PH_PRO = "Hỏi hoặc nhờ chỉnh sửa"
PH_FREE = "Đặt câu hỏi về cuộc họp"
SEARCH_TRANSCRIPT = "Tìm kiếm nội dung hoặc người nói..."
SEARCH_MEETINGS = "Tìm theo tiêu đề"
AUDIO = "$AUDIO"
NO_NAMELESS_BUTTON = "$NONAME"
NO_HSCROLL = "$NOHSCROLL"
SLOW_FETCH = "$SLOWFETCH"
ERROR_BOX_VIETNAMESE = "$VIETERR"


@dataclass(frozen=True)
class Case:
    """One UI test case row."""

    id: str
    req: str
    title: str
    pre: str
    steps: str
    expect: str
    pri: str
    tech: str
    env: str
    note: str

    @property
    def grp(self) -> str:
        """Group code, the part of the id before the first dash."""
        return self.id.split("-")[0]


def tc(
    id: str,
    req: str,
    title: str,
    pre: str,
    steps: str,
    expect: str,
    pri: str = "M",
    tech: str = "SC",
    env: str = "any",
    note: str = "",
) -> Case:
    """Build a case, normalising whitespace so multi-line sources stay readable.

    Args:
        id: Case id, ``GRP-nn``.
        req: Requirement ids joined by ``;``.
        title: Short Vietnamese title.
        pre: Fixture codes joined by ``,``.
        steps: Actions joined by ``;``.
        expect: Assertions joined by ``;``.
        pri: ``H``, ``M`` or ``L``.
        tech: Test design technique code.
        env: Environment tag.
        note: Free flags such as ``KD:DEF-11`` or ``dep:TRS-06``.

    Returns:
        The immutable case.
    """
    return Case(id, req, title, pre, " ".join(steps.split()), " ".join(expect.split()), pri, tech, env, note)


def meeting(key: str, who: str = "PRO") -> str:
    """Macro step that opens a seeded meeting page as a user and waits for the page frame."""
    return f"open {key}" if who == "PRO" else f"open {key}@{who}"


def tab(name: str) -> str:
    """Step that opens a workspace tab."""
    return f'click "{name}"'


def edit_segment(position: int, text: str) -> str:
    """Steps that edit one transcript segment through the UI and save."""
    return f'click "Chỉnh sửa nội dung"@{position}; fill "textarea"={text}; click "Lưu"'


def ask(text: str, placeholder: str = PH_PRO) -> str:
    """Steps that send a message to the assistant with the Enter key."""
    return f'fill "{placeholder}"={text}; key Enter'


def login_ui(user: str, password: str = "$PW") -> str:
    """Steps that sign in through the real login form."""
    return f'as guest; go /login; fill "Địa Chỉ Email"=$U.{user}.email; fill "Mật Khẩu"={password}; click "Đăng Nhập"'
