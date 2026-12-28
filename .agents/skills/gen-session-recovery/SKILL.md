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

`session-handoff/scripts/open_tab.py` finds it: it walks the parent pids to `/usr/bin/ptyxis`. An assistant whose commands run under a daemon has no such parent; the script then accepts the only Ptyxis running, and refuses when there are none or several. Do not launch one. Report `tab_not_opened`.

## Who to reopen after a crash

`gen sessions interrupted --json`. Reopen every `interactive` entry whose `workspace_exists` is true. Skip `excluded_already_running`. Idle sessions get no `-i`. Mid-turn sessions get `-i` with gen's continuation sentence, including `last_action_summary` when it is present.

The same script resumes it in one new tab of that window, wrapped so the tab survives gen. `<model>` is the `model` field as stored, spaces included.

```text
python3 <skills>/session-handoff/scripts/open_tab.py --gen-resume '<session_id>' --model '<model>' --cwd '<session cwd>' --title '<session name>' [--prompt '<notice>']
```

This skill does not read `session-handoffs/`. `session-handoff` opens handoff tabs with the same script.

## Open the tab

The script makes the call. Do not write it by hand. A D-Bus return of 0 does not prove that a tab opened.

## Accept

For a crash resume: append a `resumed` disposition for that `occurrence_id` in `~/.risegen/engine-home/session-recovery.json` (`launcher`: `ptyxis-standalone-tab`). That file is local. It is not the handoff a later session reads. If the process is missing, leave the occurrence pending.

Acceptance is the script's `"status": "tab_opened"` line, quoting a `pid` that did not exist before the call, and a ptyxis pid count that did not grow. Processes that were already running prove nothing.
