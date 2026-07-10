import os
import re
from typing import Literal, Annotated
from uuid import UUID, uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Depends, UploadFile, File
from pydantic import BaseModel, Field, field_validator
from supabase import create_client
from openai import OpenAI
import httpx

import jwt
import uuid

load_dotenv()

# --- Setup: fail fast at startup if any required env var is missing ---
SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_SECRET_KEY = os.environ["SUPABASE_SECRET_KEY"]
STATUS_API_KEY = os.environ["STATUS_API_KEY"]
# Regenerate needs to call OpenRouter and resubmit to n8n, like agent.py does.
OPENROUTER_API_KEY = os.environ["openrouter_api_key"]
N8N_WEBHOOK_URL = os.environ["n8n_webhook_url"]

supabase = create_client(SUPABASE_URL, SUPABASE_SECRET_KEY)
openrouter_client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=OPENROUTER_API_KEY)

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


@app.get("/jobs/{job_id}/history")
def get_job_history(job_id: UUID, user = Depends(get_current_user)):
    # Walk parent_job_id upward from the requested job to the root.
    # Ancestors only — no descendants or sibling branches.
    chain: list[dict] = []
    current_id: str | None = str(job_id)

    while current_id is not None:
        result = (
            supabase.table("message")
            .select("*")
            .eq("job_id", current_id)
            .execute()
        )
        if not result.data:
            # First lookup missing = unknown job; a missing parent
            # mid-chain just ends the lineage.
            if not chain:
                raise HTTPException(status_code=404, detail="job not found")
            break
        row = result.data[0]
        chain.append(row)
        current_id = row["parent_job_id"]

    # chain is requested→root; the response is oldest-first (root→requested).
    chain.reverse()
    return [serialize_job(row) for row in chain]

# --- Regenerate helpers: duplicated from agent.py (two call sites, not
#     worth a shared module — see SPEC "Locked decisions"). ---

def make_captions(platform: str, topic: str, previous_caption: str, revision_note: str) -> str:
    prompt = f" You are a social media copywriter for WSL (Worldwide Shipping & Logistics), a smart shipping platform offering instant quotes, live tracking, and online booking. Write a {platform} post about: {topic} Requirements: - Professional but engaging tone\n- 1-3 short paragraphs\n- End with a relevant call to action\n- No hashtags for LinkedIn, 3-5 hashtags for Facebook\n- Do NOT include any markdown formatting\n- End with a short call to action inviting them to learn more or get a quote, and include the placeholder {LINK_TOKEN} exactly once where the link belongs, as part of the call to action (for example: Get a quote today: {LINK_TOKEN}). Place it before the hashtags if there are any. Never write a real URL — only the literal {LINK_TOKEN} placeholder. "

    if previous_caption and revision_note:
        prompt += f"\n\nA previous caption was rejected by the marketing team. Previous caption:\n{previous_caption}\n\nRevision instruction: {revision_note}\nWrite an improved caption that follows the instruction."

    completion = openrouter_client.chat.completions.create(
        model="liquid/lfm-2.5-1.2b-instruct:free",
        messages=[{"role": "user", "content": prompt}],
    )
    return completion.choices[0].message.content


def build_UTM(platform: str, campaign: str) -> str:
    base_url = "https://www.worldwideshippingandlogistics.com/"
    return f"{base_url}?utm_source={platform.lower()}&utm_medium=social&utm_campaign={campaign.lower()}"


def normalize_link_token(caption_body: str) -> str:
    """The model must place LINK_TOKEN exactly once; if it omitted or
    duplicated it, strip strays and append one at the end."""
    if caption_body.count(LINK_TOKEN) != 1:
        caption_body = caption_body.replace(LINK_TOKEN, "").rstrip() + f"\n\n{LINK_TOKEN}"
    return caption_body


def post_to_n8n(job_id: str, platform: str, topic: str, caption: str, image_urls: list, campaign: str):
    payload = {
        "job_id": job_id,
        "platform": platform,
        "topic": topic,
        "caption": caption,
        "image_urls": image_urls,
        "campaign": campaign,
    }
    response = httpx.post(N8N_WEBHOOK_URL, json=payload, timeout=90.0)
    response.raise_for_status()
    return response.json()


MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB


@app.post("/images")
async def post_images(image: Annotated[UploadFile, File()], user = Depends(get_current_user)):
    # only accept real images so nobody
    # can host executable content (HTML/SVG) under it.
    if not (image.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="file must be an image")

    data = await image.read()
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=400, detail="image exceeds 5 MB")

    # uuid prefix keeps concurrent uploads of the same filename from colliding
    path = f"uploads/{uuid4()}-{image.filename}"

    supabase.storage.from_("wsl_fileBucket").upload(
        path,
        data,
        {"content-type": image.content_type},
    )
    public_url = supabase.storage.from_("wsl_fileBucket").get_public_url(path)

    return {"image_url": public_url}



class RegenerateRequest(BaseModel):
    feedback: str
    platforms: list[Literal["Linkedin", "Facebook"]] = Field(min_length=1)
    image_urls: list[str] | None = None

    @field_validator("image_urls")
    @classmethod
    def image_urls_non_empty(cls, v):
        if v is not None and len(v) < 1:
            raise ValueError("image_urls must have at least one item when provided")
        return v


@app.post("/jobs/{job_id}/regenerate")
def regenerate_job(job_id: UUID, body: RegenerateRequest, user = Depends(get_current_user)):
    # Load the parent job: 404 if unknown, 409 if it isn't rejected.
    result = supabase.table("message").select("*").eq("job_id", str(job_id)).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="job not found")
    parent = result.data[0]
    if parent["status"] != "rejected":
        raise HTTPException(
            status_code=409,
            detail=f"job is not rejected (status '{parent['status']}')",
        )

    # Body override wins; otherwise carry the parent's image list unchanged.
    image_urls = body.image_urls if body.image_urls is not None else parent["image_urls"]

    new_rows = []
    for platform in body.platforms:
        # LLM writes the token version (never the real UTM); code substitutes.
        caption_body = make_captions(
            platform,
            parent["topic"],
            previous_caption=parent["caption_body"],
            revision_note=body.feedback,
        )
        caption_body = normalize_link_token(caption_body)
        utm_link = build_UTM(platform, parent["campaign"])
        caption = caption_body.replace(LINK_TOKEN, utm_link)

        new_id = str(uuid4())
        row = {
            "job_id": new_id,
            "parent_job_id": str(job_id),
            "platform": platform,
            "topic": parent["topic"],
            "caption": caption,
            "caption_body": caption_body,
            "utm_link": utm_link,
            "image_urls": image_urls,
            "status": "pending",
            "campaign": parent["campaign"],
        }
        # Post to n8n BEFORE inserting: a child row exists only if n8n
        # actually received it, so a mid-loop failure leaves no orphan
        # pending rows. Each platform is its own independent Telegram
        # approval, like agent.py. (Fan-out still isn't atomic — the n8n
        # side-effect can't be rolled back — so a partial fan-out on
        # failure leaves the parent rejected and retryable.)
        post_to_n8n(new_id, platform, parent["topic"], caption, image_urls, parent["campaign"])
        inserted = supabase.table("message").insert(row).execute()
        new_rows.append(inserted.data[0])

    # Same request flips the parent out of the actionable queue.
    supabase.table("message").update(
        {"status": "superseded", "updated_at": "now()"}
    ).eq("job_id", str(job_id)).execute()

    return [serialize_job(r) for r in new_rows]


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
