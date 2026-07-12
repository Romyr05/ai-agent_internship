from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class DraftRequest(BaseModel):
    prompt: str
    previous_caption: str | None = None
    refinement_note: str | None = None


class DraftOut(BaseModel):
    caption: str


class SubmitRequest(BaseModel):
    caption: str
    platforms: list[Literal["Linkedin", "Facebook"]] = Field(min_length=1)
    image_urls: list[str] = Field(min_length=1)
    parent_job_id: UUID | None = None
    refinement_history: list[Any] | None = None
