from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from core.auth import get_current_user
from schemas.jobs import JobOut
from services import supabase as db

router = APIRouter()


@router.get("/jobs", response_model=list[JobOut])
def list_jobs(
    status: str | None = None,
    campaign: str | None = None,
    user=Depends(get_current_user),
):
    statuses = status.split(",") if status else None
    return [JobOut.from_row(row) for row in db.list_job_rows(statuses, campaign)]


@router.get("/jobs/{job_id}", response_model=JobOut)
def get_job(job_id: UUID, user=Depends(get_current_user)):
    row = db.get_job_row(str(job_id))
    if row is None:
        raise HTTPException(status_code=404, detail="job not found")
    return JobOut.from_row(row)


@router.get("/jobs/{job_id}/history", response_model=list[JobOut])
def get_job_history(job_id: UUID, user=Depends(get_current_user)):
    # Walk parent_job_id upward from the requested job to the root.
    # Ancestors only — no descendants or sibling branches.
    chain: list[dict] = []
    current_id: str | None = str(job_id)

    while current_id is not None:
        row = db.get_job_row(current_id)
        if row is None:
            # First lookup missing = unknown job; a missing parent
            # mid-chain just ends the lineage.
            if not chain:
                raise HTTPException(status_code=404, detail="job not found")
            break
        chain.append(row)
        current_id = row["parent_job_id"]

    # chain is requested→root; the response is oldest-first (root→requested).
    chain.reverse()
    return [JobOut.from_row(row) for row in chain]
