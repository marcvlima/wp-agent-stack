#!/usr/bin/env python3
"""Check the committed skills against apm.lock.yaml through `apm audit`."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

DEFAULT_APM = ["uvx", "--from", "apm-cli==1.0.2", "apm"]
AUDIT_ARGS = ["audit", "--ci", "--no-drift", "--no-fail-fast", "-f", "json"]
REPO_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_CHECKS = (
    "lockfile-exists",
    "ref-consistency",
    "deployed-files-present",
    "content-integrity",
)

# Only these two checks may be excused, only without read access to the
# canonical repository, and only on exactly these messages.
ACCESS_SKIPS = {
    "skill-subset-consistency": "replay failed",
    "config-consistency": "not verified",
}
SKIP_LINE = "SKIPPED {name}: needs read access to the canonical repository"


def apm_command() -> list[str]:
    configured = os.environ.get("APM_BIN", "").strip()
    return configured.split() if configured else list(DEFAULT_APM)


def has_canonical_access(with_access_flag: bool = False) -> bool:
    return bool(with_access_flag) or bool(os.environ.get("GITHUB_APM_PAT", "").strip())


def verdict(checks, have_access):
    """Turn an audit `checks` list into (exit_code, lines)."""
    if not checks:
        return 1, ["FAIL audit returned no checks"]

    lines = []
    failed = {}
    for check in checks:
        name = check.get("name", "")
        if check.get("passed"):
            continue
        message = str(check.get("message") or "")
        failed[name] = message
        expected = ACCESS_SKIPS.get(name)
        if not have_access and expected is not None and expected in message:
            lines.append(SKIP_LINE.format(name=name))
        else:
            lines.append(f"FAIL {name}: {message}")

    if "lockfile-exists" in failed:
        return 1, [f"FAIL lockfile-exists: {failed['lockfile-exists']}"]

    present = {check.get("name") for check in checks}
    for name in REQUIRED_CHECKS:
        if name not in present:
            lines.append(f"FAIL missing check {name}")

    if any(line.startswith("FAIL ") for line in lines):
        return 1, lines

    lines.append("skills match apm.lock.yaml")
    return 0, lines


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else list(argv)
    root = REPO_ROOT
    for index, arg in enumerate(args):
        if arg == "--root" and index + 1 < len(args):
            root = Path(args[index + 1])

    command = apm_command() + AUDIT_ARGS
    try:
        proc = subprocess.run(command, cwd=str(root), capture_output=True, text=True)
    except OSError as exc:
        print(f"FAIL cannot run {' '.join(command)}: {exc}")
        return 2

    try:
        payload = json.loads(proc.stdout)
    except ValueError:
        for line in (proc.stderr or "").strip().splitlines()[-20:]:
            print(line)
        return 2

    checks = payload.get("checks") if isinstance(payload, dict) else None
    if not isinstance(checks, list):
        checks = []

    exit_code, lines = verdict(checks, has_canonical_access("--with-access" in args))
    for line in lines:
        print(line)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
