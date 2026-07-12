from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from core.auth import require_status_api_key
from schemas.callbacks import Callback, CallbackResult, StatusOut
from services import supabase as db
from services.generation import split_caption

router = APIRouter()

TERMINAL_STATUSES = {"posted", "failed", "expired", "superseded"}


@router.post("/webhook-callback", response_model=CallbackResult)
def webhook_callback(payload: Callback):
    job_id = str(payload.job_id)

    # Call 1 (READ): fetch the current row, if any.
    # Terminal-state guard: never overwrite a finished job.
    existing = db.get_job_status_row(job_id)
    if existing and existing["status"] in TERMINAL_STATUSES:
        raise HTTPException(
            status_code=409,
            detail=f"job is already in terminal state '{existing['status']}'",
        )

    # Call 2 (WRITE): upsert — insert if new, overwrite if retry.
    # caption_body/utm_link are derived here, not sent by n8n: the link is
    # found in the caption itself, not reconstructed.
    row = payload.model_dump(mode="json")
    row["caption_body"], row["utm_link"] = split_caption(payload.caption)
    row["updated_at"] = "now()"
    db.upsert_job_row(row)

    return CallbackResult(job_id=job_id, status=payload.status)


@router.get("/status/{job_id}", response_model=StatusOut, dependencies=[Depends(require_status_api_key)])
def get_status(job_id: UUID):
    row = db.get_job_status_row(str(job_id))

    # 404 = no verdict yet; the agent treats this as "pending"
    if row is None:
        raise HTTPException(status_code=404, detail="job not found")

    return StatusOut(job_id=str(job_id), status=row["status"], feedback=row["feedback"])
