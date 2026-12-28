# 2026-11-21 — Premature "unachievable" from a single probe; the requester's counterexample ignored

**Category:** `premature-generalization-from-single-probe` (primary) · `ignored-requester-counterexample` · `pattern-filter-mistaken-for-catalog`

**Corrects:** the "verified external fact" paragraph of
[`2026-11-21-build-before-decisive-probe.md`](2026-11-21-build-before-decisive-probe.md)
(category `published-row-device-filter`), which over-generalized one negative probe into a
channel-wide impossibility. That paragraph is amended in place; this lesson carries the correction.

## Failure card (ledger only — the concrete incident is NOT the rule)

- **Symptom:** A response-injection probe published one option row whose id was a raw non-vendor
  model name. The first-party remote **device** picker did not render it. The agent concluded the
  device "filters published rows against the vendor's own catalog", declared device-side use of
  non-vendor models **"unachievable / a named absence"**, reverted the mechanism, and filed a lesson
  stating the channel "cannot be extended with non-vendor ids … do not re-attempt it."
- **Claimed:** the device filter is an **exact-catalog membership** test against vendor ids, so *no*
  non-vendor id can ever render → the whole channel is dead.
- **True:** the filter is a **substring / name-pattern** test (the id must *contain* a vendor token
  such as `claude` or `anthropic`), **not** an exact-id catalog. A non-vendor model **aliased under a
  vendor-flavored name** (e.g. `<model>-claude-compatible`) **passes** the filter and renders. The
  single probe used an id with **no** vendor substring, so it was filtered — a negative result for
  *that input shape*, not proof of channel impossibility. Primary-source confirmation: the LiteLLM
  "Use Claude Code with Non-Anthropic Models" guide §7 states verbatim that the picker "only keeps
  gateway models whose id contains `claude` or `anthropic`", and shows the alias
  `model_name: kimi-k3-claude-compatible` → `litellm_params.model: moonshot/kimi-k3`. The shipped
  client binary's gateway-discovery filter (`/(claude|anthropic)/i`) is the same predicate.
- **Cost:** a false "unachievable" verdict was delivered to the founder, a working channel was
  retired, and a lesson encoding the wrong impossibility was filed. The founder had to correct it
  with a **known-working counterexample** ("I already made it work with LiteLLM — research how and
  solve it"). The revert itself was correct discipline (honoring the pre-registered fallback); the
  defect was the **over-broad impossibility claim** layered on top of it.

## Generalized rule (no product / vendor / operator names)

**MUST NOT** declare a channel "unachievable / impossible / a named absence" from a **single probe
with one input shape** while the **filter predicate itself is unverified**. A negative result for
input *X* bounds only *X*; it does not enumerate the filter. **Characterize the predicate** (what
exactly is tested — substring? pattern? exact membership? a server-side catalog?) before retiring
the channel.

**MUST** treat a requester's **known-working counterexample** as decisive evidence that overturns a
negative generalization. When the requester says "I already made this work", the impossibility claim
is falsified by existence; **research the counterexample's mechanism first** (primary sources + the
requester's actual config) and only then re-derive the verdict. Never re-assert the absence over the
requester's empirical proof.

**MUST** distinguish a **pattern/substring filter** from an **exact-catalog membership filter**. A
non-vendor item **aliased under a vendor-flavored name** passes a pattern filter; it fails an exact
catalog. "The vendor's own catalog" is an assumption about the predicate, not a measurement — verify
which one it is before concluding non-vendor items can never pass.

**NEVER** let a pre-registered do-nothing fallback (correctly honored) launder an **over-broad
impossibility claim**. The fallback says "do not ship this mechanism *now*"; it does not license
"this channel can *never* work for *any* input." Keep the fallback decision and the channel-viability
claim separate.

## Action plan (so the CATEGORY cannot recur)

1. **Matrix always-on line (prepared — promotion OWED, see below):**
   > **Declare a channel "unachievable" from one probe of one input shape while the filter predicate
   > is unverified** — a negative result bounds only that input; characterize the predicate
   > (substring/pattern vs exact-catalog) before retiring the channel; a requester's known-working
   > counterexample falsifies an impossibility claim — research its mechanism first; a pattern filter
   > admits a non-vendor item aliased under a vendor-flavored name (category
   > `premature-generalization-from-single-probe`).
2. **Probe template:** every decisive render/filter probe records the **input shape** it tested and
   the **predicate hypothesis** it discriminates; a single negative is logged as "false *for this
   shape*", never "channel dead", until the predicate is characterized.
3. **Counterexample gate:** before writing "unachievable / named absence", check whether the
   requester has asserted a working counterexample; if so, the absence claim is blocked pending
   research of that counterexample.
4. **Amend the prior lesson** in place (done) so the wrong "verified external fact" cannot be cited
   as authority by a future agent.

## Detection

- A verdict reads "impossible / unachievable / cannot be extended / do not re-attempt" derived from
  **one** probe with **one** input, with no characterization of the filter predicate → over-broad.
- A "named absence" is filed while the requester has stated a working counterexample → the
  counterexample was ignored; research it before the absence stands.
- A filter is described as "against the vendor's catalog" without evidence distinguishing exact
  membership from a name pattern → unverified predicate assumption.

## Promotion status (honest)

- Correction lesson + INDEX row written in the vendored consumer copy (this repo); the prior
  lesson's wrong paragraph amended in place.
- **Canonical promotion to `holding-central-ai-assets` + matrix-always-on line + skill version bump
  + cross-repo reconcile are OWED / BLOCKED:** the canonical assets repo is foreign-dirty, so
  committing the promotion there is not authorized this session. The prepared matrix line above is
  ready to land once canonical is clean. Do not silently sync the vendored copy out of step.

## Concrete evidence (redacted — no secrets)

- Primary source: LiteLLM `docs/tutorials/claude_non_anthropic_models` §7 — picker keeps only ids
  containing `claude`/`anthropic`; alias `kimi-k3-claude-compatible` → `moonshot/kimi-k3` renders.
- Shipped client binary: gateway-discovery filter `/(claude|anthropic)/i` (same predicate).
- Failed probe input: a raw non-vendor id with **no** vendor substring → filtered at device render.
- Founder counterexample (verbatim, Portuguese): "no device … da pra usar sim porque eu ja fiz
  funcionar cm o lite llm entao tem que pesquisar como e resolver."
