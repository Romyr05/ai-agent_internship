from pydantic import BaseModel

from services.generation import split_caption


class JobOut(BaseModel):
    job_id: str
    parent_job_id: str | None
    platform: str
    topic: str | None
    caption: str
    caption_without_utm: str
    utm_link: str | None
    image_urls: list[str]
    status: str
    feedback: str | None
    campaign: str
    created_at: str
    updated_at: str
    publish_at: str | None
    batch_id: str | None
    batch_name: str | None
    with_link: bool

    @classmethod
    def from_row(cls, row: dict) -> "JobOut":
        caption_body = row["caption_body"]
        utm_link = row["utm_link"]
        # Fallback for rows written by the not-yet-updated live pipeline
        if caption_body is None:
            caption_body, utm_link = split_caption(row["caption"])

        return cls(
            job_id=row["job_id"],
            parent_job_id=row["parent_job_id"],
            platform=row["platform"],
            topic=row["topic"],
            caption=row["caption"],
            caption_without_utm=caption_body,
            utm_link=utm_link,
            image_urls=row["image_urls"],
            status=row["status"],
            feedback=row["feedback"],
            campaign=row["campaign"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            publish_at=row["publish_at"],
            batch_id=row["batch_id"],
            batch_name=row["batch_name"],
            # Legacy rows predate the column; they were all built with links.
            with_link=row["with_link"] if row["with_link"] is not None else True,
        )
