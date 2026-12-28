import importlib.util
import json
import os
import shlex
import stat
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "session-handoff/scripts/open_tab.py"
SKILL_MD = REPO_ROOT / "session-handoff/SKILL.md"
SKILL_JSON = REPO_ROOT / "session-handoff/skill.json"
RECOVERY_MD = REPO_ROOT / "gen-session-recovery/SKILL.md"
RECOVERY_JSON = REPO_ROOT / "gen-session-recovery/skill.json"

_spec = importlib.util.spec_from_file_location("open_tab", SCRIPT)
open_tab = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(open_tab)

OpenTabError = open_tab.OpenTabError


def which(name):
    return "/usr/bin/" + name


class FakeProc:
    def __init__(self):
        self.processes = {}
        self.vanished = set()

    def add(self, pid, argv, ppid=1, environ=b""):
        self.processes[pid] = {"argv": list(argv), "ppid": ppid, "environ": environ}
        return pid

    def _need(self, pid):
        if pid in self.vanished or pid not in self.processes:
            raise OSError(3, "No such process", str(pid))
        return self.processes[pid]

    def ppid(self, pid):
        return self._need(pid)["ppid"]

    def argv(self, pid):
        return list(self._need(pid)["argv"])

    def pids(self):
        return list(self.processes)

    def environ(self, pid):
        return self._need(pid)["environ"]


# --- assistant_argv -------------------------------------------------------


@pytest.mark.parametrize(
    "assistant,expected_tail",
    [
        ("devin", ["--", "do the work"]),
        ("claude", ["do the work"]),
        ("gen", ["-i", "do the work"]),
        ("grok", ["do the work"]),
        ("agy", ["--prompt-interactive", "do the work"]),
        ("opencode", ["--prompt", "do the work"]),
    ],
)
def test_assistant_argv_per_assistant(assistant, expected_tail):
    assert open_tab.assistant_argv(assistant, "do the work", which=which) == [
        "/usr/bin/" + assistant
    ] + expected_tail


def test_devin_argv_never_contains_the_cwd(tmp_path):
    argv = open_tab.assistant_argv("devin", "resume here", which=which)
    assert str(tmp_path) not in argv
    assert argv[1:] == ["--", "resume here"]


def test_missing_binary_raises():
    with pytest.raises(OpenTabError):
        open_tab.assistant_argv("devin", "x", which=lambda name: None)


def test_unknown_assistant_raises():
    with pytest.raises(OpenTabError):
        open_tab.assistant_argv("cursor", "x", which=which)


@pytest.mark.parametrize("prompt", ["", "   ", "\n\t ", None])
def test_blank_prompt_raises(prompt):
    with pytest.raises(OpenTabError):
        open_tab.assistant_argv("gen", prompt, which=which)


# --- gen_resume_argv ------------------------------------------------------


def test_gen_resume_argv_without_prompt():
    assert open_tab.gen_resume_argv("sess-1", "muse 30b", which=which) == [
        "/usr/bin/gen",
        "-m",
        "muse 30b",
        "-r",
        "sess-1",
    ]


def test_gen_resume_argv_with_prompt():
    assert open_tab.gen_resume_argv("sess-1", "muse 30b", "keep going", which=which) == [
        "/usr/bin/gen",
        "-m",
        "muse 30b",
        "-r",
        "sess-1",
        "-i",
        "keep going",
    ]


def test_gen_resume_argv_missing_binary_raises():
    with pytest.raises(OpenTabError):
        open_tab.gen_resume_argv("sess-1", "m", which=lambda name: None)


# --- build_execute --------------------------------------------------------


def test_build_execute_round_trips_a_hostile_prompt():
    prompt = "say 'hi' \"there\" $HOME `id`\nsecond line"
    argv = open_tab.assistant_argv("claude", prompt, which=which)
    execute = open_tab.build_execute(argv, "abc123")

    outer = shlex.split(execute)
    assert outer[0] == "bash" and outer[1] == "-lc"
    inner = outer[2]
    assert inner.startswith("export RISEGEN_TAB_NONCE=abc123; ")
    assert inner.endswith('; exec "${SHELL:-bash}"')
    assert shlex.split(inner[len("export RISEGEN_TAB_NONCE=abc123; ") : -len('; exec "${SHELL:-bash}"')]) == argv
    assert argv[-1] == prompt


