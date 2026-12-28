#!/usr/bin/env python3
"""Open one new assistant tab in the Ptyxis that owns this process."""

import argparse
import json
import os
import shlex
import shutil
import sys
import time
import uuid

PTYXIS = "ptyxis"
NONCE_VAR = "RISEGEN_TAB_NONCE"
POLL_INTERVAL = 0.25
LIVENESS_SECONDS = 5.0


class OpenTabError(Exception):
    """A named reason why no tab was opened."""


ASSISTANTS = ("devin", "claude", "gen", "grok", "agy", "opencode")


def _resolve_binary(name, which):
    binary = which(name)
    if binary is None:
        raise OpenTabError("%s is not on PATH" % name)
    return binary


def assistant_argv(assistant, prompt, which=shutil.which):
    if assistant not in ASSISTANTS:
        raise OpenTabError("unknown assistant: %s" % assistant)
    if prompt is None or not prompt.strip():
        raise OpenTabError("prompt is empty")
    binary = _resolve_binary(assistant, which)
    if assistant == "devin":
        return [binary, "--", prompt]
    if assistant == "claude":
        return [binary, prompt]
    if assistant == "gen":
        return [binary, "-i", prompt]
    if assistant == "grok":
        return [binary, prompt]
    if assistant == "agy":
        return [binary, "--prompt-interactive", prompt]
    return [binary, "--prompt", prompt]


def gen_resume_argv(session_id, model, prompt=None, which=shutil.which):
    if not session_id or not str(session_id).strip():
        raise OpenTabError("session_id is empty")
    if not model or not str(model).strip():
        raise OpenTabError("model is empty")
    binary = _resolve_binary("gen", which)
    argv = [binary, "-m", model, "-r", session_id]
    if prompt is not None and str(prompt).strip():
        argv += ["-i", prompt]
    return argv


def build_execute(argv, nonce):
    inner = (
        "export " + NONCE_VAR + "=" + nonce + "; "
        + shlex.join(argv)
        + '; exec "${SHELL:-bash}"'
    )
    return shlex.join(["bash", "-lc", inner])


def _basename(argv):
    return os.path.basename(argv[0]) if argv else None


class Proc:
    """Process facts read from /proc."""

    def ppid(self, pid):
        with open("/proc/%d/stat" % pid, "rb") as fh:
            stat = fh.read()
        fields = stat[stat.rindex(b")") + 1 :].split()
        return int(fields[1])

    def argv(self, pid):
        with open("/proc/%d/cmdline" % pid, "rb") as fh:
            raw = fh.read()
        return [part.decode("utf-8", "replace") for part in raw.split(b"\0") if part]

    def pids(self):
        return [int(name) for name in os.listdir("/proc") if name.isdigit()]

    def environ(self, pid):
        with open("/proc/%d/environ" % pid, "rb") as fh:
            return fh.read()


def list_ptyxis(proc):
    found = []
    for pid in proc.pids():
        try:
            argv = proc.argv(pid)
        except OSError:
            continue
        if _basename(argv) == PTYXIS:
            found.append(pid)
    return found


def _reaches(pid, target, proc):
    seen = set()
    while pid and pid > 1 and pid not in seen:
        if pid == target:
            return True
        seen.add(pid)
        try:
            pid = proc.ppid(pid)
        except OSError:
            return False
    return pid == target


def find_window(start_pid, proc, override=None):
    if override is not None:
        try:
            argv = proc.argv(override)
        except OSError:
            raise OpenTabError("--ptyxis-pid %d is not a running process" % override)
        if _basename(argv) != PTYXIS:
            raise OpenTabError("--ptyxis-pid %d is not ptyxis" % override)
        return override

    pid = start_pid
    while pid and pid > 1:
        try:
            argv = proc.argv(pid)
        except OSError:
            break
        if _basename(argv) == PTYXIS:
            return pid
        try:
            pid = proc.ppid(pid)
        except OSError:
            break

    candidates = list_ptyxis(proc)
    if len(candidates) == 1:
        return candidates[0]
    if not candidates:
        raise OpenTabError(
            "no ptyxis window owns this process and none is running; "
            "not launching one"
        )
    raise OpenTabError(
        "several ptyxis processes are running (%s); pass --ptyxis-pid"
        % ", ".join(str(p) for p in sorted(candidates))
    )


def find_new_session(before, window_pid, nonce, binary, proc):
    want = os.path.basename(binary)
    marker = (NONCE_VAR + "=" + nonce).encode()
    for pid in proc.pids():
        if pid in before:
            continue
        try:
            if marker not in proc.environ(pid).split(b"\0"):
                continue
            argv = proc.argv(pid)
        except OSError:
            continue
        names = {os.path.basename(a) for a in argv[:2]}
        if want not in names:
            continue
        if not _reaches(pid, window_pid, proc):
            continue
        return pid
    return None


def _pid_alive(pid, proc):
    try:
        proc.ppid(pid)
    except OSError:
        return False
    return True


