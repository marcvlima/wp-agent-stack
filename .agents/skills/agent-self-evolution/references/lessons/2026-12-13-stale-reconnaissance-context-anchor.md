# Stale reconnaissance context anchor

## Category: `stale-reconnaissance-context-anchor` (family: `stale-tree-authority`)

## Failure card

SYMPTOM: Roadmap reconnaissance agent `2a825ce9` inspected a stale or wrong repository state and returned obsolete OpenContext facts as current.
CLAIMED: `framework/occtx/feedback.go` and the runtime predicate files did not exist; the census was `26/4/8`; and no integration worktree existed.
TRUE: Current OpenContext `main` already contained the feedback and runtime predicate work, the census before CGA-038 was `36/0/4`, and an active integration worktree existed.
COST: A parallel reconnaissance lane was wasted, and the stale report created a risk of dispatching obsolete implementation work.

## Root process failure (not just technical bug)

The agent treated an existing checkout as a trustworthy picture of the current repository without first establishing its identity and freshness. It did not verify the repository path, `HEAD`, worktree status, or relationship to the upstream default branch, and it did not name a verified commit in the report. Each claim could have been true of an old checkout while still being false as a measurement of current `main`.

This is a recurrence of the broader `stale-tree-authority` family. The prior rule covered a dispatcher-named authority; this incident shows the same failure when the reconnaissance task merely implies that the current default branch is the subject. The missing measurement was a mandatory freshness anchor before any roadmap or implementation reconnaissance.

## Rule (MUST / NEVER — generalized, category-level)

MUST: Before any roadmap or implementation reconnaissance, verify the repository path, `git rev-parse HEAD`, `git status --short --branch`, and freshness against `origin/main` or the repo's upstream default branch after fetching. If the checkout is stale or ambiguous, refetch or use a clean worktree before reading load-bearing facts, and name the verified path and commit in the report.

NEVER: Never infer current repository state from an old checkout, an unverified worktree, a cache, or a prior scan. A fact that is true only of the wrong tree is a false measurement of the requested repository.

## Detection (how the next agent notices the category)

- A reconnaissance report makes file-existence, census, branch, or integration-state claims but does not name the verified repository path, commit, and freshness check.
- The report contradicts a newer default-branch fact or an active worktree inventory; re-establish the anchor instead of reconciling from memory.
- The inspected checkout is behind the upstream default branch, has an ambiguous branch/worktree identity, or cannot explain whether local changes affected the scanned files.
- Detector: file-existence claims, census counts, or integration-state claims without `git rev-parse HEAD` plus an upstream freshness check fail the report.

## Action plan

1. Promote the product-neutral fresh-anchor rule to `matrix-always-on.md` with its detector.
2. Add the operational git commands and fail-closed reporting requirement to `references/matrix-layers/git-and-delivery.md`.
3. Record this lesson, add the INDEX row, and keep the concrete ledger in `failures/T-104.md`.
4. Minor-bump `skill.json` because this lesson also promotes a new always-on matrix rule.

## Related skills

`research-before-asserting` · `rise-flow` · `memory-bank` · `agent-self-evolution`

## Evidence pointers (no secrets)

- Incident input to this closeout: roadmap reconnaissance agent `2a825ce9`.
- Stale claims: missing `framework/occtx/feedback.go`, missing runtime predicate files, census `26/4/8`, and no integration worktree.
- Current-state facts stated in the incident: feedback and runtime predicates present on current `main`, census `36/0/4` before CGA-038, and an active integration worktree.
