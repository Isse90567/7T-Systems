#!/usr/bin/env python3
"""Inventory exposed/weak secrets WITHOUT printing their values.

Scans env files for secret-looking keys, reports where they are defined, whether
the value is empty/weak/placeholder, and which keys share the same value across
files (by hash only). Use `--check` as a CI/pre-deploy guard.

    python3 secret-rotation-inventory.py            # report
    python3 secret-rotation-inventory.py --check    # exit 1 if live secrets are weak/empty

Values are never printed.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SECRET_KEY = re.compile(
    r"(SECRET|PASSWORD|TOKEN|API_KEY|APIKEY|PRIVATE|CREDENTIAL|JWT|ENCRYPTION|"
    r"DATABASE_URL|_DSN$|REDIS_URL|WEBHOOK|SERVICE_ROLE|ADMIN)",
    re.IGNORECASE,
)
IGNORE_KEY = re.compile(r"(ALGORITHM$|MAX_NEW_TOKENS_PER_CYCLE$|_TOKENS_PER_)")
SKIP_DIRS = {"node_modules", ".next", ".git", "backups", "dist", "build", ".venv", "__pycache__"}
EXAMPLE_SUFFIXES = {".example", ".sample", ".template"}
WEAK_MARKERS = (
    "change-me",
    "changeme",
    "change_me",
    "password",
    "placeholder",
    "your_",
    "your-",
    "<",
    "example",
    "test",
    "dummy",
    "dev-",
    "secret",
)


def env_files() -> list[Path]:
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(ROOT, topdown=True):
        dirnames[:] = [name for name in dirnames if name not in SKIP_DIRS]
        for name in filenames:
            if name.startswith(".env"):
                files.append(Path(dirpath) / name)
    return sorted(files)


def parse(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in path.read_text(errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] in "\"'" and value[-1] == value[0]:
            value = value[1:-1]
        values[key] = value
    return values


def is_example(path: Path) -> bool:
    return any(path.name.endswith(suffix) for suffix in EXAMPLE_SUFFIXES)


def classification(value: str) -> str:
    if not value:
        return "empty"
    lowered = value.lower()
    if any(marker in lowered for marker in WEAK_MARKERS):
        return "weak/placeholder"
    return "set"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="exit non-zero if live secrets are weak or empty")
    args = parser.parse_args()

    occurrences: dict[str, list[tuple[Path, str]]] = defaultdict(list)
    value_hashes: dict[str, list[tuple[str, str]]] = defaultdict(list)

    for path in env_files():
        for key, value in parse(path).items():
            if not SECRET_KEY.search(key) or IGNORE_KEY.search(key):
                continue
            rel = path.relative_to(ROOT)
            state = classification(value)
            occurrences[key].append((rel, state))
            if value:
                digest = hashlib.sha256(value.encode()).hexdigest()[:12]
                value_hashes[digest].append((str(rel), key))

    print(f"Secret inventory across {ROOT.name} (values never printed)\n")
    shared: dict[str, tuple[set[str], set[str]]] = {}
    for digest, entries in value_hashes.items():
        if len({item[0] for item in entries}) > 1:
            shared[digest] = ({item[0] for item in entries}, {item[1] for item in entries})

    failures: list[str] = []
    for key in sorted(occurrences):
        print(f"- {key}")
        for rel, state in occurrences[key]:
            flag = "" if is_example(rel) else f"  [{state}]"
            print(f"    {rel}{flag}")
            if not is_example(rel) and state == "weak/placeholder":
                failures.append(f"{rel}: {key} is {state}")

    if shared:
        print("\nSame value reused across files (rotate together):")
        for files, keys in shared.values():
            print(f"  - keys: {', '.join(sorted(keys))}")
            print(f"    files: {', '.join(sorted(files))}")

    print("\nRotation checklist:")
    print("  [ ] Rotate every key above in its upstream provider (Supabase, Neon, Upstash, BSC RPC, exchange, Temporal).")
    print("  [ ] Update local .env files; never commit real values (only .env.example).")
    print("  [ ] Restart affected services and re-run health checks.")
    print("  [ ] Invalidate old credentials after all services are healthy.")

    if failures:
        print("\nLive secrets with weak/placeholder values:")
        for item in failures:
            print(f"  - {item}")
        if args.check:
            return 1
    else:
        print("\nNo empty/weak live secrets detected.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
