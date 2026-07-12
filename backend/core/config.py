from dotenv import load_dotenv
from pydantic_settings import BaseSettings

# Repo-root .env when run locally, /docker/fastapi/.env on the VPS;
# Settings then reads from the process environment (case-insensitive).
load_dotenv()


class Settings(BaseSettings):
    supabase_url: str
    supabase_secret_key: str
    status_api_key: str
    openrouter_api_key: str
    n8n_webhook_url: str


settings = Settings()  # fails fast at startup if any env var is missing
