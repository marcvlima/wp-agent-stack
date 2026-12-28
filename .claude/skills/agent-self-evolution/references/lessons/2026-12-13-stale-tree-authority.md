# Stale tree authority

## Category: `stale-tree-authority`

## Failure card

SYMPTOM: A read-only exploration subagent titled `CGA-037 harness exploration` returned obsolete repository facts after being explicitly told that the current authority was `origin/main` at `62533b2` in `/tmp/oc-main-verify` and not to use the stale `main` checkout.
CLAIMED: `CGA-037 OUT OF SCOPE`; no `spec/conformance/baseline.sh` existed; `clauses_partial_count` was 4; and old CGA-013/029/034/035 partial rows were current.
TRUE: The declared authority had `CGA-037 PARTIAL`, `baseline.sh` present, census `35/1/4`, and a 244-row baseline.
COST: Incorrect grounding for a conformance architecture decision; the answer required re-verification and could have derailed the CGA-037 design.

## Root process failure (not just technical bug)

The explorer treated a convenient local checkout as interchangeable with the authority named in its dispatch. It did not verify source identity before reading facts, did not carry the authority ref/commit into its report, and did not stop when the only tree it inspected was not the tree it was told to use. Each stale statement could be locally true of the wrong tree while still being a false measurement of the requested subject.

## Rule (MUST / NEVER — generalized, category-level)

MUST: When a requester or task names an authoritative ref, commit, path, snapshot, or checkout, verify that authority's identity and read every load-bearing tree fact from that exact authority before reporting. Use a nearby copy, cache, or prior scan only after proving it resolves to the same authority. If the exact authority cannot be read or the copy cannot be proven equivalent, stop with a named `authority_unavailable` or `authority_mismatch` state.

NEVER: Never report tree facts from a convenient checkout, stale clone, cache, or prior scan after a current authority has been named; never omit the authority identity (for git, the ref and commit) that grounds those facts.

## Detection (how the next agent notices the category)

- Before accepting a tree-grounded report, look for the authority identity beside the facts. For git, the report must tie the facts to a ref and full or unambiguous short commit; absence of that identity fails the report.
- Compare the inspected checkout's identity with the declared authority before using it. A branch name is insufficient when multiple checkouts or a moving remote ref are involved.
- If facts contradict the requester's current-state statement, re-read the declared authority rather than reconciling from memory or a nearby checkout.
- Detector: a report or dispatch result that cites paths/files/counts but cannot cite the exact authority commit and the reads performed inside that authority is an instance of this category.

## Action plan

1. Promote the product-neutral rule to `matrix-always-on.md` with its detector.
2. Add the operational form to `references/matrix-layers/git-and-delivery.md`.
3. Record this lesson, add the INDEX row, and keep the concrete ledger in `failures/T-103.md`.

## Related skills

`research-before-asserting` · `rise-flow` · `memory-bank` · `agent-self-evolution`

## Evidence pointers (no secrets)

- Incident input to this closeout: `CGA-037 harness exploration`; declared authority `origin/main` at `62533b2` in `/tmp/oc-main-verify`.
- Stale claims: `CGA-037 OUT OF SCOPE`, missing `spec/conformance/baseline.sh`, `clauses_partial_count 4`, old CGA-013/029/034/035 rows.
- Current-authority facts stated in the incident: `CGA-037 PARTIAL`, `baseline.sh` present, census `35/1/4`, baseline 244 rows.
