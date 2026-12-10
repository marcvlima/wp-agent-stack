# Task readiness contract (RULE-TASK-SPEC / OM §10.3)

A Task body is cheap-executor-ready only when ALL hold. `exec_readiness`
reports violations; treat warnings as blockers.

## Required

- `## Premise` — exact, falsifiable description of what the code/repo looks
  like NOW. A mismatch at execution time is a STOP signal, not an
  improvisation prompt. Never restate the DoD.
- `## implementation_repo` — exact `owner/repo`; matches the node `repo`.
- Exact file paths touched.
- Exact commands — literal command lines, never "run the appropriate tests".
- Runnable `## Gate` with explicit pass criterion (e.g.
  `` `uv run pytest tests/test_x.py -q` exits 0 ``) — or a backtick-quoted
  command inside `## DoD`.
- Bounded one-commit scope. If it needs two commits or two repos, split it.
- `## DoD` — observable done condition.

## `## Parallel` (ADR 0086 — SHOULD, not yet fail-closed)

Every Task SHOULD declare `## Parallel`: the sibling tasks it may run
alongside, or `serialized — <named dependency>`. Only real dependencies
justify serialization — shared file, generated artifact, ordering
constraint; convenience ordering is not a dependency. The orchestrator uses
this to build parallel execution waves (one `execute`-tier subagent per
task). Undeclared serialization is a TOP-review finding, not a readiness
blocker — until ABG policy promotes it.

## Forbidden judgment vocabulary (case-insensitive)

`as needed` · `as appropriate` · `appropriately` · `properly` ·
`as necessary` · `if needed` · `adjust accordingly` · `improve the` ·
`clean up the` · `refactor cleanly`

Source of truth: `pkg/policy/readiness.go` (`JudgmentVocabulary`) in
`risegen-agentic-backlog-gate`. The bridge script mirrors this list — keep
both in sync when either changes.

## Body minimums (pkg/policy body rules)

| Type | Min chars | journey_ref | acceptance | DoD | spec fields |
|---|---|---|---|---|---|
| feature | 350 | yes | yes | no | — |
| story | 400 | yes | yes | no | spec_kind, spec_uris, repos |
| task | 200 | no | no | yes | implementation_repo |

Bodies in English; canonical refs are full `https://` URLs only.
