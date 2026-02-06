# XG-One

XG-One is an API-first, multi-protocol control panel for Xray/Sing-box ecosystems.

## Key features

- Multi-protocol control plane for Xray + Sing-box (optional v2ray adapter).
- Node agent with signed apply flow and certificate fingerprint pinning.
- Admin node trust rotation flow (`/nodes/{id}/trust/*`) and agent cert lifecycle endpoints.
- Migration importer for Marzban and 3x-ui exports (preview + apply).
- Polished responsive dashboard with EN/MM and light/dark themes.

## Monorepo layout

- `apps/control-api`: FastAPI control plane
- `apps/node-agent`: Node-side secure apply/report agent
- `apps/admin-web`: React admin dashboard (EN/MM, light/dark)
- `packages/ui-kit`: Shared design system components and tokens
- `packages/api-client`: Typed TS API client used by admin-web
- `deploy/compose`: Docker Compose manifests for control plane and node
- `docs`: Architecture, API, and runbooks

## Docs quick links

- Architecture: `docs/architecture.md`
- API: `docs/api.md`
- Runbook: `docs/runbook.md`
- Performance: `docs/performance.md`
- Release process: `docs/release-process.md`
- GA checklist: `docs/ga-checklist.md`

## Quick start

```bash
# 1) control API
cd apps/control-api
python3 -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
uvicorn app.main:app --reload --port 8000

# 2) admin web
cd ../admin-web
npm install
npm run dev

# 3) node agent
cd ../node-agent
python3 -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
uvicorn agent.main:app --reload --port 8100
```

## One-command VPS install

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/sankahchan/xg-one/main/scripts/install.sh)
```

Installer behavior:
- Generates a random admin username/password on first install.
- Reuses the same credentials on re-runs from `${XG_ONE_ENV_FILE:-/opt/xg-one/.install.env}`.
- Prints the credentials in the install summary.

Optional install flags:

```bash
XG_ONE_INSTALL_DIR=/srv/xg-one \
XG_ONE_BRANCH=main \
XG_ONE_START_NODE_STACK=true \
bash <(curl -fsSL https://raw.githubusercontent.com/sankahchan/xg-one/main/scripts/install.sh)
```

## Docker Compose

```bash
docker compose -f deploy/compose/control-plane.yml up --build
```

- Admin UI: `http://localhost:3000`
- Control API: `http://localhost:8000/api/v1/health`

## E2E smoke tests (Playwright)

```bash
npm run install:e2e
npm run test:e2e
```

By default, smoke tests mock API responses for fast UI validation.  
Use real backend APIs with: `E2E_MOCK_API=false npm run test:e2e`.

## API performance check

```bash
npm run perf:seed
npm run perf:users-list
```

## Release workflow

```bash
npm run release:check
npm run release:prepare -- --version 1.0.0
```

GitHub manual workflow: `.github/workflows/release-candidate.yml`.

## License

AGPL-3.0. See `LICENSE` and `NOTICE`.
