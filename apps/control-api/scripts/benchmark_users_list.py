#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import statistics
import time

import httpx


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Benchmark /users list endpoint latency and assert P95 threshold."
    )
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000/api/v1",
        help="Control API base URL (including /api/v1).",
    )
    parser.add_argument("--username", default="admin", help="Admin username for login.")
    parser.add_argument("--password", default="admin123", help="Admin password for login.")
    parser.add_argument("--requests", type=int, default=200, help="Number of measured requests.")
    parser.add_argument("--warmup", type=int, default=20, help="Warm-up request count.")
    parser.add_argument("--limit", type=int, default=200, help="List endpoint limit parameter.")
    parser.add_argument("--threshold-ms", type=float, default=300.0, help="P95 target in milliseconds.")
    parser.add_argument("--timeout", type=float, default=10.0, help="Per-request timeout in seconds.")
    parser.add_argument("--json", action="store_true", help="Print JSON summary.")
    return parser.parse_args()


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    if len(values) == 1:
        return values[0]
    ordered = sorted(values)
    k = (len(ordered) - 1) * p
    floor = math.floor(k)
    ceil = math.ceil(k)
    if floor == ceil:
        return ordered[int(k)]
    lower = ordered[floor]
    upper = ordered[ceil]
    return lower + (upper - lower) * (k - floor)


def login(client: httpx.Client, username: str, password: str) -> str:
    response = client.post("/auth/login", json={"username": username, "password": password})
    response.raise_for_status()
    return response.json()["access_token"]


def measure_list_users(
    client: httpx.Client, token: str, request_count: int, warmup_count: int, limit: int
) -> list[float]:
    headers = {"Authorization": f"Bearer {token}"}
    params = {"limit": limit, "offset": 0}

    for _ in range(warmup_count):
        response = client.get("/users", params=params, headers=headers)
        response.raise_for_status()

    latencies: list[float] = []
    for _ in range(request_count):
        start = time.perf_counter()
        response = client.get("/users", params=params, headers=headers)
        response.raise_for_status()
        elapsed_ms = (time.perf_counter() - start) * 1000
        latencies.append(elapsed_ms)
    return latencies


def summarize(latencies: list[float], threshold_ms: float) -> dict:
    p50 = percentile(latencies, 0.50)
    p90 = percentile(latencies, 0.90)
    p95 = percentile(latencies, 0.95)
    p99 = percentile(latencies, 0.99)
    avg = statistics.fmean(latencies) if latencies else 0.0
    return {
        "count": len(latencies),
        "mean_ms": round(avg, 2),
        "p50_ms": round(p50, 2),
        "p90_ms": round(p90, 2),
        "p95_ms": round(p95, 2),
        "p99_ms": round(p99, 2),
        "max_ms": round(max(latencies) if latencies else 0.0, 2),
        "threshold_ms": threshold_ms,
        "pass": p95 <= threshold_ms,
    }


def main() -> int:
    args = parse_args()
    if args.requests < 1:
        raise SystemExit("--requests must be >= 1")
    if args.warmup < 0:
        raise SystemExit("--warmup must be >= 0")

    with httpx.Client(base_url=args.base_url.rstrip("/"), timeout=args.timeout) as client:
        token = login(client, args.username, args.password)
        latencies = measure_list_users(client, token, args.requests, args.warmup, args.limit)

    report = summarize(latencies, args.threshold_ms)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("[perf] /users benchmark")
        print(f"  requests: {report['count']} (warmup={args.warmup})")
        print(f"  mean: {report['mean_ms']}ms")
        print(f"  p50:  {report['p50_ms']}ms")
        print(f"  p90:  {report['p90_ms']}ms")
        print(f"  p95:  {report['p95_ms']}ms")
        print(f"  p99:  {report['p99_ms']}ms")
        print(f"  max:  {report['max_ms']}ms")
        print(f"  threshold: {report['threshold_ms']}ms")
        print(f"  result: {'PASS' if report['pass'] else 'FAIL'}")

    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