# --- find_window ----------------------------------------------------------


def test_find_window_walks_the_parents():
    proc = FakeProc()
    proc.add(1, ["/sbin/init"])
    window = proc.add(4000, ["/usr/bin/ptyxis"])
    shell = proc.add(4100, ["/bin/bash"], ppid=window)
    assistant = proc.add(4200, ["/usr/bin/claude"], ppid=shell)
    caller = proc.add(4300, ["/usr/bin/python3"], ppid=assistant)

    assert open_tab.find_window(caller, proc) == window


def test_find_window_from_a_daemon_accepts_the_only_ptyxis():
    proc = FakeProc()
    proc.add(1, ["/sbin/init"])
    proc.add(500, ["/lib/systemd/systemd", "--user"], ppid=1)
    daemon = proc.add(900, ["/usr/bin/devin-daemon"], ppid=500)
    caller = proc.add(901, ["/bin/bash"], ppid=daemon)
    proc.add(4000, ["/usr/bin/ptyxis"], ppid=1)

    assert open_tab.find_window(caller, proc) == 4000


def test_find_window_no_ptyxis_anywhere_raises():
    proc = FakeProc()
    proc.add(1, ["/sbin/init"])
    caller = proc.add(900, ["/bin/bash"], ppid=1)

    with pytest.raises(OpenTabError):
        open_tab.find_window(caller, proc)


def test_find_window_two_ptyxis_raises_and_names_them():
    proc = FakeProc()
    proc.add(1, ["/sbin/init"])
    proc.add(4000, ["/usr/bin/ptyxis"], ppid=1)
    proc.add(4001, ["/usr/bin/ptyxis"], ppid=1)
    caller = proc.add(900, ["/bin/bash"], ppid=1)

    with pytest.raises(OpenTabError) as excinfo:
        open_tab.find_window(caller, proc)
    message = str(excinfo.value)
    assert "4000" in message and "4001" in message and "--ptyxis-pid" in message


def test_find_window_ignores_ptyxis_agent():
    proc = FakeProc()
    proc.add(1, ["/sbin/init"])
    proc.add(3000, ["/usr/bin/ptyxis-agent"], ppid=1)
    caller = proc.add(900, ["/bin/bash"], ppid=1)

    with pytest.raises(OpenTabError):
        open_tab.find_window(caller, proc)


def test_find_window_override_is_used_when_it_is_ptyxis():
    proc = FakeProc()
    proc.add(1, ["/sbin/init"])
    proc.add(4000, ["/usr/bin/ptyxis"], ppid=1)
    caller = proc.add(900, ["/bin/bash"], ppid=1)

    assert open_tab.find_window(caller, proc, override=4000) == 4000


def test_find_window_override_that_is_not_ptyxis_raises():
    proc = FakeProc()
    proc.add(3000, ["/usr/bin/ptyxis-agent"], ppid=1)
    proc.add(900, ["/bin/bash"], ppid=1)

    with pytest.raises(OpenTabError):
        open_tab.find_window(900, proc, override=3000)


# --- find_new_session -----------------------------------------------------


def make_world(nonce="deadbeef", binary="/usr/bin/gen", window=4000):
    proc = FakeProc()
    proc.add(1, ["/sbin/init"])
    proc.add(window, ["/usr/bin/ptyxis"], ppid=1)
    proc.add(2000, ["/usr/bin/ptyxis-agent"], ppid=window)
    return proc


def env(nonce):
    return b"PATH=/usr/bin\0RISEGEN_TAB_NONCE=" + nonce.encode() + b"\0"


def test_find_new_session_accepts_the_right_process():
    proc = make_world()
    proc.add(5000, ["/usr/bin/gen", "-i", "go"], ppid=4000, environ=env("deadbeef"))

    assert open_tab.find_new_session({1, 4000, 5000 - 1}, 4000, "deadbeef", "/usr/bin/gen", proc) == 5000


