import httpx
from datetime import datetime

from core.config import settings


def post_to_n8n(job_id: str, platform: str, caption: str, image_urls: list, campaign: str, publish_at: datetime | None):
    payload = {
        "job_id": job_id,
        "platform": platform,
        "caption": caption,
        "image_urls": image_urls,
        "campaign": campaign,
        "publish_at": publish_at.isoformat() if publish_at else None,
    }
    response = httpx.post(settings.n8n_webhook_url, json=payload, timeout=90.0)
    response.raise_for_status()
    return response.json()
