import os
import re
from typing import Literal
from uuid import UUID

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Depends
from pydantic import BaseModel
from supabase import create_client

import jwt

load_dotenv()

# --- Setup: fail fast at startup if any required env var is missing ---
SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_SECRET_KEY = os.environ["SUPABASE_SECRET_KEY"]
STATUS_API_KEY = os.environ["STATUS_API_KEY"]

supabase = create_client(SUPABASE_URL, SUPABASE_SECRET_KEY)

app = FastAPI()

TERMINAL_STATUSES = {"posted", "failed", "expired", "superseded"}


from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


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

#NEW SUPABASE ES256
def get_current_user(authorization: str = Header(default="")):
    authorization_parts = authorization.split(" ")

    if not authorization.startswith("Bearer ") or len(authorization_parts) != 2:
        raise HTTPException(status_code=401, detail="missing or invalid Authorization header")

    token = authorization_parts[1]

    jwks_client = jwt.PyJWKClient("https://hvtemofoyvxccmnptimj.supabase.co/auth/v1/.well-known/jwks.json")
    signing_key = jwks_client.get_signing_key_from_jwt(token)

    try:
        payload = jwt.decode(token, signing_key, algorithms=["ES256"], audience="authenticated")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="invalid or expired token")

    return payload

@app.get("/me")
def auth_verification(user = Depends(get_current_user)):
    return{"user_id":user["sub"],"email": user["email"]}


LINK_TOKEN = "{{LINK}}"

# Regex link for the UTM
UTM_LINK_RE = re.compile(r"https://www\.worldwideshippingandlogistics\.com/\?utm_\S*")


def split_caption(caption: str) -> tuple[str, str | None]:
    """Find the UTM link actually present in the caption; return
    (body with the link replaced by LINK_TOKEN, the link) — or
    (caption unchanged, None) if no link is found."""
    match = UTM_LINK_RE.search(caption)
    if not match:
        return caption, None
    link = match.group(0)
    return caption.replace(link, LINK_TOKEN), link


def serialize_job(row: dict) -> dict:
    caption_body = row["caption_body"]
    utm_link = row["utm_link"]
    # Fallback for rows written by the not-yet-updated live pipeline
    if caption_body is None:
        caption_body, utm_link = split_caption(row["caption"])

    return {
        "job_id": row["job_id"],
        "parent_job_id": row["parent_job_id"],
        "platform": row["platform"],
        "topic": row["topic"],
        "caption": row["caption"],
        "caption_without_utm": caption_body,
        "utm_link": utm_link,
        "image_urls": row["image_urls"],
        "status": row["status"],
        "feedback": row["feedback"],
        "campaign": row["campaign"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }

@app.get("/jobs")
def list_jobs(
    status: str | None = None,
    campaign: str | None = None,
    user = Depends(get_current_user),
):
    query = supabase.table("message").select("*").order("created_at", desc=True)

    if status:
        query = query.in_("status", status.split(","))
    if campaign:
        query = query.eq("campaign", campaign)

    result = query.execute()
    return [serialize_job(row) for row in result.data]


@app.get("/jobs/{job_id}")
def get_job(job_id: UUID, user = Depends(get_current_user)):
    result = (
        supabase.table("message")
        .select("*")
        .eq("job_id", str(job_id))
        .execute()
    )

    if not result.data:
        raise HTTPException(status_code=404, detail="job not found")

    return serialize_job(result.data[0])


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

    # Call 2 (WRITE): upsert — insert if new, overwrite if retry.
    # caption_body/utm_link are derived here, not sent by n8n: the link is
    # found in the caption itself, not reconstructed.
    row = payload.model_dump(mode="json")
    row["caption_body"], row["utm_link"] = split_caption(payload.caption)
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
