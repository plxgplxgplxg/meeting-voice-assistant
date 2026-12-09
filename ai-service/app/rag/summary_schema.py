from pydantic import BaseModel, ConfigDict, Field


class ActionItemPayload(BaseModel):
    """One follow-up task extracted from a meeting."""

    model_config = ConfigDict(extra="ignore")

    description: str = Field(min_length=1)
    assignee: str | None = None
    status: str = "pending"


class MeetingSummaryPayload(BaseModel):
    """Structured summary the language model must return.

    Unknown keys are ignored so a model adding a field does not break the pipeline, while
    a missing or empty summary is rejected and triggers one corrective retry.
    """

    model_config = ConfigDict(extra="ignore")

    executive_summary: str = Field(min_length=1)
    key_points: list[str] = Field(default_factory=list)
    action_items: list[ActionItemPayload] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list, max_length=8)
    category: str = "other"
