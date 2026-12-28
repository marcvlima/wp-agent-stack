# Shared configuration bled across lanes

## Category: `shared-config-lane-bleed`

## Failure card

```text
SYMPTOM: A newly launched llama.cpp inference lane answered correctly through
the product Gateway, but the co-located runtime was still configured with the
prior lane's model id, the warm/cache probes targeted that wrong id, and the
probe base still contained the engine health suffix plus an unspecified bind
address. The mandatory fail-closed cache-policy gate therefore did not execute
on the first boot.
CLAIMED: The implementation assumption was that adding the catalog entry,
recipe, and engine launch flags was enough because generic integration wiring
would resolve the launched lane identity.
TRUE: The resolution chain had no branch for that engine kind, so a shared
configuration value owned by another engine family won as an implicit
fallback. The engine also exposed a different health endpoint shape, and
successful Gateway inference did not prove the control-plane wiring.
COST: The first acceptance was invalid despite a correct user-visible answer;
the deployment required additional fixes, reviews, a rebuild, and a restart.
Worse, the system nearly accepted a lane without executing its mandatory
cache-policy gate.
```

## Root process failure (not just technical bug)

The implementation verified the user-visible inference path before verifying
that every control-plane consumer had resolved the same launched lane. The
acceptance sequence treated a good answer as broad integration evidence. In
reality, identity resolution, probe construction, runtime defaults, warm/cache
gates, and capability provenance are separate wires and each needs its own
read-back or paired test.

## Action plan

- Promote the generalized rule into the new matrix layer
  `configuration-resolution.md` and index that layer from the always-on
  matrix.
- Keep the paired cross-engine resolution tests landed with the connector fix
  as the detector for this category.
- Treat future lane acceptance as incomplete until the launched process
  identity/environment, warm/cache probe target, cache-gate verdict, heartbeat
  model list, and product-path inference have all been read back independently.

## Rule (MUST / NEVER — generalized, category-level)

**MUST** resolve downstream identity, probe targets, defaults, and capability
provenance explicitly from the lane actually launched, with paired cross-engine
tests and independent live read-back before acceptance. **NEVER** let shared
configuration or a nearby lane act as an implicit fallback for a different
lane, and never treat successful inference as proof that control-plane wiring
is correct.

## Detection (how the next agent notices the category)

- Logs or process environment name a model/lane different from the lane just
  launched.
- A probe URL carries a health suffix as if it were an API root, or uses an
  unspecified bind address as a client address.
- A resolution chain has a fallback to shared configuration but no branch for
  the engine kind being added.
- Acceptance evidence contains a successful chat answer but lacks the launched
  environment/argv, warm/cache target, cache-gate verdict, and heartbeat model
  read-back.

## Related skills

- `quality-enforcement` — paired tests for the resolution chain before commit.
- `development-flow` — rebuild/redeploy and independent read-back before
  retest.
- `local-inference-policy` — product-side inference acceptance stays behind
  the product Gateway.

## Evidence pointers (no secrets)

- `lakenbeach/risegen-inference-connector` PR #155: lane identity resolution,
  health-root normalization, runtime default, and parser provenance fix.
- `lakenbeach/risegen-inference-connector` PR #156: loopback normalization for
  a `0.0.0.0` llama.cpp bind address.
- `lakenbeach/risegen-model-runtime` PR #59: explicit reasoning-control
  pass-through needed by the launched engine contract.
- Live evidence on 2026-12-21 after the fixes: runtime `DEFAULT_MODEL` matched
  the launched lane, cache-policy passed with 99.67% trunk reuse and 11.8%
  prefill ratio, heartbeat reported one model, and Gateway chat/tool acceptance
  passed.
