from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "XG-One Control API"
    environment: str = "dev"
    api_v1_prefix: str = "/api/v1"

    secret_key: str = "change-this-secret"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_minutes: int = 60 * 24 * 7
    session_inactivity_timeout_minutes: int = 60 * 12

    database_url: str = "sqlite:///./xg_one.db"
    redis_url: str = "redis://localhost:6379/0"

    enable_v2ray_adapter: bool = False

    admin_username: str = "admin"
    admin_password: str = "admin123"
    admin_totp_secret: str | None = None

    subscription_base_url: str = "https://xg-one.local"
    signing_secret: str = "replace-signing-secret"
    agent_api_scheme: str = "http"
    agent_api_port: int = 8100
    agent_api_timeout_seconds: int = 10

    cors_origins: List[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:3001",
            "http://127.0.0.1:3001",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
