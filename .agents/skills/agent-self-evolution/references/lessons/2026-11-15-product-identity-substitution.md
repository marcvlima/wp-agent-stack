# Product identity substitution — engine name used as product identity

## Category: product-identity-substitution

## Failure card

```text
SYMPTOM: During a tooling-enablement session, user-facing prose and a committed
  artifact (a .gitignore comment) referred to the product by the underlying
  engine's name ("Qwen Code") — e.g. "Qwen Code é suportado", "Qwen Code session
  temp". The founder corrected: the reference must use the product name and the
  correct product directories.
CLAIMED: The engine name was treated as the product identity — the name the
  session runtime happens to run on was used as the name of the product being
  delivered.
TRUE: The engine-home AGENTS.md identity block mandates the product identity
  ("RiseGen AI Code") and forbids naming the underlying engine, framework, or
  model vendor. Engine-named literal paths (.qwen/commands/, --integration qwen)
  are technical artifacts and stay verbatim; prose and committed comments name
  the product.
COST: Founder correction mid-delivery; brand inconsistency shipped in a merged
  PR artifact (.gitignore comment) that now needs a follow-up fix.
```

## Root process failure (not just technical bug)

The agent had the identity block in context (engine-home AGENTS.md) but treated
it as a "who am I" answer rule, not as a naming rule for **all** user-facing
output and committed artifacts. When scaffolding tooling, the engine's own
naming (paths, flags, integration keys) leaked into prose and comments because
the agent pattern-matched on the tool's own vocabulary instead of the product's
declared identity. The category is substitution: the underlying engine's name
replaced the product's declared identity in surfaces where only the product
identity is correct.

## Rule (MUST / NEVER — generalized, category-level)

- **MUST** use the product identity declared in the repo AGENTS.md /
  engine-home identity block in user-facing prose and committed artifacts.
- **NEVER** use the underlying engine, framework, or vendor name as the
  product identity. Engine-named literal paths, flags, and integration keys
  stay verbatim as technical artifacts; the surrounding prose names the
  product.

## Detection (how the next agent notices the category)

- Before writing user-facing prose or committing an artifact, check: does any
  string name the engine/framework/vendor instead of the declared product
  identity?
- Grep committed diffs for the engine's name outside literal paths/flags
  (e.g. in comments, docs, prose).
- A reviewer/founder asking "why does this say the engine's name?" is the
  category firing.

## Related skills

- `agent-self-evolution` (this protocol)
- Repo AGENTS.md identity block (per-product declaration)

## Evidence pointers (no secrets)

- Session 2026-11-15, repo risegen-spatium: spec-kit enablement session;
  `.gitignore` comment "Qwen Code session temp" committed in PR #132;
  founder correction message naming the product identity requirement.
- Engine-home AGENTS.md identity block (product identity mandate).
