# 2026-11-21 — Build before the decisive probe

**Category:** `build-before-decisive-probe` (primary) · `published-row-device-filter` (external fact — **CORRECTED same day**, see below)

## Failure card (ledger only — the concrete incident is NOT the rule)

- **Symptom:** A response-injection mechanism was built, shipped, redeployed and probed to make
  non-vendor model ids selectable in a first-party remote-control **device** picker. The injection
  fired correctly at the proxy (`action=inject injected=1` against the real first-party host, client
  parsed it cleanly), but the **device picker never rendered the injected row**. The founder reported
  the row absent and a "model may not exist or you may not have access" error on the pinned id.
- **Claimed (hypothesis A1):** the device web app renders published option rows verbatim, so authoring
  a row in the first-party bootstrap response (or in client settings) makes a non-vendor id
  device-selectable.
- **True:** A1 is **false for the probed id shape**. The device web app **filters published rows by a
  vendor-token name pattern**; the probed raw non-vendor id (no vendor substring) is dropped at render.
  *(CORRECTED: the original wording "against the vendor's own catalog … regardless of where authored"
  over-generalized to an exact-catalog impossibility — the filter is a substring pattern, and a
  vendor-flavored alias passes; see the correction note below.)* The
  governing council had pre-registered this exact risk (challenge R7-i: "if the device filters
  published rows against its own catalog, BOTH options fail at the render and only do-nothing
  remains") and a decision rule (R8: adopt iff the device render AND switch round-trip are proven;
  else fall back to do-nothing, "honor the rule even if it disappoints").
- **Cost:** the full mechanism (≈197 production lines + 5 paired tests + an ADR + a commit + a live
  redeploy + a child restart) was invested **before** the single decisive unknown (A1) was resolved.
  R8 then mandated a full revert. The gateway routing/metering itself was never in doubt and stayed
  proven — the wasted effort was the render-channel mechanism, not the routing.

## Generalized rule (no product / vendor / operator names)

**MUST** resolve a single explicitly-unverified external gate (a render / filter / acceptance
behavior that the whole design hinges on) with the **cheapest decisive probe BEFORE building the full
mechanism**. When a council or plan names one unknown as decisive for multiple options, that unknown
is the experiment — not the code. **MUST** pre-register a do-nothing fallback and **honor it even if
it disappoints** and even if the design was already ratified; ratification of a design never waives
its empirical gate.

**NEVER** treat "the client accepts/parses/recognizes/publishes the row" as evidence that "the device
renders the row" — acceptance in one layer (the CLI client) is not acceptance in another (the remote
web app).

> **CORRECTION (2026-11-21, same day — see
> [`2026-11-21-premature-unachievable-from-single-probe.md`](2026-11-21-premature-unachievable-from-single-probe.md)):**
> the original "verified external fact" here — *"a device picker that filters published rows against
> the vendor's own catalog cannot be extended with non-vendor ids … do not re-attempt it"* — was
> **WRONG / over-broad**. The filter is a **substring/name-pattern** test (id must *contain* a vendor
> token like `claude`/`anthropic`), **not** an exact-id catalog. A non-vendor model **aliased under a
> vendor-flavored name** passes and renders (LiteLLM `claude_non_anthropic_models` §7; client binary
> `/(claude|anthropic)/i`). The single probe used an id with no vendor substring → a negative for
> *that shape*, not channel impossibility. The `build-before-decisive-probe` rule above **stands**;
> only the channel-wide impossibility claim is retracted. Do **not** cite the retracted claim.

## Action plan (so the CATEGORY cannot recur)

1. **Matrix always-on line (prepared — promotion OWED, see below):**
   > **Build the full mechanism before resolving the one decisive external gate it hinges on** —
   > probe a named render/filter/acceptance unknown with the cheapest decisive experiment first;
   > acceptance in one client layer is not acceptance in another; pre-register a do-nothing fallback
   > and honor it even if it disappoints (category `build-before-decisive-probe`).
2. **Plan template:** every design whose viability rests on a single unverified external behavior
   carries a "decisive probe" step ordered BEFORE the implement step, with the fallback pre-registered.
3. **Council discipline (already worked here):** keep naming the decisive unknown explicitly and
   pre-registering the decision rule; the failure was investing in the build before the probe, not
   the council's analysis.

## Detection

- A plan/commit sequence shows `implement → commit → redeploy → probe` where the probe tests an
  unknown the plan itself flagged as decisive → the order is inverted; the probe must come first
  (or a minimal mock probe before the full build).
- A design claims device/remote acceptance from client-side parse/recognize facts alone, with no
  independent read-back of the actual device render → missing measurement.

## Promotion status (honest)

- Lesson + INDEX row written in the vendored consumer copy (this repo).
- **Canonical promotion to `holding-central-ai-assets` + matrix-always-on line + skill version bump
  + cross-repo reconcile are OWED / BLOCKED:** the canonical assets repo is foreign-dirty (uncommitted
  foreign work), so committing the promotion there is not authorized this session. The prepared
  matrix line above is ready to land once the canonical repo is clean. Do not silently sync the
  vendored copy out of step with canonical.

## Concrete evidence (redacted — no secrets)

- Proxy log: `{"msg":"route","host":"<first-party-api-host>","class":"bootstrap","action":"inject","injected":1}`.
- Founder device read-back: picker lists vendor rows only; injected non-vendor row absent.
- Independent metering read-back: gateway `forward` 200 + metered completion events for the non-vendor
  id (routing/metering proven; render is the failed gate).
- Revert read-backs: source restored (0 injection symbols), gate 21 PASS, redeployed binary serves the
  bootstrap path as verbatim pass-through (no inject), pre-existing session PID + global-state
  fingerprints unchanged.
