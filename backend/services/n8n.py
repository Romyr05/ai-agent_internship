import httpx

from core.config import settings


def post_to_n8n(job_id: str, platform: str, topic: str, caption: str, image_urls: list, campaign: str):
    payload = {
        "job_id": job_id,
        "platform": platform,
        "topic": topic,
        "caption": caption,
        "image_urls": image_urls,
        "campaign": campaign,
    }
    response = httpx.post(settings.n8n_webhook_url, json=payload, timeout=90.0)
    response.raise_for_status()
    return response.json()
