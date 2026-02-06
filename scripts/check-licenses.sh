#!/usr/bin/env bash
set -euo pipefail

if [[ ! -f LICENSE ]]; then
  echo "LICENSE file missing"
  exit 1
fi

if ! grep -q "GNU AFFERO GENERAL PUBLIC LICENSE" LICENSE; then
  echo "LICENSE must declare AGPL"
  exit 1
fi

if [[ ! -f NOTICE ]]; then
  echo "NOTICE file missing"
  exit 1
fi

echo "License checks passed"
