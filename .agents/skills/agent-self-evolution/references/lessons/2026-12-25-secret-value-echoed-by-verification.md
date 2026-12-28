# 2026-12-25 — Secret value echoed by a presence verification

## Category: `secret-value-echoed-by-verification`

## Failure card

- **Symptom:** During a deployment-environment verification, the assistant needed to prove that a credential-bearing environment variable was present in a running process. The command printed environment lines instead of a redacted presence probe, and the credential value appeared in the session transcript.
- **Claimed:** the verification was only checking whether the variable existed.
- **True:** the command's output shape was not key-only. It emitted values as well as names, so the secret became transcript evidence. The correct proof is a boolean/name-only probe such as `<redacted-present>`; the value is never evidence.
- **Cost:** the credential must be treated as exposed and rotated; the transcript cannot be unwritten, and the incident consumed trust and attention during an unrelated validation run.

## Root process failure (not just technical bug)

The verification recipe was improvisational: it reused a broad environment-inspection shape for a narrow presence question. The failure category is not "a token existed" — it is **unbounded output around secrets**. A probe that only needs existence must construct its output explicitly and never delegate redaction to care or memory.

## Rule (MUST / NEVER — generalized, category-level)

**MUST** verify secret presence with output that is key-only, boolean-only, or a fixed redaction marker. **NEVER** print environment blocks, process-environment dumps, credential-bearing configuration, or command output that may contain secret values into transcripts, logs, evidence, or error reports. Any accidental emission is an exposure: do not repeat the value, record only that exposure occurred, and rotate the credential through its owning secret store.

## Detection (how the next agent notices the category)

Before running a verification that touches environment, process metadata, configuration, or credential stores, inspect the command's output shape:

- Does it print only names, booleans, counts, hashes explicitly approved for evidence, or fixed redaction markers?
- If it prints values, lines, or unstructured dumps, rewrite it before execution.
- After any accidental emission, do not quote or copy it; mark the credential exposed and raise rotation.

A safe probe has the shape `test -n "$VAR" && echo VAR=present` (or the equivalent for the target system), never `env | grep VAR` and never an unfiltered `/proc` environment dump.

## Related skills

- `sops-age-secrets` — canonical storage and synchronization; ciphertext only in git.
- `lucens-deploy` — product-specific deployment rule that credential values are never printed.
- `agent-self-evolution` — this closeout.

## Evidence pointers (no secrets)

- Incident transcript: spec-005 validation session, 2026-12-25, environment verification of the running lab process. The emitted value is intentionally not copied here.
- Concrete trigger family: presence verification of a credential in process environment.
- Corrected probe shape used afterwards: fixed redaction markers only (`<redacted-present>` / `<empty>`).
