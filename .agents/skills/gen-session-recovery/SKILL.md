---
name: gen-session-recovery
description: Reopen gen sessions that a host freeze or reboot interrupted, and open a new assistant tab in the same Ptyxis. One tab per session. Never another terminal or window.
---

# Recover interrupted gen sessions

Use when a freeze, shutdown, or reboot cut gen sessions off, or when `session-handoff` must open the next slice in this same terminal. One tab per session, in the Ptyxis that owns the caller.

## Do not

- Do not run `gen sessions resume`. On a `ptyxis --standalone` window it starts a second Ptyxis.
- Do not run `ptyxis --tab` or `ptyxis -x`. Those talk to `org.gnome.Ptyxis`. When that name is unowned they create another window.
- Do not inject keystrokes. Do not open gnome-terminal, xterm, tmux, or a new Ptyxis.

## Find this window

Walk parent pids from this process until `cmdline` starts with `/usr/bin/ptyxis`. That pid is the only terminal. Its session-bus unique name is the row in `busctl --user list` whose second column is that pid (`:1.N`). If the walk does not reach a ptyxis, stop. Do not launch one. Report `tab_not_opened`.

## Who to reopen after a crash

`gen sessions interrupted --json`. Reopen every `interactive` entry whose `workspace_exists` is true. Skip `excluded_already_running`. Idle sessions get no `-i`. Mid-turn sessions get `-i` with gen's continuation sentence, including `last_action_summary` when it is present.

Command, in the session cwd:

```text
/home/marcus/.local/bin/gen -m '<model>' -r '<session_id>' [-i '<notice>']
```

Wrap it so the tab survives gen:

```text
bash -lc '<command>; exec "${SHELL:-bash}"'
```

`<model>` is the `model` field as stored, spaces included.

This skill does not read `session-handoffs/`. A handoff tab is a new assistant process. `session-handoff` supplies that `execute` string. The window rules stay here.

## Open the tab

Call `org.gtk.Application.CommandLine` on that unique name, object path `/org/gnome/Ptyxis`, signature `(oaaya{sv})`.

`platform-data` must include `options` as a single-boxed `a{sv}`:

- `tab` (b) true
- `execute` (s) the `bash -lc` string
- `working-directory` (ay, trailing NUL) the session cwd
- `title` (s) the session or slice name
- `cwd` (ay, trailing NUL) the same directory

Arguments are `aay` of NUL-terminated strings. A call that omits `options` returns 0 and changes nothing.

`g_shell_parse_argv` parses `execute`. It is not a shell. The shell operators live inside the `bash -lc` argument.

## Accept

For a crash resume: a new `gen -r <session_id>` whose parent chain reaches this ptyxis-agent, and the ptyxis pid count does not grow. Then append a `resumed` disposition for that `occurrence_id` in `~/.risegen/engine-home/session-recovery.json` (`launcher`: `ptyxis-standalone-tab`). That file is local. It is not the handoff a later session reads. If the process is missing, leave the occurrence pending.

For a handoff tab: the new assistant's parent chain reaches this same ptyxis, and the ptyxis pid count does not grow.
