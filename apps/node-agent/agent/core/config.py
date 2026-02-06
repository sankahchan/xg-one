from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "XG-One Node Agent"
    node_id: str = "node-local"
    node_name: str = "local-node"
    control_api_url: str = "http://localhost:8000"
    sync_interval_seconds: int = 15
    signing_secret: str = "replace-signing-secret"
    enable_v2ray_adapter: bool = False
    cert_store_dir: str = ".agent-certs"
    cert_common_name: str = "xg-one-node-agent"
    cert_validity_days: int = 30


@lru_cache
def get_settings() -> Settings:
    return Settings()
