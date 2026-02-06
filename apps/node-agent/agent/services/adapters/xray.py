from agent.services.adapters.base import NodeAdapterBase


class XrayNodeAdapter(NodeAdapterBase):
    name = "xray"

    def validate(self, bundle: dict) -> dict:
        if bundle.get("core") != "xray":
            return {"ok": False, "errors": ["Mismatched core for Xray adapter"]}
        return {"ok": True, "errors": []}

    def apply(self, bundle: dict) -> dict:
        return {"status": "applied", "bundle_hash": str(hash(str(bundle)))}
