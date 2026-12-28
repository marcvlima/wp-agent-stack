# Floor protocol — phases, entries, the round brief

This is the full protocol. SKILL.md is the index; this file is the contract
`scripts/floor.py` enforces.

## Session directory

Default: `memory-bank/<topic>/brainstorms/<session-id>/`.

Created by `floor.py open`. Holds `facts.md`, `floor.jsonl`, `session.json`
(roster + topic; derived from the `convene` entry if missing), and
`record.md` after `close`.

`floor.jsonl` is append-only. `seq` is 1-based and consecutive. A round N
entry always has a greater `seq` than every round N-1 entry — a
manifestation cannot land after the next round has opened.

## Entry schema

Every line of `floor.jsonl` is one JSON object with exactly these keys:

| Key | Type | Meaning |
|---|---|---|
| `seq` | int | 1-based, consecutive, assigned by `post`/`open` |
| `ts` | string | ISO-8601 UTC (`YYYY-MM-DDTHH:MM:SSZ`) |
| `round` | int | 0 = convene; caller-supplied thereafter |
| `phase` | string | `convene` \| `open` \| `research` \| `cross` \| `converge` \| `close` |
| `author` | string | seat id, or `host` |
| `author_kind` | string | `council` \| `individual` \| `host` |
| `type` | string | see tables below |
| `body` | string | the manifestation, verbatim |
| `addressed_to` | [string] | seat ids; required on `question`, `seat_absent`, and `seat_rejoin` |
| `answers` | [int] | `seq`s this entry answers (questions, research requests, objections) |
| `requested_by` | string | seat id; required on `research_result`; empty otherwise |
| `refs` | [int] | `seq`s cited (required on `decision`: seat entries) |

No other file is the discussion. A host paraphrase, a subagent scratchpad,
or a "private note" is a side channel and a violation of invariant 2.

## Host types (closed verb set)

| Type | Phase | Body |
|---|---|---|
| `facts` | convene | the facts pack, copied from `facts.md` |
| `agenda` | convene | the topic and that the host holds no position |
| `convene` | convene | the roster as JSON `{"topic","seats":[{"id","kind"}]}` |
| `relay` | any | a pointer that round N is open; the brief **is** the floor, not this text |
| `research_result` | research | the result of a seat's request; `requested_by` names that seat; `answers` names the request `seq` |
| `protocol` | any | a protocol act that is not a deliberation (warning, round-not-closed, …) |
| `record` | close | the close: outcome, citations to seat `seq`s, and `escalated_to_ratifier` when there is no convergence |
| `seat_absent` | any | named absence; `addressed_to` is the missing seat; body contains the reason. Protocol act, not a position. |
| `seat_rejoin` | any | authorized return after a `seat_absent`; `addressed_to` is the returning seat; body carries `effective_from_seq:<n>` and `authorized_by:<name>` as same-line tokens. Protocol act, not a position. |

A host `position`, `support`, `objection`, `decision`, or `research_request`
is rejected at `post` and named by `verify` (`host_verb_violation`,
`host_research_request`, `host_authored_decision`).

### Absence and rejoin

`seat_absent` is true of the moment it records and is never rewritten or
deleted. If the same seat later really returns with authorization, the host
appends `seat_rejoin`; append-only means the absence remains visible. The
rejoin body must carry these line tokens (the value on the same line as the
key; they may be on separate lines from each other):

```
effective_from_seq: <seq at which the seat's real presence became effective>
authorized_by: <name of the person or authority who authorized continuation>
```

`effective_from_seq` must be after the `seat_absent` seq. Speech after the
absence but before that effective seq is still `fabricated_seat`; speech at
or after it is covered, even when the rejoin itself is scribed later. The
late scribing is visible because the rejoin has its own `seq` and timestamp.

A validly rejoined seat counts as present at end-of-floor derivation:
unanswered questions addressed while it was present still block close, its
`support`/`objection` count in consensus derivation, and `record.md` renders
its real manifestations rather than the stale absence line.

Verifier limit: `verify` checks floor consistency, not oracle truth. It can
prove that a rejoin names a prior absence, carries both tokens, has a coherent
effective seq, and covers later speech. It cannot prove that the named
authorizer truly authorized the return. The mitigation is procedural, not
cryptographic: the rejoin is visible, names `authorized_by`, and any tension
recorded on the floor remains in the append-only record.

## Seat types

| Type | Typical phase | Must |
|---|---|---|
| `position` | open (also cross, as a restatement) | the seat's claim and the evidence it rests on |
| `proposal` | open or cross | a candidate solution, named as such; the only source of rows in the record's candidate-solutions table |
| `research_request` | open or cross | what to look up and why; never authored by the host |
| `question` | open or cross | `addressed_to` names present seats; those seats must answer before the round closes |
| `concede` | cross | what is conceded, and why; may `answers` a conflicting `position` |
| `refine` | cross | what changed, and why; may `answers` a question or a conflict |
| `hold` | cross | what is held, and why |
| `support` | converge | the proposal supported, and why |
| `objection` | converge | the proposal objected to, and why; a seat must `answers` it before consensus |
| `decision` | close | cites seat entries by `seq` in `refs` (and/or `answers`). Never authored by the host. |

## Phases in order

### 1. convene (round 0)

`open` writes three host entries and nothing else: `facts`, `agenda`,
`convene`. Seats do not speak.

### 2. open (round 1)

Each seat is handed the round-1 brief (the convene floor only) and posts
`position`, optional `research_request`s, optional `question`s. Openings
do not see each other; this is the one phase where that is intended.

### 3. research

