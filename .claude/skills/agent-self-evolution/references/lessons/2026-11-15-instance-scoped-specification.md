# Instance-scoped specification — the trigger case written as the scope

## Category: instance-scoped-specification · named-framework-substituted

## Failure card

```text
SYMPTOM: The founder rejected a delivered specification: "A spec não deve
  considerar só o Qwen. Mas entender de que forma a nossa Arquitetura tem que
  abstrair isso dos clientes. E tem que usar o framework do speckit."
CLAIMED: The agent specified an investigation of the one model lane on which a
  client had misbehaved — "where does the fix for this lane belong?" — and
  presented it as the requested specification. It also wrote the document by
  hand with five sections the framework's template does not have, and left
  three items of the framework's own quality checklist unchecked "on purpose",
  explained in a note.
TRUE: The failing lane was the trigger case. The requester's system serves many
  models on several engines to many clients; what was owed was the abstraction
  the architecture guarantees to every client, with the failing lane as one
  observed entry. The framework the requester named has a template and a
  quality gate; both were treated as advisory.
COST: One full specification discarded and rewritten; a backlog item created
  with an instance-scoped title that now needs correcting; a peer session was
  told the wrong scope; founder attention spent on a correction the standing
  matrix rule ("a defect on one model/endpoint/input is a CLASS") already
  covered.
```

## Root process failure (not just technical bug)

Two failures, one habit: the agent optimised for the request as first worded
instead of for what the requester's system owes.

1. **Anchoring on the instance.** The incoming brief described one model, one
   client and four candidate layers. The agent verified those facts carefully —
   and even found evidence that the instance framing was confounded (two models
   on two different engines) — yet answered the confound by widening the
   *measurement* (a grid) and not the *question*. The matrix rule on instances
   being a class was read as a rule about fixes, so it did not fire while
   writing a specification. This is a recurrence of a known family, which makes
   it a detection defect first: nothing checked the artifact's scope.
2. **Substituting the named framework.** The framework says a specification is
   WHAT and WHY for stakeholders and gives a checklist to prove it. The agent
   decided its content did not fit, added its own sections, and recorded the
   failing checklist items as a justified exception. A gate item failing "by
   design" is a deviation, and a deviation belongs to the requester before
   delivery, not in a note after it.

## Rule (MUST / NEVER — generalized, category-level)

- **NEVER** scope a fix, a specification, a plan or a research question to the
  single model, endpoint, input or client that exposed a defect. The instance
  is the trigger case; the scope is the class and, where clients are involved,
  the abstraction the architecture owes them.
- **MUST** state, before writing, the population the instance belongs to and
  what every member of it should get; the instance then appears as one case.
- **NEVER** deliver an artifact produced under a framework the requester named
  with that framework's own quality gate failing. Content that does not fit the
  template moves to the phase where the framework puts it, or the misfit is
  raised with the requester before delivery.

## Detection (how the next agent notices the category)

- **Instance-removal test.** Delete the instance's name (the model, the
  endpoint, the client) from the artifact's title, scope statement and success
  criteria. If they stop making sense, the artifact is instance-scoped.
- **Population check.** The artifact names how many members the population has
  and where that number was read. No number, or "1", when the system serves
  many, fails.
- **Gate check.** Count unchecked items in the named framework's checklist at
  delivery. Any number above zero without the requester's recorded ruling
  fails; a note explaining why an item fails "by design" is the tell.
- **Sections check.** Headings of the delivered artifact minus headings of the
  framework's template is an empty set, or each extra heading is one the
  requester asked for by name.

## Related skills

- `research-before-asserting` — the confound was found by evidence; the rule
  here is to let evidence change the question, not only the measurement.
- Matrix MUST 12 / NEVER 23 (a defect on one instance is a class) and NEVER 17
  (`mandated-deliberation-skipped`) — both extended by this lesson.
- `plan-fidelity` — same principle one phase later: the registered plan is the
  acceptance.

## Evidence pointers (no secrets)

- `risegen-inference-connector`, branch `002-reasoning-stream-loop-misfire`:
  `specs/002-reasoning-stream-loop-misfire/checklists/requirements.md`, Notes
  ("Validation iteration 2 … iteration 1 was a single-lane investigation spec
  with five non-template sections and three failing items").
- Same repo, `memory-bank/2026-11-15-reasoning-stream-loop-misfire/activeContext.md`,
  section "Founder correction".
- Backlog task `lakenbeach/risegen-agentic-backlog-gate#3646` — title written
  at the instance scope.
