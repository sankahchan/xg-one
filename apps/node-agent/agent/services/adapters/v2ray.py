from agent.services.adapters.base import NodeAdapterBase


class V2rayNodeAdapter(NodeAdapterBase):
    name = "v2ray"

    def validate(self, bundle: dict) -> dict:
        if bundle.get("core") != "v2ray":
            return {"ok": False, "errors": ["Mismatched core for v2ray adapter"]}
        return {"ok": True, "errors": []}

    def apply(self, bundle: dict) -> dict:
        return {"status": "applied", "bundle_hash": str(hash(str(bundle)))}
