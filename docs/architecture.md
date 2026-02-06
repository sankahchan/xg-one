# XG-One Architecture

## Control Plane

- FastAPI (`apps/control-api`) exposes `/api/v1` for auth, users, nodes, inbounds, profiles, usage, and ops.
- PostgreSQL stores panel state and audit history.
- Redis + Celery handle async sync tasks and scheduled reconciliation.
- Adapter abstraction supports xray/sing-box and optional v2ray.

## Node Plane

- Node agent (`apps/node-agent`) exposes `/agent/*` endpoints.
- Control payloads are signed (HMAC now; migrate to mTLS + detached signatures in hardening phase).
- Agent validates bundles, applies runtime config via adapter, and reports usage/events.
- Agent maintains self-signed certificate material and exposes `/agent/trust` + `/agent/trust/rotate` for fingerprint-pinned rotation.

## Admin UI

- React + Vite app (`apps/admin-web`) with English/Burmese i18n and light/dark themes.
- UI-kit shared tokens/components in `packages/ui-kit`.
- API client abstraction in `packages/api-client`.

## Deployment

- `deploy/compose/control-plane.yml` for API, worker, PostgreSQL, Redis, and admin web.
- `deploy/compose/node.yml` for node-agent + xray + sing-box runtime services.
