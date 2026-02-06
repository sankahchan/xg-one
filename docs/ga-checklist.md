# GA Release Checklist

Use this checklist before tagging `v1.0.0`.

## Product readiness
- All v1 screens are present: Dashboard, Users, Nodes, Inbounds, Subscriptions, Settings.
- EN/MM locale parity verified (no fallback keys visible in UI).
- Light/Dark themes verified for each screen and modal.
- Importer wizard validated for Marzban and 3x-ui flows (preview -> apply).

## Importer bug-bash matrix
- Marzban import with explicit inbounds and no conflicts.
- Marzban import with port conflicts (`skip`, `renumber`, `overwrite`).
- Marzban import with manual protocol mapping and `create_missing_inbounds=false`.
- 3x-ui import with mixed client states and duplicate users.
- Preview warnings are actionable and apply warnings are persisted in audit logs.

## Security and operations
- Admin JWT + refresh + session revoke flow validated.
- TOTP login/verify tested with valid and invalid codes.
- Node trust rotation validated (`/nodes/{id}/trust/rotate`) and fingerprints match.
- Backup snapshot export, preview import, and apply import tested in merge and replace modes.
- Dependency/license checks pass (`scripts/check-licenses.sh`).

## Performance and reliability
- API P95 list endpoints < 300ms on 10k seeded users.
- Validate with `npm run perf:seed` and `npm run perf:users-list`.
- Importer apply runs complete without uncaught exceptions on large payload samples.
- Queue/worker tasks recover after process restart (Redis + Celery smoke test).
- Observability endpoints healthy (`/health`, `/metrics`) and logs structured JSON.

## Release and rollback
- Run pre-cut gate: `npm run release:check`.
- Compose manifests tested for 1-node and 3-node environments.
- `NOTICE` and license attribution updated for all third-party additions.
- Release notes include breaking/non-breaking API changes.
- Backup artifact created before rollout and restore drill performed.
- Rollback procedure documented and dry-run completed.
