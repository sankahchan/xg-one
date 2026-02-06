# Performance Validation

This runbook validates the v1 target:

- `GET /api/v1/users` P95 latency under **300ms** with a **10k users** dataset.

## Prerequisites

- Control API running locally on `http://127.0.0.1:8000`.
- Default admin credentials available (`admin` / `admin123`) or custom credentials passed to scripts.

## 1) Seed 10k users

From repo root:

```bash
npm run perf:seed
```

Or with Make:

```bash
make perf-seed
```

This seeds users with prefix `load-user-*` and resets that prefix first.

## 2) Run users list latency benchmark

From repo root:

```bash
npm run perf:users-list
```

Or with Make:

```bash
make perf-bench
```

The benchmark does:

- login via `/api/v1/auth/login`
- warm-up requests
- measured requests against `/api/v1/users?limit=200&offset=0`
- reports mean/p50/p90/p95/p99/max and exits non-zero when P95 exceeds threshold.

## 3) Custom benchmark options

```bash
cd apps/control-api
python3 scripts/benchmark_users_list.py \
  --base-url http://127.0.0.1:8000/api/v1 \
  --username admin \
  --password admin123 \
  --requests 300 \
  --warmup 30 \
  --limit 200 \
  --threshold-ms 300 \
  --json
```
