from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException

from core.auth import get_current_user
from schemas.drafting import DraftOut, DraftRequest, SubmitRequest
from schemas.jobs import JobOut
from services import generation as gen
from services import supabase as db
from services.n8n import post_to_n8n

router = APIRouter()


@router.post("/draft", response_model=DraftOut)
def create_draft(body: DraftRequest, user=Depends(get_current_user)):
    # Stateless: no DB write, no n8n call, no UTM link.
    caption = gen.make_draft(body.prompt, body.previous_caption, body.refinement_note)
    return DraftOut(caption=caption)


@router.post("/submit", response_model=list[JobOut])
def submit(body: SubmitRequest, user=Depends(get_current_user)):
    parent_id = str(body.parent_job_id) if body.parent_job_id else None
    if parent_id:
        parent = db.get_job_row(parent_id)
        if parent is None:
            raise HTTPException(status_code=404, detail="parent job not found")
        if parent["status"] != "rejected":
            raise HTTPException(
                status_code=409,
                detail=f"parent job is not rejected (status '{parent['status']}')",
            )

    # Server-side cap: keep only the last 10 turns even if the client sends more.
    refinement_history = body.refinement_history[-10:] if body.refinement_history else None

    new_rows = []
    for platform in body.platforms:
        # LLM writes the token version (never the real UTM); code substitutes.
        caption_body = gen.normalize_link_token(gen.tailor_caption(platform, body.caption))
        utm_link = gen.build_UTM(platform, gen.CAMPAIGN)
        caption = caption_body.replace(gen.LINK_TOKEN, utm_link)

        new_id = str(uuid4())
        row = {
            "job_id": new_id,
            "parent_job_id": parent_id,
            "platform": platform,
            "caption": caption,
            "caption_body": caption_body,
            "utm_link": utm_link,
            "image_urls": body.image_urls,
            "status": "pending",
            "campaign": gen.CAMPAIGN,
            "refinement_history": refinement_history,
        }
        # Post to n8n BEFORE inserting: a row exists only if n8n actually
        # received it, so a mid-loop failure leaves no orphan pending rows.
        # (Fan-out still isn't atomic — a partial fan-out on failure leaves
        # the parent rejected and retryable.)
        post_to_n8n(new_id, platform, caption, body.image_urls, gen.CAMPAIGN)
        new_rows.append(db.insert_job_row(row))

    # Same request flips the parent out of the actionable queue.
    if parent_id:
        db.update_job_status(parent_id, "superseded")

    return [JobOut.from_row(r) for r in new_rows]
