# 2026-12-25 — stale authority copy used as evidence

## Failure card

- **Symptom:** while judging lab `20261225T210456Z`, the first audit was run with the
  lab-perfection scripts present in the convenient local checkout. That copy was stale
  (`lab_audit.py` sha256 `e14ab4cd…`). It reported `gap_between_steps` OUT for a
  648-second council round.
- **Claimed / nearly claimed:** a second lab defect row — the council round had no live
  producer.
- **True state:** the authoritative copy on `origin/main` (`lab_audit.py` sha256
  `e31c027c…`) already contained `COUNCIL_STEP_KINDS`; the same journal and facts sidecar
  audited as `gap_between_steps: PENDING` and only one real OUT (`approval_mode`). The
  second defect was an agent-side measurement error.
- **Cost:** a false finding had to be withdrawn inside the failure record; if reported
  uncorrected it would have sent the founder a phantom defect row and could have driven an
  unnecessary correction.
- **Concrete evidence:** `/tmp/spec005-lab-20261225T210456Z/audit-main.txt`;
  `memory-bank/lab-perfection/failures/20261225T210456Z/analysis.md` in
  `risegen-lucensmind` records the correction.

## Category

`stale-tree-authority` recurrence (`stale-authority-copy-used-as-evidence` as the trigger shape)

## Generalized rule

A named authority ref, commit, deployed path, or canonical artifact is the only tree for
evidence. Before running or citing a versioned script/skill/harness artifact, establish
the authority and compare identity (hash/version/ref). A convenient checkout, mirror,
cache, or older extracted copy is not evidence. If it differs, extract/read the exact
authority and rerun the measurement before forming a verdict.

Detector: record the authority identity and artifact identity beside the measurement; a
missing comparison or a hash/ref mismatch invalidates the verdict.

## Action plan

1. No new matrix rule is needed: the canonical matrix already carries `Named authority is the only tree`
   and `Reconnaissance requires a fresh repository anchor`. This lesson records a recurrence of
   `stale-tree-authority`.
2. Keep this lesson as the concrete trigger case.
3. Reconcile the matrix into holding repos when the founder authorizes commit/push.
4. When operating long-lived monitor/harness copies, copy them from the verified authority
   in the same block and preserve the artifact hash in evidence.
