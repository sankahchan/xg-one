import hashlib
import hmac
import json

from app.core.config import get_settings


def sign_payload(payload: dict) -> str:
    settings = get_settings()
    serialized = json.dumps(payload, separators=(",", ":"), sort_keys=True)
    return hmac.new(settings.signing_secret.encode(), serialized.encode(), hashlib.sha256).hexdigest()
