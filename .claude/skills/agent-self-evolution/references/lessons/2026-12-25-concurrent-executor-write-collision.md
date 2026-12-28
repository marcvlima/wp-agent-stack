# 2026-12-25 — Concurrent executors writing the same tree (write-war)

## Category: `concurrent-executor-write-collision`

## Failure card

- **Symptom:** During a correction implementation, the deciding agent dispatched a first executor into a git worktree. After a long silence without a completion report, the executor was presumed stalled, and a second executor was dispatched into the SAME worktree with overlapping write scope. The first executor was in fact still alive. For roughly an hour the two executors overwrote and reverted each other's edits (timestamps showed repeated external clobbering); stability returned only after both finished and the deciding model arbitrated every conflicting hunk itself, then dispatched a third executor for the final state.
- **Claimed:** the first executor was stalled/dead, so a second writer in the same tree was safe.
- **True:** silence is not termination. An executor without a completion report is still a writer until it verifiably finishes or is verifiably dead. Two writers with overlapping scope in one tree is a write-war by construction — regardless of how careful each writer is.
- **Cost:** about one hour of wall time lost in a founder-visible critical path, double implementation work, reverted edits, an extra arbitration cycle, and erosion of trust. The founder ruled this failure grave and ordered it into the global directives.

## Root process failure (not just technical bug)

The deciding agent treated an absence of evidence (no report yet) as evidence of absence (executor dead), and then violated single-writer ownership of a mutable tree. The category is not "an executor was slow" — it is **overlapping write scopes dispatched to concurrent executors**. A git worktree, a directory, or a file set is a single-writer resource: ownership must be exclusive, transferred explicitly, never assumed lapsed.

## Rule (MUST / NEVER — generalized, category-level)

**NEVER** dispatch a second writer into a tree, directory, or file scope while a first writer of that scope is merely silent or suspected-stalled. Before any takeover, prove the first writer finished (completion report) or is verifiably dead (process/state evidence, not elapsed time), and record the ownership transfer in the dispatch. When parallelism is wanted, partition scopes disjointly (separate worktrees or non-overlapping file sets) with exactly one writer per scope; a shared tree is never a parallelization boundary. **MUST** treat any suspected stall as a read-only investigation first: inspect, never write through the suspected writer's scope.

## Detection (how the next agent notices the category)

Before dispatching any executor:

- Does the write scope overlap with any executor still without a completion report? If yes — stop; disjoint or sequential only.
- Am I about to dispatch because something "seems stuck"? Then the next action is read-only inspection of that executor's state, never a second writer.
- After the fact: repeated unexpected file-content changes in a worktree the agent itself did not make are the smell of a write-war in progress — stop all writers but one immediately.

## Related skills

- `agent-self-evolution` — this closeout.
- Holding matrix always-on rule on silent delegation (2026-11-21 lesson) — the sibling failure: there, silence was mistaken for success; here, silence was mistaken for death. Both are the same root error of reading absence-of-evidence as evidence.

## Evidence pointers

- Incident: spec-005 monitor-corrections implementation session, 2026-12-25, executors a8fdcd9c and 34fcc4e3 in worktree `worktrees/spec005-monitor-corrections`; write-war window visible in file mtimes 20:34-20:46.
