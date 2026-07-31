import re

from fastapi import HTTPException
from openai import OpenAI, APIError

from core.config import settings

openrouter_client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=settings.openrouter_api_key)

LINK_TOKEN = "{{LINK}}"

# Server-side constants: campaign name and destination link (in build_UTM)
# are not marketer-facing inputs in v1.
CAMPAIGN = "Testing_stage"

BRAND_CONTEXT = "You are a social media copywriter for WSL (Worldwide Shipping & Logistics), a smart shipping platform offering instant quotes, live tracking, and online booking."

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


def make_draft(
    prompt: str,
    platform: str,
    with_link: bool = True,
    previous_caption: str | None = None,
    refinement_note: str | None = None,
) -> str:
    """One platform-tailored caption in a single LLM call (per-box Generate).
    The editable box is what actually gets sent, so the caption is written
    for its platform from the start — no separate tailor step."""
    hashtag_rule = (
        "No hashtags" if platform == "Linkedin" else "Include 3-5 relevant hashtags at the end"
    )
    link_rule = (
        f"End with a short call to action and include the placeholder {LINK_TOKEN} exactly once "
        f"where the link belongs (for example: Get a quote today: {LINK_TOKEN}). Place it before "
        "the hashtags if there are any. Never write a real URL — only the literal placeholder."
        if with_link
        else "Do not include any link, URL, or link placeholder."
    )
    llm_prompt = (
        f"{BRAND_CONTEXT} Write a {platform} post about: {prompt} "
        "Requirements: - Professional but engaging tone\n"
        "- 1-3 short paragraphs\n"
        f"- {hashtag_rule}\n"
        "- No markdown formatting\n"
        f"- {link_rule}"
    )

    if previous_caption and refinement_note:
        llm_prompt += f"\n\nThe marketer wants the current caption revised. Current caption:\n{previous_caption}\n\nRevision instruction: {refinement_note}\nWrite an improved caption that follows the instruction."

    try:
        completion = openrouter_client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[{"role": "user", "content": llm_prompt}],
        )
    except APIError as e:
        # Upstream LLM failure (dead model, rate limit, timeout, provider down).
        # Raise a handled 502 so the client gets a readable error WITH CORS
        # headers, instead of an unhandled 500 that strips them.
        raise HTTPException(
            status_code=502, detail=f"Caption generation failed upstream: {e}"
        ) from e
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
