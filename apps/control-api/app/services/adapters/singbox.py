from app.services.adapters.base import AdapterBase


class SingboxAdapter(AdapterBase):
    name = "singbox"

    def render_config(self, profile: dict, inbound: dict, users: list[dict]) -> dict:
        return {
            "core": self.name,
            "inbound": inbound,
            "profile": profile,
            "users": users,
        }

    def validate_config(self, bundle: dict) -> dict:
        protocol = bundle.get("inbound", {}).get("protocol")
        valid_protocols = {
            "vless",
            "vmess",
            "trojan",
            "shadowsocks",
            "wireguard",
            "hysteria2",
            "tuic",
            "socks",
            "http",
        }
        if protocol not in valid_protocols:
            return {"ok": False, "errors": [f"Protocol {protocol} not supported by Sing-box"]}
        return {"ok": True, "errors": []}

    def apply(self, bundle: dict) -> dict:
        return {"status": "applied", "core": self.name, "bundle_hash": str(hash(str(bundle)))}

    def collect_metrics(self) -> dict:
        return {"active_connections": 0, "cpu": 0.0, "memory_mb": 0}
