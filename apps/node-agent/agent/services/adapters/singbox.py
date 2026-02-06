from agent.services.adapters.base import NodeAdapterBase


class SingboxNodeAdapter(NodeAdapterBase):
    name = "singbox"

    def validate(self, bundle: dict) -> dict:
        if bundle.get("core") != "singbox":
            return {"ok": False, "errors": ["Mismatched core for Sing-box adapter"]}
        return {"ok": True, "errors": []}

    def apply(self, bundle: dict) -> dict:
        return {"status": "applied", "bundle_hash": str(hash(str(bundle)))}
