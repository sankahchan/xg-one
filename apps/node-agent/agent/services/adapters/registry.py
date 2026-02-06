from agent.core.config import get_settings
from agent.services.adapters.base import NodeAdapterBase
from agent.services.adapters.singbox import SingboxNodeAdapter
from agent.services.adapters.v2ray import V2rayNodeAdapter
from agent.services.adapters.xray import XrayNodeAdapter


def get_node_adapters() -> dict[str, NodeAdapterBase]:
    settings = get_settings()
    adapters: dict[str, NodeAdapterBase] = {
        "xray": XrayNodeAdapter(),
        "singbox": SingboxNodeAdapter(),
    }
    if settings.enable_v2ray_adapter:
        adapters["v2ray"] = V2rayNodeAdapter()
    return adapters
