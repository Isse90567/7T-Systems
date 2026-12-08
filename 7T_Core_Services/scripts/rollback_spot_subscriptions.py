"""Rollback the Spot -> 7T Core subscription migration.

Only removes Core rows created by migrate_spot_subscriptions.py (tracked by
metadata.source = 'spot-migration'), and restores product_catalog.plans from a
backup snapshot. Legacy Spot data is never touched.

Usage:
  SPOT_DATABASE_URL=... CORE_DATABASE_URL=... python rollback_spot_subscriptions.py \
    --backup-dir /backups/<stamp> --confirm
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import psycopg


def _dsn(url: str) -> str:
    return url.replace("postgresql+psycopg://", "postgresql://").replace("postgresql+asyncpg://", "postgresql://")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backup-dir", required=True, help="A migration backup directory containing manifest.json.")
    parser.add_argument("--confirm", action="store_true", help="Required to actually delete/restore.")
    args = parser.parse_args()

    backup = Path(args.backup_dir)
    if not (backup / "manifest.json").exists():
        raise SystemExit(f"No manifest.json in {backup}")

    if not args.confirm:
        raise SystemExit("Refusing to rollback without --confirm.")

    core_url = os.getenv("CORE_DATABASE_URL")
    if not core_url:
        raise SystemExit("CORE_DATABASE_URL is required.")

    with psycopg.connect(_dsn(core_url)) as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM payment WHERE metadata->>'source' = 'spot-migration'")
            payments = cur.rowcount
            cur.execute("DELETE FROM subscription WHERE metadata->>'source' = 'spot-migration'")
            subs = cur.rowcount

            plan_backup = backup / "product_catalog.json"
            if plan_backup.exists():
                rows = json.loads(plan_backup.read_text())
                for row in rows:
                    cur.execute(
                        "UPDATE product_catalog SET plans = %s::jsonb, updated_at = now() WHERE id = %s",
                        (json.dumps(row.get("plans") or []), row["id"]),
                    )
        conn.commit()

    print(f"Rollback done. Removed payments={payments}, subscriptions={subs}. Product plans restored where backed up.")


if __name__ == "__main__":
    sys.exit(main())
