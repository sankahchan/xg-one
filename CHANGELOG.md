# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

## [1.0.0] - 2026-02-05
### Added
- Full control-plane APIs for auth/sessions, users, nodes, inbounds, profiles, subscriptions, usage, imports, backup, and ops metrics.
- Multi-runtime support with Xray and Sing-box adapters plus optional v2ray compatibility flag.
- Node-agent trust lifecycle endpoints with certificate fingerprint pinning and rotation.
- Import pipelines for Marzban and 3x-ui with preview, conflict strategies (`skip`/`renumber`/`overwrite`), and protocol mapping.
- Backup/restore snapshot export, preview, and apply flows.
- Full admin dashboard with six v1 screens, EN/MM localization, and light/dark themes.
- Docker Compose deployments for control plane and node plane with health checks and restart policies.
- Playwright smoke test suite and release automation scripts/workflows.

### Changed
- Admin web production container now serves static build through Nginx and is exposed at `localhost:3000` in compose.
- CORS defaults and runbooks updated for local ports `3000` and `5173`.
- Release process now uses unified `release_manager.py` for checks, version bumps, and notes generation.

### Fixed
- Importer protocol mapping now handles case/whitespace safely and reports unsupported mappings clearly.
- Import apply flow now enforces preview-first behavior to avoid stale payload apply actions.
- Backup replace test/data path aligned with required baseline profile coverage to prevent downstream apply regressions.

## [0.1.0] - 2026-02-05
### Added
- Initial XG-One MVP (control API, node agent, admin web, compose deploys, and CI checks).
