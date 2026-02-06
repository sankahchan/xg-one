#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if ! command -v docker >/dev/null 2>&1; then
  echo "[check-compose] docker is not installed; skipping compose validation."
  exit 0
fi

validate_file() {
  local file="$1"
  echo "[check-compose] validating ${file}"
  docker compose -f "${file}" config >/dev/null
}

validate_file "${ROOT_DIR}/deploy/compose/control-plane.yml"
validate_file "${ROOT_DIR}/deploy/compose/node.yml"

echo "[check-compose] compose files are valid."
