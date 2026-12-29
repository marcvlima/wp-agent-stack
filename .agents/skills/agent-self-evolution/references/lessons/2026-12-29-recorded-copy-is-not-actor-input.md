# 2026-12-29 — recorded copy is not actor-visible input

## Failure card

- **Symptom:** the accompanist interrupted validation lab `20261229T012035Z` at turn zero after reading the persisted `session.opened` invitation, which contained legacy rows `#4162/#4163` under “Open tasks of your ratified plan”.
- **Claimed:** those rows had been presented to the actor, so the run was flow-misdirected.
- **True state:** the actor-visible first-turn prompt artifact did not contain `#4162`, `#4163`, `#4155`, `#4156`, `#4157`, `Open tasks of your ratified plan`, or `PENDING REMEDIATION`; it did contain the newly deployed complete-mini-delivery rule. The actor executed zero steps. The interruption was a monitor false positive, while the divergence itself exposed a real duplicate-producer defect.
- **Cost:** a healthy validation lab was destroyed before its first action, a false interruption reason was permanently journaled, and the correction cycle had to be restarted.
- **Concrete evidence:** `memory-bank/lab-perfection/failures/20261229T012035Z/analysis.md` in `risegen-lucensmind`; the lab-time prompt artifact comparison recorded there.

## Category

`recorded-copy-is-not-actor-input`

## Generalized rule

Before attributing exposure, omission, misrouting, or receipt to a prompt-driven actor, read the exact bytes emitted on the actor-visible path. A persisted invitation, journal event, driver/send log, producer-side copy, intended payload, or synthetic label proves only what the producer recorded or intended; it is never proof of what the actor was shown.

Detector: every interruption or verdict about prompt/input content names the actor-visible artifact or protocol envelope by path/source plus byte count or hash, and records the comparison with the producer-side record. A missing actor-visible artifact/hash invalidates that verdict.

## Action plan

1. Generalize the always-on matrix rule for driven input into actor-visible receipt/input.
2. Sharpen the lab accompaniment skill so a flow-misdirection or prompt-content interruption requires the actor-visible prompt bytes before `lab.interrupt` / `task.cancel`.
3. Keep this lesson as the concrete trigger case.
4. Reconcile the matrix and skill mirrors only through the normal founder-authorized landing flow.