def test_find_new_session_rejects_a_pid_that_existed_before():
    proc = make_world()
    proc.add(5000, ["/usr/bin/gen", "-i", "go"], ppid=4000, environ=env("deadbeef"))

    assert open_tab.find_new_session({5000}, 4000, "deadbeef", "/usr/bin/gen", proc) is None


def test_find_new_session_rejects_a_wrong_nonce():
    proc = make_world()
    proc.add(5000, ["/usr/bin/gen"], ppid=4000, environ=env("othernonce"))

    assert open_tab.find_new_session(set(), 4000, "deadbeef", "/usr/bin/gen", proc) is None


def test_find_new_session_rejects_a_wrong_binary():
    proc = make_world()
    proc.add(5000, ["/usr/bin/devin", "--", "go"], ppid=4000, environ=env("deadbeef"))

    assert open_tab.find_new_session(set(), 4000, "deadbeef", "/usr/bin/gen", proc) is None


def test_find_new_session_rejects_another_window():
    proc = make_world()
    proc.add(6000, ["/usr/bin/ptyxis"], ppid=1)
    proc.add(5000, ["/usr/bin/gen"], ppid=6000, environ=env("deadbeef"))

    assert open_tab.find_new_session(set(), 4000, "deadbeef", "/usr/bin/gen", proc) is None


def test_find_new_session_accepts_the_binary_as_second_argument():
    proc = make_world()
    proc.add(5000, ["/bin/bash", "-lc", "gen -i go"], ppid=4000, environ=env("deadbeef"))
    proc.add(5001, ["/usr/bin/gen", "-i", "go"], ppid=5000, environ=env("deadbeef"))

    assert open_tab.find_new_session(set(), 4000, "deadbeef", "/usr/bin/gen", proc) in (5000, 5001)


def test_find_new_session_skips_a_process_that_disappears():
    proc = make_world()
    proc.add(5000, ["/usr/bin/gen"], ppid=4000, environ=env("deadbeef"))
    proc.vanished.add(5000)
    assert open_tab.find_new_session(set(), 4000, "deadbeef", "/usr/bin/gen", proc) is None

    proc.vanished.clear()
    proc.add(5001, ["/usr/bin/gen"], ppid=4000, environ=env("deadbeef"))
    proc.vanished.add(5000)
    assert open_tab.find_new_session(set(), 4000, "deadbeef", "/usr/bin/gen", proc) == 5001


def test_find_new_session_rejects_a_nonce_that_is_only_a_prefix():
    proc = make_world()
    proc.add(5000, ["/usr/bin/gen"], ppid=4000, environ=env("deadbeef"))

    assert open_tab.find_new_session(set(), 4000, "deadbee", "/usr/bin/gen", proc) is None


# --- Proc over /proc ------------------------------------------------------


def test_proc_reads_this_process():
    proc = open_tab.Proc()
    me = os.getpid()
    assert proc.argv(me)[0].endswith("python3") or "python" in proc.argv(me)[0]
    assert proc.ppid(me) > 0
    assert me in proc.pids()
    assert isinstance(proc.environ(me), bytes)


# --- CLI ------------------------------------------------------------------


def fake_bin(directory, name):
    path = directory / name
    path.write_text("#!/bin/sh\nexec sleep 30\n")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def test_dry_run_prints_the_execute_string_and_touches_no_bus(tmp_path):
    fake_bin(tmp_path, "devin")
    environ = dict(os.environ, PATH=str(tmp_path) + os.pathsep + os.environ["PATH"])
    done = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--assistant",
            "devin",
            "--cwd",
            str(tmp_path),
            "--title",
            "next slice",
            "--prompt",
            "read session-handoffs/x.md",
            "--dry-run",
        ],
        capture_output=True,
        text=True,
        env=environ,
        cwd=str(tmp_path),
    )

    assert done.returncode == 0, done.stderr
    lines = done.stdout.strip().splitlines()
    assert len(lines) == 1
    outer = shlex.split(lines[0])
    assert outer[:2] == ["bash", "-lc"]
    inner = outer[2]
    assert inner.startswith("export RISEGEN_TAB_NONCE=")
    assert shlex.join([str(tmp_path / "devin"), "--", "read session-handoffs/x.md"]) in inner
    assert inner.endswith('; exec "${SHELL:-bash}"')


