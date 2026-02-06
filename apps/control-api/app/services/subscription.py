from app.core.config import get_settings


def build_subscription_urls(token: str, formats: list[str]) -> list[str]:
    base = get_settings().subscription_base_url.rstrip("/")
    return [f"{base}/api/v1/subscriptions/{token}?format={fmt}" for fmt in formats]
