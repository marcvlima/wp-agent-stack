"""Tests for scripts/skills_lock_check.py."""

from __future__ import annotations

import importlib.util
import json
import stat
import sys
from pathlib import Path

import pytest

MODULE_PATH = Path(__file__).resolve().parents[1] / "skills_lock_check.py"
_spec = importlib.util.spec_from_file_location("skills_lock_check", MODULE_PATH)
slc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(slc)

REQUIRED_PASSING = [
    {"name": "lockfile-exists", "passed": True, "message": "apm.lock.yaml present"},
    {"name": "ref-consistency", "passed": True, "message": "refs match"},
    {"name": "deployed-files-present", "passed": True, "message": "files present"},
    {"name": "content-integrity", "passed": True, "message": "hashes match"},
]


def check(name, passed=True, message=""):
    return {"name": name, "passed": passed, "message": message}


def test_all_checks_pass_reports_success():
    exit_code, lines = slc.verdict(list(REQUIRED_PASSING), have_access=False)
    assert exit_code == 0
    assert lines[-1] == "skills match apm.lock.yaml"
    assert not [line for line in lines if line.startswith("FAIL ")]


def test_empty_checks_list_is_a_failure():
    exit_code, lines = slc.verdict([], have_access=False)
    assert exit_code == 1
    assert lines == ["FAIL audit returned no checks"]


def test_failed_check_fails_with_name_and_message():
    checks = [dict(c) for c in REQUIRED_PASSING]
    checks[3] = check("content-integrity", passed=False, message="3 files differ")
    exit_code, lines = slc.verdict(checks, have_access=True)
    assert exit_code == 1
    assert "FAIL content-integrity: 3 files differ" in lines


def test_every_failed_check_gets_one_line():
    checks = [
        check("lockfile-exists", True, "ok"),
        check("ref-consistency", False, "ref moved"),
        check("deployed-files-present", False, "2 missing"),
        check("content-integrity", False, "hash mismatch"),
    ]
    exit_code, lines = slc.verdict(checks, have_access=True)
    assert exit_code == 1
    assert lines == [
        "FAIL ref-consistency: ref moved",
        "FAIL deployed-files-present: 2 missing",
        "FAIL content-integrity: hash mismatch",
    ]


def test_access_only_failures_are_skipped_without_access():
    checks = list(REQUIRED_PASSING) + [
        check("skill-subset-consistency", False, "replay failed: 403 on canonical repo"),
        check("config-consistency", False, "subset not verified"),
    ]
    exit_code, lines = slc.verdict(checks, have_access=False)
    assert exit_code == 0
    skipped = "SKIPPED {}: needs read access to the canonical repository"
    assert skipped.format("skill-subset-consistency") in lines
    assert skipped.format("config-consistency") in lines
    assert lines[-1] == "skills match apm.lock.yaml"


def test_access_only_failures_are_not_skipped_with_access():
    checks = list(REQUIRED_PASSING) + [
        check("skill-subset-consistency", False, "replay failed: 403 on canonical repo"),
        check("config-consistency", False, "subset not verified"),
    ]
    exit_code, lines = slc.verdict(checks, have_access=True)
    assert exit_code == 1
    assert "FAIL skill-subset-consistency: replay failed: 403 on canonical repo" in lines
    assert "FAIL config-consistency: subset not verified" in lines


@pytest.mark.parametrize(
    "name,message",
    [
        ("skill-subset-consistency", "3 extra skills deployed"),
        ("skill-subset-consistency", "replay skipped"),
        ("config-consistency", "apm.yml differs from lock"),
        ("config-consistency", "verified as stale"),
    ],
)
def test_other_messages_are_never_skipped(name, message):
    checks = list(REQUIRED_PASSING) + [check(name, False, message)]
    exit_code, lines = slc.verdict(checks, have_access=False)
    assert exit_code == 1
    assert f"FAIL {name}: {message}" in lines


def test_a_different_failing_check_is_never_skipped():
    checks = list(REQUIRED_PASSING) + [
        check("content-integrity", False, "replay failed and not verified")
    ]
    exit_code, lines = slc.verdict(checks, have_access=False)
    assert exit_code == 1
    assert "FAIL content-integrity: replay failed and not verified" in lines


