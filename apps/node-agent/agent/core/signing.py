import hashlib
import hmac
import json

from agent.core.config import get_settings


def verify_signature(payload: dict, signature: str) -> bool:
    settings = get_settings()
    serialized = json.dumps(payload, separators=(",", ":"), sort_keys=True)
    computed = hmac.new(settings.signing_secret.encode(), serialized.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(computed, signature)