def ptyxis_command_line(window_pid, execute, cwd, title):
    """Ask the Ptyxis that owns window_pid for one new tab. Nothing else."""
    os.environ.setdefault(
        "DBUS_SESSION_BUS_ADDRESS", "unix:path=/run/user/%d/bus" % os.getuid()
    )
    import gi

    gi.require_version("Gio", "2.0")
    from gi.repository import Gio, GLib

    connection = Gio.bus_get_sync(Gio.BusType.SESSION, None)

    def call(name, args, signature, destination="org.freedesktop.DBus", path=None):
        return connection.call_sync(
            destination,
            path or "/org/freedesktop/DBus",
            destination,
            name,
            args,
            GLib.VariantType(signature),
            0,
            3000,
            None,
        ).unpack()[0]

    unique_name = None
    for candidate in call("ListNames", None, "(as)"):
        if not candidate.startswith(":"):
            continue
        try:
            owner = call(
                "GetConnectionUnixProcessID",
                GLib.Variant("(s)", (candidate,)),
                "(u)",
            )
        except GLib.Error:
            continue
        if owner == window_pid:
            unique_name = candidate
            break
    if unique_name is None:
        raise OpenTabError(
            "no session-bus connection is owned by ptyxis pid %d" % window_pid
        )

    cwd_bytes = cwd.encode() + b"\0"
    options = {
        "tab": GLib.Variant("b", True),
        "execute": GLib.Variant("s", execute),
        "working-directory": GLib.Variant("ay", cwd_bytes),
        "title": GLib.Variant("s", title),
        "cwd": GLib.Variant("ay", cwd_bytes),
    }
    variant = GLib.Variant(
        "(oaaya{sv})",
        (
            "/org/gnome/Ptyxis",
            [b"ptyxis\0"],
            {
                "options": GLib.Variant("a{sv}", options),
                "cwd": GLib.Variant("ay", cwd_bytes),
            },
        ),
    )
    connection.call_sync(
        unique_name,
        "/org/gnome/Ptyxis",
        "org.gtk.Application",
        "CommandLine",
        variant,
        GLib.VariantType("(i)"),
        0,
        5000,
        None,
    )


def _read_prompt(args):
    if args.prompt is not None:
        return args.prompt
    if args.prompt_file is None:
        return None
    try:
        with open(args.prompt_file, "r", encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError as exc:
        raise OpenTabError("cannot read --prompt-file: %s" % exc)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="open_tab.py",
        description="Open one new assistant tab in the caller's Ptyxis.",
    )
    parser.add_argument("--assistant", choices=ASSISTANTS)
    parser.add_argument("--gen-resume", metavar="SESSION_ID")
    parser.add_argument("--model")
    parser.add_argument("--cwd", required=True)
    parser.add_argument("--title", required=True)
    prompt = parser.add_mutually_exclusive_group(required=False)
    prompt.add_argument("--prompt")
    prompt.add_argument("--prompt-file")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--ptyxis-pid", type=int)
    args = parser.parse_args(argv)
    if args.gen_resume and not args.model:
        parser.error("--gen-resume requires --model")
    if not args.gen_resume and not args.assistant:
        parser.error("--assistant or --gen-resume is required")
    if (
        args.assistant
        and not args.gen_resume
        and args.prompt is None
        and args.prompt_file is None
    ):
        parser.error("--assistant requires --prompt or --prompt-file")
    if args.assistant and args.gen_resume:
        parser.error("--assistant and --gen-resume are mutually exclusive")
    return args


def _resolve_cwd(raw):
    cwd = os.path.abspath(os.path.expanduser(raw))
    if not os.path.isdir(cwd):
        raise OpenTabError("cwd is not an existing directory: %s" % cwd)
    return cwd


def run(args, proc=None, start_pid=None, now=time.monotonic, sleep=time.sleep):
    proc = Proc() if proc is None else proc
    start_pid = os.getpid() if start_pid is None else start_pid
    cwd = _resolve_cwd(args.cwd)
    prompt = _read_prompt(args)

    if args.gen_resume:
        command = gen_resume_argv(args.gen_resume, args.model, prompt)
        assistant = "gen"
    else:
        command = assistant_argv(args.assistant, prompt)
        assistant = args.assistant

    nonce = uuid.uuid4().hex
    execute = build_execute(command, nonce)

    if args.dry_run:
        print(execute)
        return 0

    window_pid = find_window(start_pid, proc, args.ptyxis_pid)
    before = set(proc.pids())
    ptyxis_before = len(list_ptyxis(proc))

    ptyxis_command_line(window_pid, execute, cwd, args.title)

    deadline = now() + args.timeout
    session_pid = None
    while True:
        session_pid = find_new_session(before, window_pid, nonce, command[0], proc)
        if session_pid is not None:
            break
        if now() >= deadline:
            raise OpenTabError(
                "the D-Bus call returned but no new %s process appeared in "
                "ptyxis pid %d within %.0fs" % (assistant, window_pid, args.timeout)
            )
        sleep(POLL_INTERVAL)

    alive_until = now() + LIVENESS_SECONDS
    while now() < alive_until:
        if not _pid_alive(session_pid, proc):
            raise OpenTabError(
                "the new process %d exited at once; a program that opens a "
                "desktop window is not a session" % session_pid
            )
        sleep(POLL_INTERVAL)

    ptyxis_after = len(list_ptyxis(proc))
    if ptyxis_after > ptyxis_before:
        raise OpenTabError(
            "the ptyxis process count grew from %d to %d: another window was "
            "opened" % (ptyxis_before, ptyxis_after)
        )

    print(
        json.dumps(
            {
                "status": "tab_opened",
                "pid": session_pid,
                "window_pid": window_pid,
                "cwd": cwd,
                "assistant": assistant,
            }
        )
    )
    return 0


def _fail(reason):
    print(json.dumps({"status": "tab_not_opened", "reason": reason}))
    return 1


def main(argv=None):
    args = parse_args(argv)
    try:
        return run(args)
    except OpenTabError as exc:
        return _fail(str(exc))
    except OSError as exc:
        return _fail("%s: %s" % (type(exc).__name__, exc))
    except ImportError as exc:
        return _fail("python3-gi is required for the D-Bus call: %s" % exc)
    except Exception as exc:  # GLib.Error and anything the bus raises
        return _fail("%s: %s" % (type(exc).__name__, exc))


if __name__ == "__main__":
    sys.exit(main())
