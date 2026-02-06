from app.services.adapters.base import AdapterBase


class V2rayAdapter(AdapterBase):
    name = "v2ray"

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
            "vmess",
            "vless",
            "trojan",
            "shadowsocks",
            "socks",
            "http",
            "dokodemo-door",
        }
        if protocol not in valid_protocols:
            return {"ok": False, "errors": [f"Protocol {protocol} not supported by v2ray"]}
        return {"ok": True, "errors": []}

    def apply(self, bundle: dict) -> dict:
        return {"status": "applied", "core": self.name, "bundle_hash": str(hash(str(bundle)))}

    def collect_metrics(self) -> dict:
        return {"active_connections": 0, "cpu": 0.0, "memory_mb": 0}
