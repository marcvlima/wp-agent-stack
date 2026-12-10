---
name: speckit-abg-bridge
description: >
  Convert a Spec Kit feature directory (specs/NNN-*/) into an ABG backlog tree
  DRAFT for the plan-decomposition gate. MANDATORY bridge between Spec Kit
  output and ABG structure — never apply, never write backlog status from
  tasks.md checkboxes. Use after /speckit-plan or /speckit-tasks, before any
  ABG write, in every RiseGen repo (hub ADR 0085).
---

# Skill: speckit-abg-bridge — Spec Kit artifacts → ABG tree draft (never applies)

Canonical rule: **hub ADR 0085**. Spec Kit is the spec-authoring front-end;
ABG (via A2A only) remains the sole source of truth for backlog structure,
status and evidence. This skill is the only sanctioned path from
`specs/NNN-*/` to backlog structure.

## The pipeline (non-negotiable order)

1. `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-tasks`
   produce `specs/NNN-name/` artifacts (committed, English).
2. **This skill** runs `scripts/speckit_abg_bridge.py` to emit a *draft* tree +
   gap report. The script writes local files only — it never calls ABG.
3. A drafting-capable model fills every `<TODO>` in the draft (Premise, Gate,
   DoD, parent refs) using the repo's real state — this is the MID-draft step
   of `plan-decomposition`.
4. TOP-tier review per `plan-decomposition` §3 (altitude, premise-verifiable,
   runnable gates, no judgment vocabulary, rollups, body contracts, placement).
5. `op:apply` via A2A (`POST ${RISEGEN_GLOBAL_BASE_URL}/abg/a2a/v1/message`,
   `{"text":"<op json>"}`), then `op:relink` under the chosen Epic/Opportunity,
   then `op:validate` + `op:exec_readiness` per task before stage advance.
6. Execution is exclusively the OM §10.2 loop via `plan-execution` /
   `op:plan_manifest`. Spec Kit `implement`/`converge` never close backlog
   items.

## Running the bridge

```bash
python3 scripts/speckit_abg_bridge.py \
  --feature-dir specs/NNN-name \
  --repo lakenbeach/<product-repo> \
  --parent lakenbeach/risegen-agentic-backlog-gate#<epic> \
  --out-dir specs/NNN-name/abg-draft
```

Outputs: `draft-tree.json` (an `op:apply` payload — **do not submit
unreviewed**) and `report.md` (gap list). `--feature-dir` defaults to
`.specify/feature.json` or the newest `specs/` dir.

## What the draft contains

- **Feature** ← the spec-kit feature (title from spec.md; body carries
  `## type/Parent/lucens_journey_ref/Summary/Acceptance/Stories/Out of
  scope/Risks/References` per OM §4.4).
- **Story per user story** ← `spec_kind: speckit`, `spec_uris` = canonical
  `https://github.com/<repo>/blob/main/specs/NNN-*/...` URLs (never relative
  paths), acceptance scenarios extracted from spec.md.
- **Task per open `tasks.md` checkbox** ← grouped by `[USn]` label;
  description, detected file paths and gate commands embedded; `## Premise`,
  `## Gate`, `## DoD` emitted as `<TODO>` placeholders the drafting model
  MUST fill before review. Spec Kit `[P]` markers are preserved as a
  `## Parallel` declaration (ADR 0086 — planning maximizes task
  independence; execution is per-task subagents). Done `[x]` tasks are
  skipped (they are history, not backlog).
- Tasks without `[USn]` (Setup/Foundational/Polish phases) are reported as
  gaps — place them under a Feature-level story or handle manually.

## Hard rules

- **Never `op:apply` from this skill or its hooks.** Apply is a separate,
  reviewed act (plan-decomposition §4).
- **Never treat tasks.md checkboxes as backlog status.** Status lives only in
  ABG (`status:*` labels via A2A).
- **Hooks are dry-run only.** `.specify/extensions.yml` may invoke the bridge
  with output to `specs/NNN-*/abg-draft/`; hooks MUST be `optional: true` and
  MUST NOT call A2A write ops. See `references/extensions-yml.template.yml`.
- **A2A-only writes.** Every structural/status mutation goes through
  `${RISEGEN_GLOBAL_BASE_URL}/abg/a2a`; raw `gh` for hierarchy/status is
  forbidden (hub ADR 0067, OM §9).
- **English artifacts.** Draft bodies, titles and reports are English.
- **Issue-home placement (OM §1.1).** Feature/Story land on
  `lakenbeach/risegen-agentic-backlog-gate`; Tasks carry
  `implementation_repo` = the product repo.
- **Step 0 before any ABG call:** `./scripts/ensure-abg.sh` (or the repo
  equivalent) — healthz `abgOk: true`; if down, report `abg_unreachable`,
  never fall back.

## Body contracts the draft must satisfy

Feature ≥350 chars/2 sentences + journey_ref + acceptance + canonical refs;
Story ≥400 chars + spec_kind/spec_uris/repos + acceptance + empty open
questions; Task ≥200 chars + DoD + `## Premise` + runnable `## Gate` or
command-bearing DoD + `## implementation_repo` + zero judgment vocabulary
(`references/task-readiness.md`). Full text: OM §4.4–4.6 and
`pkg/policy/readiness.go` in the ABG repo.

## When NOT to use

- The feature has no `specs/` artifacts yet → run `/speckit-specify` first.
- The work is a pure service/ops operation with no spec → infra-ops are
  guard-exempt; do not write backlog items for them (agentic-backlog v2.10).
- A ratified `docs/plans/` doc already exists → use `plan-decomposition`
  directly; this bridge is for Spec Kit-authored specs.
