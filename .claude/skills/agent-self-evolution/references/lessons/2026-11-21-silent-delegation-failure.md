# 2026-11-21 — silent-delegation-failure

**Category:** `silent-delegation-failure` (delegated execution returns no model-visible
output; the deciding context must not absorb the absence as success or as noise).

## Failure card (ledger — concrete incident, NOT the rule)

- **Symptom:** 8 consecutive subagent launches (both available agent types; parallel and
  single; long and ~75-word compact prompts) returned "(subagent produced no model-visible
  output)". Only a trivial ~40-word one-command prompt succeeded.
- **Claimed at first:** delegation is mandatory and working; implementation proceeds via
  subagents.
- **True:** the subagent runtime delivered no output and produced ZERO files for every
  implementation-sized prompt (verified by file reads / git status after each launch).
- **Cost:** ~8 wasted dispatch cycles before the pattern was recognized as a runtime
  defect rather than prompt-quality noise; risk of either stalling forever or silently
  doing the work locally while still reporting "via subagents".
- **Resolution:** disclosed the repeated silent failures in the deciding context, verified
  zero side effects from the failed launches, and fell back to local execution with every
  step command-verified (sanctioned by the session kickoff rule and founder memory after
  repeated silent failures). Disclosure carried into tasks.md and the final report.

## Generalized rule (product-agnostic)

MUST: a delegation that returns no model-visible output is a **named failure**, not an
empty success. After repeated silent failures (≥2 with verified zero artifacts), disclose
the failure class in the deciding context, verify the failed launches left no side effects,
and change strategy (smaller probe prompt to test the channel, or a disclosed local
fallback). NEVER report delegated work as done without reading its produced artifacts;
NEVER let a mandatory-delegation directive force an infinite retry loop against a dead
channel.

## Detection

- After every delegation: check for model-visible output AND for the expected artifacts
  (files, diffs, command results). Absence of both = silent failure, count it.
- A trivial one-command probe distinguishes "channel dead" from "prompt too large".
- The final report must state the actual execution mode (delegated vs disclosed fallback).

## Action plan

1. Lesson + INDEX row (this file). ✔
2. Matrix always-on line. ✔ Promoted to canonical `holding-central-ai-assets`
   (matrix MUST 29, v1.17.0) under founder authorization 2026-11-21 ("sim tudo ratificado
   pode fazer a promocao canonica"); reconcile across holding repos follows the canonical
   commit. First recorded in the risegen-dex vendored mirror (v1.13.0 baseline).
3. Runtime defect itself (subagent channel producing no output for implementation-sized
   prompts) is an engine/harness issue outside this repo — report to founder as a named
   absence, not fixable by prompt changes.