def test_dry_run_accepts_a_prompt_file(tmp_path):
    fake_bin(tmp_path, "gen")
    prompt_file = tmp_path / "prompt.txt"
    prompt_file.write_text("continue the slice\n")
    environ = dict(os.environ, PATH=str(tmp_path) + os.pathsep + os.environ["PATH"])
    done = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--gen-resume",
            "sess-9",
            "--model",
            "muse 30b",
            "--cwd",
            str(tmp_path),
            "--title",
            "resume",
            "--prompt-file",
            str(prompt_file),
            "--dry-run",
        ],
        capture_output=True,
        text=True,
        env=environ,
    )

    assert done.returncode == 0, done.stderr
    inner = shlex.split(done.stdout.strip())[2]
    assert shlex.join(
        [str(tmp_path / "gen"), "-m", "muse 30b", "-r", "sess-9", "-i", "continue the slice"]
    ) in inner


def test_dry_run_gen_resume_without_a_prompt(tmp_path):
    fake_bin(tmp_path, "gen")
    environ = dict(os.environ, PATH=str(tmp_path) + os.pathsep + os.environ["PATH"])
    done = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--gen-resume",
            "sid",
            "--model",
            "m x",
            "--cwd",
            str(tmp_path),
            "--title",
            "t",
            "--dry-run",
        ],
        capture_output=True,
        text=True,
        env=environ,
    )

    assert done.returncode == 0, done.stderr
    inner = shlex.split(done.stdout.strip())[2]
    assert shlex.join(["-r", "sid"]) in inner
    assert " -i " not in inner


def test_assistant_without_a_prompt_exits_2(tmp_path):
    done = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--assistant",
            "devin",
            "--cwd",
            str(tmp_path),
            "--title",
            "t",
        ],
        capture_output=True,
        text=True,
    )

    assert done.returncode == 2
    assert done.stdout.strip() == ""


def test_a_missing_cwd_fails_with_one_json_line(tmp_path):
    done = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--assistant",
            "claude",
            "--cwd",
            str(tmp_path / "nope"),
            "--title",
            "t",
            "--prompt",
            "x",
        ],
        capture_output=True,
        text=True,
    )

    assert done.returncode == 1
    assert done.stdout.count("\n") == 1
    report = json.loads(done.stdout)
    assert report["status"] == "tab_not_opened"
    assert "nope" in report["reason"]


def test_prompt_and_prompt_file_are_mutually_exclusive(tmp_path):
    done = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--assistant",
            "claude",
            "--cwd",
            str(tmp_path),
            "--title",
            "t",
            "--prompt",
            "x",
            "--prompt-file",
            "y",
        ],
        capture_output=True,
        text=True,
    )

    assert done.returncode == 2
    assert done.stdout.strip() == ""


# --- skill contract -------------------------------------------------------


def test_the_script_is_executable_python():
    assert SCRIPT.is_file()
    assert os.access(SCRIPT, os.X_OK)
    assert SCRIPT.read_text().splitlines()[0] == "#!/usr/bin/env python3"


def test_session_handoff_skill_sends_the_agent_to_the_script():
    text = SKILL_MD.read_text()
    assert "scripts/open_tab.py" in text
    assert "--prompt-file" in text
    assert '"status": "tab_opened"' in text
    assert "tab_not_opened" in text
    assert "call `org.gtk.Application.CommandLine` on that unique name" not in text


def test_gen_session_recovery_skill_points_at_the_same_script():
    text = RECOVERY_MD.read_text()
    assert "session-handoff/scripts/open_tab.py" in text
    assert "--gen-resume" in text
    assert "Do not write it by hand" in text


def test_skill_version_is_bumped():
    assert json.loads(SKILL_JSON.read_text())["version"] == "1.3.0"
    assert json.loads(RECOVERY_JSON.read_text())["version"] == "1.1.0"