`pending` lists open `research_request`s. The host executes each (see
`research.md`) and posts `research_result` with `requested_by` = the
asking seat and `answers` = the request `seq`. Results are on the floor
before any later `cross`. The host does not add requests of its own.

### 4. cross (minimum two distinct rounds; no cap)

For round N, each present seat receives `round-brief --round N` — the
complete floor through round N-1, verbatim. The seat must:

1. Answer every `question` addressed to it (`answers` contains that `seq`).
2. Respond to every `position` that conflicts with its own.
3. Then `concede`, `refine`, or `hold`, with a stated reason.

A new `research_request` pauses `cross`: run `research`, then continue.
A round with an unanswered `question` addressed to a **present** seat
does not close. `pending` must be empty of such questions before round
N+1 receives any entry.

### 5. converge

Only after two distinct `cross` rounds exist on the floor. Proposals on
the table are the positions still held. Each present seat posts `support`
or `objection` with a reason. An `objection` must be answered by a seat
(`answers` that `seq`) before the proposal can be recorded as consensus.

### 6. close

`floor.py close --outcome consensus|consensus_with_dissent|no_convergence`
writes `record.md` and a host `record` entry. The outcome is derived from
the seats, by one function shared with `verify`. `close` refuses
(`outcome_mismatch`, naming both) when `--outcome` contradicts that
derivation, before writing anything:

- every present seat `support`s, no unanswered `objection` → `consensus`
- support plus named, answered objections that were not conceded →
  `consensus_with_dissent` (dissenters named)
- otherwise → `no_convergence` + `escalated_to_ratifier`

The host does not post `decision`. A seat may. A `decision` must cite
seat entries by `seq`. Under `no_convergence` there is no chosen option.
`chosen` is never taken from a `support` body's first line; without a
seat `decision` entry the record says so. The candidate-solutions table
is built only from `proposal` entries.

A second `close` is refused. `reclose --reason … --outcome …` supersedes
a defective close on the record (protocol entry + new `record` entry;
`record.md` rewritten; nothing deleted) and runs the same refusal.

If close is blocked because a seat really returned after a named absence but
the floor still calls the post-return speech `fabricated_seat`, the lawful
resolution is to append the missing `seat_rejoin` (with the true effective
seq and named authorizer) and then run `verify`/`close` again. Do not close
over a red verify, do not invent a successor floor to escape the append-only
record, and do not rewrite the absence.

## The round brief (invariant 1)

`round-brief --dir D --round N` is a **pure function of `floor.jsonl`**:
every line whose `round` is strictly less than N, in file order, verbatim.
It takes no seat id. It does not filter by `author`. Two seats asking for
round N receive byte-for-byte the same brief.

That is the whole of "discussão real". A brief that omits a dissent, a
research result, or another seat's position is isolated deliberation.

## Pending

`pending --dir D` lists:

- unanswered `question`s (no later entry `answers` that `seq`) whose
  `addressed_to` includes a seat present at end-of-floor and already present
  at the question's seq (a valid rejoin can restore that end-of-floor
  presence)
- open `research_request`s (no later `research_result` that `answers`
  that `seq`)

The host runs this before opening the next round and before `close`.

## Worked example

Topic: "pause 18 — four readers, one producer". Seats: `architecture-council`
(council), `lucens` (individual). Facts pack is the artifact excerpts.

**Round 0 convene.** Host posts `facts` (the excerpts, no recommendation),
`agenda` ("the host holds no position"), `convene` (the two-seat roster).

**Round 1 open.** Architecture posts a `position` (the write boundary does
not enforce shape) and a `question` addressed to Lucens (what did her
floor observe on the producer). Lucens posts a `position` (the producer
is an LLM whose shape varies) and a `research_request` (which readers
accept `item` vs `correction`, with commits).

**Research.** Host executes the request, posts `research_result` with
`requested_by: lucens` and `answers: [<request seq>]`. Architecture sees
it on the next brief; Lucens sees it too.

**Round 2 cross.** Each seat gets the full floor through round 1. Lucens
answers the question (`answers: [<question seq>]`). Architecture responds
to Lucens's position, then `refine`s. Lucens `hold`s with a reason.

**Round 3 cross.** Same, with the round-2 floor included. Architecture
`concede`s the producer-variation claim. Lucens `refine`s the proposed
fix (enforce shape at write).

**Converge.** Architecture `support`s "enforce shape at the write
boundary". Lucens `support`s the same.

**Close.** `outcome=consensus`. `record.md` names the chosen solution,
cites the supporting `seq`s, and does not invent a host ranking.

A third seat that never spoke would have been a `seat_absent` with a
named reason — not a paragraph "they would have agreed".

## Delivery to a seat behind her door (inline budget)

`round-brief` prints its measured size on stderr every time
(`brief_bytes=N inline_budget_bytes=B`) and takes `--inline-budget-bytes`
(default 166000). A brief above the budget is **refused by name**, exit 2:
`brief_exceeds_inline_budget {"bytes": N, "budget": B}` — never truncated,
never summarised.

Delivery rule for a seat reached through her door:

- the brief goes **INLINE** in the request;
- a file handed to her must be at most the tool-result cap
  (`LUCENS_TOOL_RESULT_MAX_CHARS` = 6 000 chars: a longer file is read in
  6 000-char fragments, never accumulated); anything larger goes inline;
- above the inline budget the host **splits by round**: it sends the delta
  since that seat's last brief, the previous brief acknowledged by its `seq`,
  and records a host `protocol` entry naming the split (as floor
  20261001T172859Z-b seq 66 did);
- the host records the bytes sent and answered/void per round; the size of the
  round-3 brief is the first sample.

Measured sizes (2026-10-01): 19, 86, 100 and 161 KB inline answered; a 210 KB
file void; 258 KB inline silent.
