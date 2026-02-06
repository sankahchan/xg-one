from fastapi import APIRouter

from app.api.v1 import auth, imports, inbounds, nodes, ops, profiles, rbac, subscriptions, usage, users

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(nodes.router)
api_router.include_router(inbounds.router)
api_router.include_router(profiles.router)
api_router.include_router(subscriptions.router)
api_router.include_router(imports.router)
api_router.include_router(usage.router)
api_router.include_router(ops.router)
api_router.include_router(rbac.router)
