import secrets

from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://tender_user:tender_pass@localhost:5432/tender_db"

    ai_provider: str = "openai"
    openai_api_key: str = ""
    ai_model: str = "gpt-4o"

    telegram_bot_token: str = ""

    caterme_imap_host: str = "imap.gmail.com"
    caterme_imap_port: int = 993
    caterme_email: str = ""
    caterme_email_password: str = ""

    bicotender_api_key: str = ""
    eis_soap_token: str = ""

    app_secret_key: str = ""

    @field_validator("app_secret_key", mode="before")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        if not v or v == "change-me":
            return secrets.token_urlsafe(32)
        return v
    app_debug: bool = False
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    default_monitoring_interval_hours: int = 12
    request_delay_seconds: int = 3

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
