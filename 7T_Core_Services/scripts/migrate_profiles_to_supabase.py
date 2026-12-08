"""Export (and optionally push) Spot/DEX profile data into Supabase user_metadata.

Source of truth for basic profile is Supabase `user_metadata` (see design).
This script:
  1. Reads legacy Spot user_profiles + user_preferences.
  2. Builds the approved metadata shape per Supabase user UUID.
  3. With SUPABASE_SERVICE_ROLE_KEY present, merges (not overwrites) into each
     user's existing metadata via the Supabase Admin API.
  4. Without the service role key, writes an export JSON + instructions only.

Legacy tables are never modified or deleted. Re-running is safe because metadata
is merged.

Env:
  SPOT_DATABASE_URL            required (Spot DB DSN)
  SUPABASE_URL                 required to push
  SUPABASE_SERVICE_ROLE_KEY    optional; if absent only export is written
  PROFILE_EXPORT_DIR           default ./backups/profile-metadata
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

import httpx
import psycopg
from psycopg.rows import dict_row

METADATA_FIELDS = ["full_name", "display_name", "avatar_url", "language", "timezone", "country", "region"]


def _dsn(url: str) -> str:
    return url.replace("postgresql+psycopg://", "postgresql://").replace("postgresql+asyncpg://", "postgresql://")


def build_records(conn: psycopg.Connection) -> list[dict]:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT * FROM user_profiles")
        profiles = {str(r["user_id"]): r for r in cur.fetchall()}
        cur.execute("SELECT * FROM user_preferences")
        prefs = {str(r["user_id"]): r for r in cur.fetchall()}

    records = []
    for user_id in sorted(set(profiles) | set(prefs)):
        profile = profiles.get(user_id, {})
        pref = prefs.get(user_id, {})
        full_name = profile.get("full_name") or ""
        metadata = {
            "full_name": full_name,
            "display_name": full_name,
            "avatar_url": profile.get("profile_picture") or None,
            "language": (pref.get("language") or "en"),
            "timezone": (pref.get("timezone") or "UTC"),
            "country": None,
            "region": None,
            "phone": profile.get("phone") or None,
            "legacy_profile_migrated": True,
        }
        records.append({"user_id": user_id, "metadata": metadata})
    return records


def push(records: list[dict], supabase_url: str, service_key: str, dry_run: bool) -> dict:
    base = supabase_url.rstrip("/")
    headers = {"apikey": service_key, "Authorization": f"Bearer {service_key}", "Content-Type": "application/json"}
    report = {"pushed": 0, "skipped": 0, "failed": []}
    with httpx.Client(timeout=20.0) as client:
        for rec in records:
            uid = rec["user_id"]
            try:
                current = client.get(f"{base}/auth/v1/admin/users/{uid}", headers=headers)
                if current.status_code != 200:
                    report["failed"].append({"user_id": uid, "status": current.status_code})
                    continue
                existing = (current.json() or {}).get("user_metadata") or {}
                merged = {**existing, **{k: v for k, v in rec["metadata"].items() if v not in (None, "")}}
                if dry_run:
                    report["skipped"] += 1
                    continue
                res = client.put(
                    f"{base}/auth/v1/admin/users/{uid}",
                    headers=headers,
                    json={"user_metadata": merged},
                )
                if res.status_code in (200, 201):
                    report["pushed"] += 1
                else:
                    report["failed"].append({"user_id": uid, "status": res.status_code})
            except Exception as exc:  # noqa: BLE001
                report["failed"].append({"user_id": uid, "error": type(exc).__name__})
    return report


def main() -> None:
    spot_url = os.getenv("SPOT_DATABASE_URL")
    if not spot_url:
        raise SystemExit("SPOT_DATABASE_URL is required.")
    supabase_url = os.getenv("SUPABASE_URL", "")
    service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    export_dir = Path(os.getenv("PROFILE_EXPORT_DIR", "./backups/profile-metadata"))
    dry_run = os.getenv("PROFILE_DRY_RUN", "").lower() in ("1", "true", "yes")

    with psycopg.connect(_dsn(spot_url), row_factory=dict_row) as conn:
        records = build_records(conn)

    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    export_dir.mkdir(parents=True, exist_ok=True)
    export_path = export_dir / f"profiles-{stamp}.json"
    export_path.write_text(json.dumps(records, indent=2, default=str))
    print(f"Exported {len(records)} profile records to {export_path}")

    if not (supabase_url and service_key):
        print(
            "SUPABASE_SERVICE_ROLE_KEY (or SUPABASE_URL) not set: export only. "
            "Set both and re-run to merge metadata via the Supabase Admin API."
        )
        return

    report = push(records, supabase_url, service_key, dry_run)
    print("Push report:", json.dumps(report, indent=2))
    if report["failed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
