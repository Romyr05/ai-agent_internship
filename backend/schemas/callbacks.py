from typing import Literal
from uuid import UUID

from pydantic import BaseModel


# --- Payload contract: FastAPI rejects anything that doesn't match (422) ---
class Callback(BaseModel):
    job_id: UUID
    platform: str
    topic: str
    caption: str
    image_urls: list[str]
    status: Literal["pending", "approved", "rejected", "posted", "failed", "expired", "superseded"]
    feedback: str | None = None
    campaign: str


class CallbackResult(BaseModel):
    job_id: str
    status: str


class StatusOut(BaseModel):
    job_id: str
    status: str
    feedback: str | None
