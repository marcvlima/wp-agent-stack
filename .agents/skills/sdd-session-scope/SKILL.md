---
name: sdd-session-scope
description: Bound one implementation session to a single Speckit phase or task range, or one BMAD goal. When requesting_session is none and that unit is finished, hand off the rest in the same terminal.
---

# SDD session scope

Use while planning or implementing a Speckit or BMAD slice. The assistant does not matter. This skill does not vendor Speckit or BMAD and does not add sections to `spec.md` or `plan.md`.

## The unit

Bind the session to exactly one of:

- one Speckit `tasks.md` phase (Setup, Foundational, one user story, or Polish), or an explicit task-id range inside one phase
- one BMAD story-plan goal

A second phase or a second independent goal is the next session. Do not start it here.

`max_task_items`, when written, is the count of task items already inside that unit. It is a record, not a stop gate, and this skill has no numeric default. The BMAD guide of roughly 500 changed lines excluding tests is a split signal inside BMAD, not a cap here.

A missing phase, range, or goal fails closed: do not implement.

## Planning

Speckit planning names the phase or the task-id range this session will implement and refuses a second one. BMAD planning names the one goal. Record `requesting_session` on the invocation: a session id, or the literal `none`.

## While implementing

After each finished task, look at the next unchecked item.

- If it is outside the bound unit, or the unit is fully checked, or a second independent goal appeared, stop before starting it.
- `requesting_session: none` — run `session-handoff`. That skill writes the delta and opens one tab in this terminal.
- a session id — return the remainder to that parent. Do not open a tab.
- the field is missing — do not infer `none`. Do not open a tab and do not start the next unit.

Read `session-handoff` and `gen-session-recovery` for the file and the tab. Do not call `gen sessions resume` or `ptyxis --tab`.
