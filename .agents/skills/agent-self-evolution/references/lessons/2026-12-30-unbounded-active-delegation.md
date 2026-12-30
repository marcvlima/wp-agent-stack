# 2026-12-30 — Unbounded active delegation

## Category: `unbounded-active-delegation`

## Failure card

- **Symptom:** During the founder-approved R1–R7 correction batch for failed Lucens lab `20261229T045045Z`, repeated `gen` executor flights stayed active for long periods without a checkpointed artifact/acceptance signal. The deciding agent had to inspect transcripts and diffs directly to distinguish useful work from a stall, while the batch remained blocked on the executor path.
- **Claimed / implicit assumption:** because the executor process was still alive and sometimes busy, the correct action was to keep waiting; mandatory delegation made the wait unavoidable.
- **True:** process activity is not progress. The dispatch had no explicit checkpoint, deadline, artifact-freshness measure, or escalation trigger. The delay became founder-visible; the founder then explicitly authorized direct implementation for that batch (`nao precisa implementar pelo gen`) and the correction completed.
- **Cost:** hours of critical-path latency, extra supervisory reads, founder attention spent asking why the batch was taking so long, and loss of confidence in the executor path.
- **Important negative fact:** the deciding agent did not dispatch a concurrent writer into the same tree. The sibling rule against write collisions was honored. This failure is different: an active executor was treated as sufficient evidence that waiting was productive.

## Root process failure (not just technical bug)

The delegation recipe measured the wrong thing: executor liveness. Liveness says only that a process exists or is consuming work; it does not say that the promised artifact or acceptance is advancing. A mandatory-executor rule without a time/artifact checkpoint becomes an unbounded wait. The correcting process itself was missing a measurable escalation point, so the founder became the checkpoint.

## Rule (MUST / NEVER — generalized, category-level)

**MUST** give every executor dispatch a checkpoint or deadline and an artifact-based progress measure before launch: what file/diff/test/result should exist, by when it will be inspected, and what escalation happens if it does not. Process activity, token consumption, or a running test command is never itself progress. At the checkpoint, if no new artifact or acceptance evidence exists, **MUST** disclose the cost and escalate for an exception, repartition, or strategy change while preserving single-writer ownership. **NEVER** wait indefinitely merely because the executor is alive, and never use that escalation as permission to send a second writer into the same scope.

## Detection (how the next agent notices the category)

- Before dispatch: the recipe names the artifact/acceptance signal and the inspection checkpoint. Missing either fails review.
- During supervision: compare wall time since the last artifact-producing or acceptance-producing event, not since process start and not CPU/token activity.
- At the checkpoint: no new artifact/acceptance evidence means the delegation is unbounded-active, even if the process is alive.
- Any takeover remains governed by the concurrent-writer rule: prove finish/death or use disjoint scopes.

## Action plan

1. Matrix always-on line added: active delegation is bounded by checkpoint plus artifact evidence. ✔
2. Micro-spec layer updated: executor dispatches carry checkpoint, progress artifact, and escalation trigger. ✔
3. Future harness work may enforce those fields mechanically; until then the matrix detector is the review gate.

## Related skills

- `agent-self-evolution` — this closeout.
- `gen-prodops-enhancement` — delegated execution harness whose dispatches must carry these checkpoints.
- Holding matrix lessons `silent-delegation-failure` and `concurrent-executor-write-collision` — sibling categories: silence mistaken for success; silence mistaken for death; here, activity mistaken for progress.

## Evidence pointers (no secrets)

- Product memory: `risegen-lucensmind` branch `fix/lab-invitation-supersession`, memory-bank topic `lab-perfection`, entries for correction batch `20261229T045045Z` and PR #1053.
- Founder correction triggering this closeout: `nao precisa implementar pelo gen` during the R1–R7 batch.
