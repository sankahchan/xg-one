# Release Process

Use this process to cut an RC or GA release safely.

## 1) Validate current branch

From repo root:

```bash
python3 scripts/release_manager.py check
```

Equivalent npm command:

```bash
npm run release:check
```

This runs:

- license check
- compose config validation
- control-api tests
- node-agent tests
- frontend lint + unit tests + build
- frontend Playwright E2E smoke tests

## 2) Prepare release artifacts

```bash
python3 scripts/release_manager.py prepare --version 1.0.0
```

Equivalent npm command:

```bash
npm run release:prepare -- --version 1.0.0
```

This updates versions in:

- `package.json`
- `apps/admin-web/package.json`
- `packages/api-client/package.json`
- `packages/ui-kit/package.json`
- `apps/control-api/pyproject.toml`
- `apps/node-agent/pyproject.toml`

It also:

- ensures `CHANGELOG.md` has a section for the release
- creates release notes template at `docs/releases/v1.0.0.md`

## 3) Fill release notes + changelog

- Update `CHANGELOG.md` placeholders under the target version.
- Fill `docs/releases/vX.Y.Z.md` with concrete highlights and migration notes.

## 4) Final verification + tag

- Re-run `npm run release:check`.
- Commit release changes.
- Create annotated tag: `git tag -a vX.Y.Z -m "XG-One vX.Y.Z"`.
- Push branch and tag.

## GitHub automation

- Use workflow **Release Candidate** (`.github/workflows/release-candidate.yml`) for a manual RC cut.
- Inputs:
  - `version` (required)
  - `overwrite_notes` (optional)
- The workflow validates checks, prepares release artifacts, and uploads the updated files bundle.

## Useful commands

```bash
npm run release:bump -- --version 1.0.0
npm run release:notes -- --version 1.0.0
```
