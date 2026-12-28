# Layer — git and delivery

## MUST

1. Founder-authorized commits; session/agent trailers when the project requires them.
2. After platform/connector/edge changes: rebuild/redeploy before asking humans to test (`development-flow`).
3. Pre-flight drift (`rise-flow`) before large work.
4. Status vocabulary: `ideation` · `in progress` · `refining` · `done` — **done** only with pending list empty or cancelled with reason.
5. An authorized change is delivered only when the remote default branch contains it. Detector, before the turn ends: `git ls-remote origin refs/heads/<default>` names a commit that contains the paths the turn changed. A green gate, a staged index, a side worktree, or a published artifact built before that commit does not satisfy the detector (category `delivery-left-off-default-branch`).
6. When a requester names an authoritative ref, commit, path, snapshot, or checkout, read load-bearing tree facts from that exact authority after verifying its identity. A nearby checkout or cached scan may be used only after proving it resolves to the same authority; otherwise stop with `authority_unavailable` or `authority_mismatch`. Detector: every tree-grounded report carries the authority identity and the read commands/paths used; missing or mismatched identity fails the report (category `stale-tree-authority`).
7. Before roadmap or implementation reconnaissance, establish a fresh repository anchor even when the dispatcher did not name one: verify the repository path, `git rev-parse HEAD`, `git status --short --branch`, and freshness against `origin/main` or the repo's upstream default branch after fetching. If the checkout is stale, dirty in a way that affects the facts, or ambiguous, refetch or create/use a clean worktree before reading load-bearing facts. The report MUST name the verified path and commit and the freshness check. Detector: file-existence claims, census counts, or integration-state claims without that anchor fail the report (category `stale-reconnaissance-context-anchor`).

## NEVER

- Silent `git push` of secrets.
- Closing ABG/feature **done** while SKIPs that are in-scope remain without owner tasks.
- Infer current repository state from an old checkout, an unverified worktree, a cache, or a prior scan; a fact that is true of the wrong tree is a false measurement of the requested repository (category `stale-reconnaissance-context-anchor`).
