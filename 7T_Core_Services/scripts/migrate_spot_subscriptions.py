"""Migrate Spot Automation's 5 subscription tables into 7T Core's 3 tables.

Spot (legacy): subscription_plans, subscription_installments, user_subscriptions,
subscription_payments, subscription_invoices.
Core (new): product_catalog, subscription, payment.

Installments/invoices are preserved inside Core JSONB (plan_snapshot, metadata)
and via payment.kind = 'PAYMENT' | 'INVOICE'. No legacy rows are deleted.

Safe by default: always writes a backup snapshot first; a non dry-run requires
--confirm. Idempotent: re-running skips rows already migrated (tracked by legacy
ids in metadata). Exits non-zero when the parity check fails.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

SPOT_TABLES = [
    "subscription_plans",
    "subscription_installments",
    "user_subscriptions",
    "subscription_payments",
    "subscription_invoices",
]
CORE_TABLES = ["product_catalog", "subscription", "payment"]
PRODUCT_SLUG = "spot-automation"


def _dsn(url: str) -> str:
    return url.replace("postgresql+psycopg://", "postgresql://").replace("postgresql+asyncpg://", "postgresql://")


def _spot_url() -> str:
    url = os.getenv("SPOT_DATABASE_URL")
    if not url:
        raise SystemExit("SPOT_DATABASE_URL is required (Spot Automation database DSN).")
    return _dsn(url)


def _core_url() -> str:
    url = os.getenv("CORE_DATABASE_URL")
    if not url:
        raise SystemExit("CORE_DATABASE_URL is required (7T Core database DSN).")
    return _dsn(url)


def _dump(table: str, conn: psycopg.Connection, out_dir: Path) -> int:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"SELECT * FROM {table}")
        rows = cur.fetchall()
    (out_dir / f"{table}.json").write_text(json.dumps(rows, default=str, indent=2))
    return len(rows)


def backup(spot: psycopg.Connection, core: psycopg.Connection, root: Path) -> Path:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out_dir = root / stamp
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {"created_at": stamp, "spot": {}, "core": {}}
    for t in SPOT_TABLES:
        report["spot"][t] = _dump(t, spot, out_dir)
    for t in CORE_TABLES:
        try:
            report["core"][t] = _dump(t, core, out_dir)
        except psycopg.Error:
            spot.rollback()
            report["core"][t] = "missing"
    (out_dir / "manifest.json").write_text(json.dumps(report, indent=2))
    return out_dir


def audit(conn: psycopg.Connection, tables: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    with conn.cursor() as cur:
        for t in tables:
            try:
                cur.execute(f"SELECT count(*) AS n FROM {t}")
                counts[t] = next(iter(cur.fetchone().values()))
            except psycopg.Error:
                conn.rollback()
                counts[t] = -1
    return counts


def load_spot(spot: psycopg.Connection) -> dict[str, list[dict]]:
    data: dict[str, list[dict]] = {}
    with spot.cursor(row_factory=dict_row) as cur:
        for t in SPOT_TABLES:
            cur.execute(f"SELECT * FROM {t}")
            data[t] = cur.fetchall()
    return data


def ensure_product(core: psycopg.Connection, plans: list[dict]) -> str:
    with core.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT id, plans FROM product_catalog WHERE slug = %s", (PRODUCT_SLUG,))
        row = cur.fetchone()
        if row is None:
            raise SystemExit(f"Product '{PRODUCT_SLUG}' is missing from Core product_catalog.")
        product_id = row["id"]
        existing = row["plans"] or []
        if isinstance(existing, str):
            existing = json.loads(existing)
        known = {str(p.get("plan_id")) for p in existing}
        for plan in plans:
            pid = str(plan["id"])
            if pid in known:
                continue
            existing.append(
                {
                    "plan_id": pid,
                    "name": plan["name"],
                    "description": plan.get("description"),
                    "monthly_price": str(plan["monthly_price"]),
                    "currency": plan["currency"],
                    "duration_days": plan["duration_days"],
                    "network": plan.get("network", "BSC"),
                    "is_active": plan.get("is_active", True),
                    "installments": [],
                    "legacy_plan_id": pid,
                }
            )
        with core.cursor() as wcur:
            wcur.execute(
                "UPDATE product_catalog SET plans = %s::jsonb, updated_at = now() WHERE id = %s",
                (json.dumps(existing), product_id),
            )
    return product_id


def run(dry_run: bool) -> int:
    spot_conn = psycopg.connect(_spot_url(), row_factory=dict_row)
    core_conn = psycopg.connect(_core_url(), row_factory=dict_row)

    spot_counts = audit(spot_conn, SPOT_TABLES)
    core_before = audit(core_conn, CORE_TABLES)
    print("Spot legacy counts:", spot_counts)
    print("Core before counts:", core_before)

    backup_dir = backup(spot_conn, core_conn, Path(os.getenv("BACKUP_DIR", "./backups/spot-subscriptions")))
    print("Backup written to:", backup_dir)

    data = load_spot(spot_conn)

    installments_by_plan: dict[str, list[dict]] = {}
    for inst in data["subscription_installments"]:
        installments_by_plan.setdefault(str(inst["plan_id"]), []).append(
            {
                "installment_number": inst["installment_number"],
                "amount": str(inst["amount"]),
                "duration_days": inst["duration_days"],
            }
        )
    plans = []
    for plan in data["subscription_plans"]:
        plan = dict(plan)
        plan["installments"] = sorted(
            installments_by_plan.get(str(plan["id"]), []), key=lambda i: i["installment_number"]
        )
        plans.append(plan)

    if dry_run:
        print(f"[dry-run] would migrate {len(data['user_subscriptions'])} subscriptions, "
              f"{len(data['subscription_payments'])} payments, {len(data['subscription_invoices'])} invoices, "
              f"{len(plans)} plans.")
        return 0

    product_id = ensure_product(core_conn, plans)

    sub_map: dict[str, str] = {}
    migrated = {"subscription": 0, "payment": 0, "invoice": 0}
    plan_by_id = {str(p["id"]): p for p in plans}

    with core_conn.cursor(row_factory=dict_row) as cur:
        for legacy in data["user_subscriptions"]:
            legacy_id = str(legacy["id"])
            cur.execute(
                "SELECT id FROM subscription WHERE metadata->>'legacy_subscription_id' = %s",
                (legacy_id,),
            )
            existing = cur.fetchone()
            plan = plan_by_id.get(str(legacy["plan_id"]), {})
            snapshot = {
                "plan_id": str(legacy["plan_id"]),
                "name": plan.get("name"),
                "monthly_price": str(plan.get("monthly_price", "0")),
                "currency": plan.get("currency", "USDT"),
                "duration_days": plan.get("duration_days", 30),
                "installments": plan.get("installments", []),
            }
            if existing:
                sub_map[legacy_id] = existing["id"]
                continue
            core_id = str(uuid.uuid4())
            cur.execute(
                """
                INSERT INTO subscription
                  (id, user_id, product_id, plan_id, plan_snapshot, status,
                   current_installment, installments_paid, start_date, end_date,
                   cancelled_at, metadata, created_at, updated_at)
                VALUES (%s,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s)
                """,
                (
                    core_id,
                    legacy["user_id"],
                    product_id,
                    str(legacy["plan_id"]),
                    json.dumps(snapshot),
                    legacy["subscription_status"],
                    legacy.get("current_installment", 1),
                    legacy.get("installments_paid", 0),
                    legacy.get("start_date"),
                    legacy.get("end_date"),
                    None,
                    json.dumps(
                        {
                            "legacy_subscription_id": legacy_id,
                            "legacy_plan_id": str(legacy["plan_id"]),
                            "source": "spot-migration",
                            "installments": plan.get("installments", []),
                        }
                    ),
                    legacy.get("created_at"),
                    legacy.get("updated_at"),
                ),
            )
            sub_map[legacy_id] = core_id
            migrated["subscription"] += 1

        paid_installments = {}
        for p in data["subscription_payments"]:
            paid_installments[str(p["installment_id"])] = p

        inst_lookup = {str(i["id"]): i for i in data["subscription_installments"]}
        for legacy in data["subscription_payments"]:
            legacy_id = str(legacy["id"])
            cur.execute(
                "SELECT id FROM payment WHERE metadata->>'legacy_payment_id' = %s",
                (legacy_id,),
            )
            if cur.fetchone():
                continue
            inst = inst_lookup.get(str(legacy["installment_id"]), {})
            core_sub_id = sub_map.get(str(legacy["subscription_id"]))
            cur.execute(
                """
                INSERT INTO payment
                  (id, user_id, product_id, subscription_id, provider, provider_ref,
                   idempotency_key, webhook_event_id, amount, currency, status, kind,
                   installment_number, verification, confirmed_at, metadata, created_at, updated_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s::jsonb,%s,%s)
                """,
                (
                    str(uuid.uuid4()),
                    legacy["user_id"],
                    product_id,
                    core_sub_id,
                    "BSC_USDT",
                    legacy.get("transaction_hash"),
                    None,
                    None,
                    legacy["amount"],
                    legacy["currency"],
                    legacy["payment_status"],
                    "PAYMENT",
                    inst.get("installment_number"),
                    json.dumps(
                        {
                            "network": legacy.get("network"),
                            "token_contract": legacy.get("token_contract"),
                            "to_address": legacy.get("receiving_address"),
                            "block_number": legacy.get("block_number"),
                        }
                    ),
                    legacy.get("confirmed_at"),
                    json.dumps(
                        {
                            "legacy_payment_id": legacy_id,
                            "legacy_subscription_id": str(legacy["subscription_id"]),
                            "source": "spot-migration",
                        }
                    ),
                    legacy.get("created_at"),
                    legacy.get("created_at"),
                ),
            )
            migrated["payment"] += 1

        for legacy in data["subscription_invoices"]:
            legacy_id = str(legacy["id"])
            cur.execute(
                "SELECT id FROM payment WHERE metadata->>'legacy_invoice_id' = %s",
                (legacy_id,),
            )
            if cur.fetchone():
                continue
            core_sub_id = sub_map.get(str(legacy["subscription_id"]))
            status = "CONFIRMED" if legacy["invoice_status"] in ("PAID", "CONFIRMED") else "PENDING"
            cur.execute(
                """
                INSERT INTO payment
                  (id, user_id, product_id, subscription_id, provider, provider_ref,
                   idempotency_key, webhook_event_id, amount, currency, status, kind,
                   installment_number, verification, confirmed_at, metadata, created_at, updated_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s::jsonb,%s,%s)
                """,
                (
                    str(uuid.uuid4()),
                    legacy["user_id"],
                    product_id,
                    core_sub_id,
                    "BSC_USDT",
                    None,
                    None,
                    None,
                    legacy["amount"],
                    legacy["currency"],
                    status,
                    "INVOICE",
                    legacy.get("installment_number"),
                    json.dumps({"invoice_status": legacy["invoice_status"]}),
                    legacy.get("paid_at"),
                    json.dumps(
                        {
                            "legacy_invoice_id": legacy_id,
                            "legacy_subscription_id": str(legacy["subscription_id"]),
                            "due_date": str(legacy.get("due_date")) if legacy.get("due_date") else None,
                            "paid_at": str(legacy.get("paid_at")) if legacy.get("paid_at") else None,
                            "source": "spot-migration",
                        }
                    ),
                    legacy.get("created_at"),
                    legacy.get("created_at"),
                ),
            )
            migrated["invoice"] += 1

    core_conn.commit()

    # Parity checks
    ok = True
    with core_conn.cursor(row_factory=dict_row) as cur:
        checks = [
            ("subscription", "metadata->>'legacy_subscription_id'", len(data["user_subscriptions"])),
            ("payment", "metadata->>'legacy_payment_id'", len(data["subscription_payments"])),
            ("payment", "metadata->>'legacy_invoice_id'", len(data["subscription_invoices"])),
        ]
        parity = {}
        for table, key, expected in checks:
            cur.execute(f"SELECT count(*) AS n FROM {table} WHERE {key} IS NOT NULL")
            got = cur.fetchone()["n"]
            parity[f"{table}:{key}"] = {"expected": expected, "found": got, "ok": got == expected}
            ok = ok and got == expected

    print("Migrated this run:", migrated)
    print("Parity:", json.dumps(parity, indent=2))
    if ok:
        print("PARITY OK")
        return 0
    print("PARITY FAILED")
    return 2


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Only audit + back up, change nothing.")
    parser.add_argument("--confirm", action="store_true", help="Required to write to the Core database.")
    args = parser.parse_args()
    if not args.dry_run and not args.confirm:
        raise SystemExit("Refusing to write without --confirm (use --dry-run to preview).")
    sys.exit(run(args.dry_run))


if __name__ == "__main__":
    main()
