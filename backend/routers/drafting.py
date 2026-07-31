from uuid import uuid4
from datetime import datetime,timezone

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
    caption = gen.make_draft(
        body.prompt,
        body.platform,
        body.with_link,
        body.previous_caption,
        body.refinement_note,
    )
    return DraftOut(caption=caption)


@router.post("/submit", response_model=list[JobOut])
def submit(body: SubmitRequest, user=Depends(get_current_user)):
    if body.publish_at is not None and body.publish_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=422, detail="publish_at must be in the future")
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

    # One submit call = one batch; every row shares the id, and the display
    # name is sequential across all submissions (max+1 — see planning.md §3.4).
    batch_id = str(uuid4())
    batch_seq = db.max_batch_seq() + 1
    batch_name = f"marketing_{batch_seq}"

    new_rows = []
    for platform, caption_text in body.captions.items():
        # The marketer's exact text is sent as-is (no server-side LLM rewrite);
        # code only swaps {{LINK}} for the real per-platform UTM — or strips
        # it entirely for a no-link submission.
        if body.with_link:
            caption_body = gen.normalize_link_token(caption_text)
            utm_link = gen.build_UTM(platform, gen.CAMPAIGN)
            caption = caption_body.replace(gen.LINK_TOKEN, utm_link)
        else:
            caption_body = caption_text.replace(gen.LINK_TOKEN, "").strip()
            utm_link = None
            caption = caption_body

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
            "publish_at": body.publish_at.isoformat() if body.publish_at else None,
            "batch_id": batch_id,
            "batch_seq": batch_seq,
            "batch_name": batch_name,
            "with_link": body.with_link,
        }
        # Post to n8n BEFORE inserting: a row exists only if n8n actually
        # received it, so a mid-loop failure leaves no orphan pending rows.
        # (Fan-out still isn't atomic — a partial fan-out on failure leaves
        # the parent rejected and retryable.)
        post_to_n8n(new_id, platform, caption, body.image_urls, gen.CAMPAIGN, body.publish_at)
        new_rows.append(db.insert_job_row(row))

    # Same request flips the parent out of the actionable queue.
    if parent_id:
        db.update_job_status(parent_id, "superseded")

    return [JobOut.from_row(r) for r in new_rows]
