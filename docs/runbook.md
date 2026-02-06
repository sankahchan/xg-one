# Runbook

## Local dev
1. Start control-api on `:8000`.
2. Start node-agent on `:8100`.
3. Start admin-web on `:5173`.
4. Run smoke browser tests: `npm run test:e2e`.

## Default admin
- username: `admin`
- password: `admin123`
- Session inactivity timeout defaults to `session_inactivity_timeout_minutes=720` (12h).

## Compose
- Control plane: `docker compose -f deploy/compose/control-plane.yml up --build`
- Node plane: `docker compose -f deploy/compose/node.yml up --build`
- Validate compose files: `npm run check:compose`
- Admin UI is exposed at `http://localhost:3000`.
- Control API is exposed at `http://localhost:8000`.
- Compose health checks are configured for `postgres`, `redis`, `control-api`, `admin-web`, and `node-agent`.
- Before production use, replace defaults in `apps/control-api/.env` and `apps/node-agent/.env` (especially `SECRET_KEY`, `ADMIN_PASSWORD`, `SIGNING_SECRET`).

## Backup strategy
- PostgreSQL daily dump.
- Redis snapshot every 6h.
- Encrypt backup artifacts before offsite upload.
- API-level snapshot backup is available at `/api/v1/backup/export` with import preview/apply endpoints.

## Incident quick checks
- `/api/v1/health` for control-plane health.
- `/api/v1/metrics` for active user/node counters.
- `/agent/state` on each node for apply drift.
- `/api/v1/nodes/{id}/trust` for pinned-vs-agent cert fingerprint status.
- `/api/v1/auth/sessions` for active/revoked admin sessions.

## Performance checks
- Seed test dataset: `npm run perf:seed`.
- Benchmark users list endpoint: `npm run perf:users-list`.
- Detailed tuning/flags: `docs/performance.md`.

## Release checks
- Run full RC validation: `npm run release:check`.
- Prepare version/changelog/notes: `npm run release:prepare -- --version X.Y.Z`.
- Detailed release flow: `docs/release-process.md`.

## Migration import
- Open Settings -> Migration Importer.
- Paste export JSON (Marzban or 3x-ui), run Preview, then Apply.
- Choose conflict strategy intentionally: `skip`, `renumber`, or `overwrite`.
- Use protocol mapping to bind imported users to existing node inbounds when needed.
- Verify imported users and inbounds in dashboard tables.
