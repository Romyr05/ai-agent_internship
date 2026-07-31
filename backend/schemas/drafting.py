from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class DraftRequest(BaseModel):
    prompt: str
    platform: Literal["Linkedin", "Facebook"]
    with_link: bool = True
    previous_caption: str | None = None
    refinement_note: str | None = None


class DraftOut(BaseModel):
    caption: str


class SubmitRequest(BaseModel):
    # platform -> the exact caption to send for it (with {{LINK}} placeholder)
    captions: dict[Literal["Linkedin", "Facebook"], str] = Field(min_length=1)
    image_urls: list[str]  # may be empty: text-only posts allowed
    parent_job_id: UUID | None = None
    publish_at: datetime | None = None
    with_link: bool = True
