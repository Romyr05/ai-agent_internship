import re

from openai import OpenAI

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


def make_draft(prompt: str, previous_caption: str | None = None, refinement_note: str | None = None) -> str:
    """Platform-agnostic base caption for the editor. No hashtags, no
    links, no LINK_TOKEN — platform rules and the UTM link are applied
    at submit time by tailor_caption."""
    llm_prompt = (
        f"{BRAND_CONTEXT} Write a platform-agnostic social media caption about: {prompt} "
        "Requirements: - Professional but engaging tone\n"
        "- 1-3 short paragraphs\n"
        "- End with a short call to action inviting them to learn more or get a quote\n"
        "- No hashtags, no links, no markdown formatting — the caption will be adapted per platform and the link added at submit time."
    )

    if previous_caption and refinement_note:
        llm_prompt += f"\n\nThe marketer wants the current caption revised. Current caption:\n{previous_caption}\n\nRevision instruction: {refinement_note}\nWrite an improved caption that follows the instruction."

    completion = openrouter_client.chat.completions.create(
        model="tencent/hy3:free",
        messages=[{"role": "user", "content": llm_prompt}],
    )
    return completion.choices[0].message.content


def tailor_caption(platform: str, base_caption: str) -> str:
    """Adapt the approved base caption to one platform's rules. The LLM
    writes the LINK_TOKEN placeholder (never a real URL); code
    substitutes the UTM link afterwards."""
    llm_prompt = (
        f"{BRAND_CONTEXT} Below is an approved base caption. Rewrite it as a {platform} post. "
        "Requirements: - Keep the message, tone, and structure of the base caption; adapt it, don't reinvent it\n"
        "- No hashtags for LinkedIn, 3-5 hashtags for Facebook\n"
        "- Do NOT include any markdown formatting\n"
        f"- End with a short call to action and include the placeholder {LINK_TOKEN} exactly once where the link belongs, as part of the call to action (for example: Get a quote today: {LINK_TOKEN}). Place it before the hashtags if there are any. Never write a real URL — only the literal {LINK_TOKEN} placeholder.\n\n"
        f"Base caption:\n{base_caption}"
    )

    completion = openrouter_client.chat.completions.create(
        model="tencent/hy3:free",
        messages=[{"role": "user", "content": llm_prompt}],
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
