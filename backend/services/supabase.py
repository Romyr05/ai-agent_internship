from supabase import create_client

from core.config import settings

supabase = create_client(settings.supabase_url, settings.supabase_secret_key)


def get_job_row(job_id: str) -> dict | None:
    result = supabase.table("message").select("*").eq("job_id", job_id).execute()
    return result.data[0] if result.data else None


def list_job_rows(statuses: list[str] | None, campaign: str | None) -> list[dict]:
    query = supabase.table("message").select("*").order("created_at", desc=True)
    if statuses:
        query = query.in_("status", statuses)
    if campaign:
        query = query.eq("campaign", campaign)
    return query.execute().data


def get_job_status_row(job_id: str) -> dict | None:
    result = (
        supabase.table("message")
        .select("status, feedback")
        .eq("job_id", job_id)
        .execute()
    )
    return result.data[0] if result.data else None


def max_batch_seq() -> int:
    # Legacy rows have batch_seq NULL, and Postgres sorts NULLs first in
    # descending order — filter them out so the first row is the real max.
    result = (
        supabase.table("message")
        .select("batch_seq")
        .not_.is_("batch_seq", "null")
        .order("batch_seq", desc=True)
        .limit(1)
        .execute()
    )
    return result.data[0]["batch_seq"] if result.data else 0


def insert_job_row(row: dict) -> dict:
    return supabase.table("message").insert(row).execute().data[0]


def update_job_status(job_id: str, status: str) -> None:
    supabase.table("message").update(
        {"status": status, "updated_at": "now()"}
    ).eq("job_id", job_id).execute()


def upsert_job_row(row: dict) -> None:
    supabase.table("message").upsert(row, on_conflict="job_id").execute()


def upload_image(path: str, data: bytes, content_type: str) -> str:
    supabase.storage.from_("wsl_fileBucket").upload(path, data, {"content-type": content_type})
    return supabase.storage.from_("wsl_fileBucket").get_public_url(path)
