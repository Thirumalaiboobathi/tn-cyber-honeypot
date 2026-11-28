from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    database_url: str = "postgresql+psycopg://honeypot:honeypot@localhost:5433/honeypot"
    jwt_secret: str = "change-me"
    jwt_hours: int = 12
    aws_profile: str | None = None
    aws_region: str = "ap-south-1"
    bedrock_model_id: str = ""
    telegram_bot_token: str = ""
    seed_admin_email: str = ""
    seed_admin_password: str = ""
    seed_investigator_email: str = ""
    seed_investigator_password: str = ""


settings = Settings()
