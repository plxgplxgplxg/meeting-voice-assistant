"""Agent profiles: which tools and instructions a conversation scope gets.

A meeting conversation can read and propose changes on its meeting, and may also read across meetings.
A workspace conversation can only read across meetings, so it can never propose a write.
"""

from dataclasses import dataclass

from langchain_core.tools import BaseTool

from app.agent.prompts import MEETING_LIBRARY_NOTE, SYSTEM_PROMPT, WORKSPACE_PROMPT
from app.agent.tools import ALL_TOOLS
from app.agent.workspace_tools import WORKSPACE_TOOLS


@dataclass(frozen=True, slots=True)
class AgentProfile:
    """Tools and system prompt of one conversation scope.

    Attributes:
        scope: ``meeting`` or ``workspace``.
        tools: Tools the model may call.
        system_prompt: Instructions for the model.
    """

    scope: str
    tools: tuple[BaseTool, ...]
    system_prompt: str


MEETING_PROFILE = AgentProfile(
    scope="meeting",
    tools=(*ALL_TOOLS, *(tool for tool in WORKSPACE_TOOLS if tool.name != "search_deleted_recordings")),
    system_prompt=SYSTEM_PROMPT + MEETING_LIBRARY_NOTE,
)
WORKSPACE_PROFILE = AgentProfile(
    scope="workspace",
    tools=tuple(WORKSPACE_TOOLS),
    system_prompt=WORKSPACE_PROMPT,
)
PROFILES: dict[str, AgentProfile] = {p.scope: p for p in (MEETING_PROFILE, WORKSPACE_PROFILE)}
