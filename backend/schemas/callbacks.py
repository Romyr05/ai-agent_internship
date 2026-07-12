from typing import Literal
from uuid import UUID

from pydantic import BaseModel


# --- Payload contract: FastAPI rejects anything that doesn't match (422) ---
class Callback(BaseModel):
    job_id: UUID
    platform: str
    # Legacy agent.py field; web-app jobs have no topic, so the n8n echo
    # may omit it or send null.
    topic: str | None = None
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
