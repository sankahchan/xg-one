#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select

from app.db.init_db import init_db
from app.db.session import SessionLocal, engine
from app.models.entities import User


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Seed users for local performance testing.")
    parser.add_argument("--count", type=int, default=10_000, help="Number of users to add.")
    parser.add_argument("--batch-size", type=int, default=1_000, help="Insert batch size.")
    parser.add_argument("--prefix", type=str, default="load-user", help="Username prefix.")
    parser.add_argument(
        "--reset-prefix",
        action="store_true",
        help="Delete existing users with the same prefix before inserting.",
    )
    return parser.parse_args()


def build_row(prefix: str, index: int) -> dict:
    quota_gb = 10 + (index % 90)
    quota_bytes = quota_gb * 1_000_000_000
    used_ratio = ((index % 70) + 10) / 100
    used_bytes = int(quota_bytes * used_ratio)
    expiry = datetime.now(UTC) + timedelta(days=(index % 365))
    return {
        "username": f"{prefix}-{index:06d}",
        "email": f"{prefix}-{index:06d}@example.com",
        "status": "active" if index % 13 else "suspended",
        "quota_bytes": quota_bytes,
        "used_bytes": used_bytes,
        "expires_at": expiry,
        "tags": ["seeded", "perf", f"segment-{index % 5}", secrets.token_hex(2)],
    }


def next_index(prefix: str, usernames: list[str]) -> int:
    pattern = re.compile(rf"^{re.escape(prefix)}-(\d+)$")
    max_seen = 0
    for username in usernames:
        match = pattern.match(username)
        if not match:
            continue
        max_seen = max(max_seen, int(match.group(1)))
    return max_seen + 1


def main() -> int:
    args = parse_args()
    if args.count < 1:
        raise SystemExit("--count must be >= 1")
    if args.batch_size < 1:
        raise SystemExit("--batch-size must be >= 1")

    init_db(engine)

    with SessionLocal() as db:
        if args.reset_prefix:
            deleted = db.execute(
                delete(User).where(User.username.like(f"{args.prefix}-%"))
            ).rowcount or 0
            db.commit()
            print(f"[seed-users] deleted {deleted} existing users with prefix '{args.prefix}-*'")

        existing = db.scalars(
            select(User.username).where(User.username.like(f"{args.prefix}-%"))
        ).all()
        start = next_index(args.prefix, existing)
        end = start + args.count
        created = 0

        for offset in range(start, end, args.batch_size):
            upper = min(offset + args.batch_size, end)
            rows = [build_row(args.prefix, i) for i in range(offset, upper)]
            db.execute(User.__table__.insert(), rows)
            db.commit()
            created += len(rows)
            print(f"[seed-users] inserted {created}/{args.count}")

    print(f"[seed-users] done: added {args.count} users ({args.prefix}-{start:06d} .. {args.prefix}-{end - 1:06d})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
