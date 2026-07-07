import os
from typing import Literal
from uuid import UUID

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from supabase import create_client

load_dotenv()

# --- Setup: fail fast at startup if any required env var is missing ---
SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_SECRET_KEY = os.environ["SUPABASE_SECRET_KEY"]
STATUS_API_KEY = os.environ["STATUS_API_KEY"]

supabase = create_client(SUPABASE_URL, SUPABASE_SECRET_KEY)

app = FastAPI()

TERMINAL_STATUSES = {"posted", "failed", "expired", "superseded"}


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


@app.post("/webhook-callback")
def webhook_callback(payload: Callback):
    job_id = str(payload.job_id)

    # Call 1 (READ): fetch the current row, if any
    existing = (
        supabase.table("message")
        .select("status")
        .eq("job_id", job_id)
        .execute()
    )

    # Terminal-state guard: never overwrite a finished job
    if existing.data and existing.data[0]["status"] in TERMINAL_STATUSES:
        raise HTTPException(
            status_code=409,
            detail=f"job is already in terminal state '{existing.data[0]['status']}'",
        )

    # Call 2 (WRITE): upsert — insert if new, overwrite if retry
    row = payload.model_dump(mode="json")
    row["updated_at"] = "now()"
    supabase.table("message").upsert(row, on_conflict="job_id").execute()

    return {"job_id": job_id, "status": payload.status}


@app.get("/status/{job_id}")
def get_status(job_id: UUID, x_api_key: str = Header(default="")):
    # Static-token gate: this is the only publicly routed endpoint
    if x_api_key != STATUS_API_KEY:
        raise HTTPException(status_code=403, detail="invalid API key")

    result = (
        supabase.table("message")
        .select("status, feedback")
        .eq("job_id", str(job_id))
        .execute()
    )

    # 404 = no verdict yet; the agent treats this as "pending"
    if not result.data:
        raise HTTPException(status_code=404, detail="job not found")

    return {
        "job_id": str(job_id),
        "status": result.data[0]["status"],
        "feedback": result.data[0]["feedback"],
    }