@pytest.mark.parametrize("missing", slc.REQUIRED_CHECKS)
def test_missing_required_check_is_reported(missing):
    checks = [c for c in REQUIRED_PASSING if c["name"] != missing]
    exit_code, lines = slc.verdict(checks, have_access=True)
    assert exit_code == 1
    assert f"FAIL missing check {missing}" in lines


def test_failed_lockfile_exists_reports_only_itself():
    checks = [check("lockfile-exists", False, "apm.lock.yaml not found")]
    exit_code, lines = slc.verdict(checks, have_access=True)
    assert exit_code == 1
    assert lines == ["FAIL lockfile-exists: apm.lock.yaml not found"]


def test_repo_root_is_the_repository_that_carries_the_manifest():
    root = slc.REPO_ROOT
    while not (root / "apm.yml").is_file() and root != root.parent:
        root = root.parent
    manifest = root / "apm.yml"
    assert manifest.is_file()
    assert "marcvlima/holding-central-ai-assets" in manifest.read_text(encoding="utf-8")


def test_apm_bin_overrides_the_default_command(monkeypatch):
    monkeypatch.setenv("APM_BIN", "uvx --from apm-cli==1.0.2 apm")
    assert slc.apm_command() == ["uvx", "--from", "apm-cli==1.0.2", "apm"]
    monkeypatch.delenv("APM_BIN")
    assert slc.apm_command() == slc.DEFAULT_APM


def test_access_comes_from_the_pat_or_the_flag(monkeypatch):
    monkeypatch.delenv("GITHUB_APM_PAT", raising=False)
    assert slc.has_canonical_access(False) is False
    assert slc.has_canonical_access(True) is True
    monkeypatch.setenv("GITHUB_APM_PAT", "")
    assert slc.has_canonical_access(False) is False
    monkeypatch.setenv("GITHUB_APM_PAT", "ghp_token")
    assert slc.has_canonical_access(False) is True


def write_fake_apm(tmp_path: Path, body: str) -> Path:
    fake = tmp_path / "fake-apm"
    fake.write_text("#!/bin/sh\n" + body)
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return fake


def test_main_reads_the_audit_json_from_a_fake_apm(tmp_path, monkeypatch, capsys):
    payload = json.dumps({"checks": REQUIRED_PASSING})
    fake = write_fake_apm(tmp_path, f"cat <<'JSON'\n{payload}\nJSON\n")
    monkeypatch.setenv("APM_BIN", str(fake))
    monkeypatch.delenv("GITHUB_APM_PAT", raising=False)
    assert slc.main(["--with-access", "--root", str(tmp_path)]) == 0
    out = capsys.readouterr().out.strip().splitlines()
    assert out[-1] == "skills match apm.lock.yaml"


def test_main_fails_from_a_fake_apm_reporting_a_bad_hash(tmp_path, monkeypatch, capsys):
    checks = [dict(c) for c in REQUIRED_PASSING]
    checks[3] = check("content-integrity", False, "SKILL.md differs")
    payload = json.dumps({"checks": checks})
    fake = write_fake_apm(tmp_path, f"cat <<'JSON'\n{payload}\nJSON\n")
    monkeypatch.setenv("APM_BIN", str(fake))
    monkeypatch.delenv("GITHUB_APM_PAT", raising=False)
    assert slc.main(["--root", str(tmp_path)]) == 1
    assert "FAIL content-integrity: SKILL.md differs" in capsys.readouterr().out


def test_main_prints_the_last_twenty_stderr_lines_on_non_json(
    tmp_path, monkeypatch, capsys
):
    fake = write_fake_apm(
        tmp_path,
        "echo 'not json at all'\nfor i in $(seq 1 25); do echo \"stderr-$i\" >&2; done\n",
    )
    monkeypatch.setenv("APM_BIN", str(fake))
    monkeypatch.delenv("GITHUB_APM_PAT", raising=False)
    assert slc.main(["--root", str(tmp_path)]) == 2
    out = capsys.readouterr().out.strip().splitlines()
    assert out[0] == "stderr-6"
    assert out[-1] == "stderr-25"
    assert len(out) == 20


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
