from __future__ import annotations

from pydantic import BaseModel, Field


class ResearchRequest(BaseModel):
    question: str = Field(..., min_length=10, description="Research question about NEOM.")
    require_approval: bool = Field(
        default=True,
        description="If True, the agent cannot save a report without a separate approved call.",
    )