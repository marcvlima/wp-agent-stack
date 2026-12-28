# 2026-11-21 — Shared per-account catalog cache: picker LISTING is not proxy ROUTING (listing ≠ serving)

**Category:** `shared-cache-listing-vs-routing-mismatch` (primary) · `listing-acceptance-mistaken-for-serving-acceptance` · `session-proxy-mismatch-misdiagnosed-as-code-defect`

**Complements:** [`2026-11-21-build-before-decisive-probe.md`](2026-11-21-build-before-decisive-probe.md)
(acceptance in one client layer is not acceptance in another) and
`self-reported-effect-without-readback` (read the affected state back independently).

## Failure card (ledger only — the concrete incident is NOT the rule)

- **Symptom:** A loopback proxy dynamically injected real gateway model ids into the served
  catalog the CLI `/model` picker reads. The picker listed all 116 gateway models in the
  founder's session, but selecting one (`qwen4-max`) and sending a message failed with the
  client's generic "There's an issue with the selected model … It may not exist or you may not
  have access to it." The leading hypothesis became "the client rejects real (non-vendor) ids at
  inference" — i.e. the injection mechanism itself was broken and would need vendor-shaped ids +
  a rewrite restored.
- **Claimed:** real-id injection is insufficient for USE because the client validates the model
  id at inference and rejects non-vendor ids.
- **True:** the served-catalog cache is **per-account and shared across ALL sessions**. The
  injecting proxy writes the injected rows into that shared cache, so EVERY session's picker
  shows them — but only a session whose traffic is **intercepted by that proxy** can ROUTE the
  id to the gateway. The founder tested in a **different, non-intercepted** session
  (`HTTPS_PROXY` unset, base URL unset), which sent the real gateway id straight to the vendor
  host → `404 not_found_error "model: qwen4-max"` → the generic client error. The injection code
  was correct.
- **Decisive A/B probe:** (A) the same id direct to the vendor host with the account credential,
  NO proxy → `404 not_found_error` (reproduces the failure exactly); (B) the same id through the
  intercepting proxy → `200`, metered in the gateway's execution-events store. End-to-end in an
  intercepted session: select the id, send a message → coherent gateway reply rendered, proxy
  `forward … 200`, gateway event metered (triple independent read-back). Other sessions had
  already metered the same id successfully — falsifying the client-rejection hypothesis.
- **Cost:** a near-miss false verdict ("real-id approach broken at inference") that would have
  retired a working mechanism and restored a removed id-rewrite pool. Avoided by locating the
  failing session's actual proxy env (`/proc/<pid>/environ`) and reproducing both paths before
  concluding.

## Generalized rule (no product / vendor / operator names)

**MUST** distinguish a **listing surface** from a **routing/serving path** when an injection
mechanism feeds a **shared, per-account cache**. A picker that lists injected items in every
session does NOT mean every session can serve them: only sessions whose traffic traverses the
injecting proxy can route the injected ids. **Listing acceptance ≠ serving acceptance.**

Before declaring an injection mechanism "broken at use" from a single failing session:
1. **Identify the failing session's actual transport** — read its proxy/base-URL env from
   `/proc/<pid>/environ`, not from assumption. A shared cache makes the picker look identical
   across intercepted and non-intercepted sessions.
2. **Reproduce both paths as an A/B** — the id direct to the upstream (no proxy) vs the id through
   the injecting proxy — and read the effect back independently (upstream status, proxy forward
   log, metering store). A `404 model-not-found` from the upstream proves a routing mismatch, not
   a client-side id-validation defect.
3. **Never restore a removed mechanism** (id pool / rewrite) on the strength of one failing
   session whose transport was not verified.

## Detection / action

- A failure report of the form "the item is listed but using it fails" on a shared-cache
  injection → FIRST check the failing session's proxy env, THEN A/B the two transports, BEFORE
  touching the injection code.
- Document the operational constraint at the launcher entry point: injected catalog items require
  an intercepted session; a bare session shows them (shared cache) but cannot serve them. There
  is no per-session cache isolation in the client, so this is an operational boundary, not a code
  defect to "fix" by reshaping ids.
