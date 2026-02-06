from app.core.config import get_settings
from app.services.adapters.base import AdapterBase
from app.services.adapters.singbox import SingboxAdapter
from app.services.adapters.v2ray import V2rayAdapter
from app.services.adapters.xray import XrayAdapter


def get_adapters() -> dict[str, AdapterBase]:
    settings = get_settings()
    adapters: dict[str, AdapterBase] = {
        "xray": XrayAdapter(),
        "singbox": SingboxAdapter(),
    }
    if settings.enable_v2ray_adapter:
        adapters["v2ray"] = V2rayAdapter()
    return adapters
