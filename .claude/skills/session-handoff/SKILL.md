---
name: session-handoff
description: The RiseGen session-handoff protocol — invoke via /session-handoff in ANY repo session when the user wants to end, pause, or transfer work, or when sdd-session-scope hits a slice boundary with requesting_session none. Updates the memory-bank topic, commits traceably, writes a recoverable delta in holding-central-ai-assets/session-handoffs/, and opens the next session as a new tab in the same Ptyxis. Never another terminal.
---

# Session Handoff — transfer work between agents without losing anything

This skill operationalizes the transfer of work between sessions/agents. It builds
on the **memory-bank skill** (the structural convention) — read that skill for
structure/status/closure rules; this one is the ACTION protocol.

## Session lifecycle duties (what every session owes)

- **Session start (receiving side):** read `memory-bank/INDEX.md`, open ONLY the
  relevant topic folder, and honor its "Continuation prompt". Verify claimed state
  with commands (git log, build, curl) — a handoff's claims are leads, not facts.
- **Each turn (during work):** when a decision is made or something important is
  learned, it must end up written in the topic before the session ends — decisions
  die in scrollback otherwise. Heavy artifacts (plans, ADRs) go to their proper
  layer (`docs/plans/`, `docs/decisions/`), with the topic pointing at them.
- **Session end:** run this protocol (steps below) even if no explicit handoff was
  requested — an updated topic IS the handoff.

## The /session-handoff protocol (execute in order)

1. **Identify the topic.** The current work's memory-bank topic; create one
   (per the memory-bank skill) if the work has none.
2. **Rewrite the topic.** `activeContext.md` (current focus · decisions with WHY ·
   open items · ending with a fresh "Continuation prompt") and `progress.md`
   (Delivered WITH EVIDENCE — commits, URLs, test counts · Pending · Known bugs ·
   History). Update the INDEX row/status. Apply the closure rule honestly — do not
   mark `done` with open pendings.
3. **Sweep the session for unrecorded state.** Live processes and their ports,
   running tunnels, open PRs, uncommitted worktrees, background jobs, credentials
   locations — anything the next agent would trip over. Record them in
   activeContext.
4. **Persist EVERYTHING remotely — NON-NEGOTIABLE gate.** No work may exist only on
   the local machine when the prompt is emitted; the receiving session can only see
   what is on the remote. Commit traceably:
   ```
   <type>(<scope>): <short description>

   Session: <session-id>
   Agent: <model-id>
   ```
   **Rules:**
   - Sweep **every repo touched this session** (and any git worktrees), not just one.
   - **Never merge without authorization.** But pushing to a **remote branch never
     needs merge authorization** — so if a merge/push-to-main is not authorized,
     **push to a remote branch anyway**. Stranding work locally is not an option.
   - **Verification gate (must pass before step 5):** for every repo,
     `git status --porcelain` → empty, and `git log --oneline @{u}..` → empty.
     If either is non-empty, the handoff is NOT done — go back and persist.
   - Name every branch that carries unmerged work in the handoff file so the
     next session can check them out.
5. **Write the recoverable delta and push it.** In the clone of
   `marcvlima/holding-central-ai-assets`, add
   `session-handoffs/<UTC>-<session-id>.md` and push that commit (a remote
   branch if main is not authorized). The file is the only object a later
   session needs. Recover it with `git show <sha>:session-handoffs/<file>`.
   Body, and nothing else:

   ```
   framework: speckit | bmad | other
   closed_slice: <phase, task range, or BMAD goal>
   requesting_session: <id | none>
   product_repo: <path or github repo>
   branch: <branch>
   sha: <product sha>
   plan_path: <tasks.md or story-plan path>
   next_slice: <id>
   mission: <one sentence>
   tab_title: <next slice id and why this session stopped>
   ```

   Then a fenced `diff` of the slice ledger: tasks or goals closed in this
   session versus the next slice still open. The product memory-bank stays
   the topic log. It is not this file.
6. **Open the next tab in this terminal.** Only when `requesting_session` is
   the literal `none`. A session id returns the remainder to that parent and
   does not open a tab. A missing `requesting_session` is not `none`: stop
   and do not open a tab.
   Run the script of this skill. Do not build the terminal call or the
   assistant command by hand:

   ```bash
   python3 <this skill>/scripts/open_tab.py --assistant <devin|claude|gen|grok|agy|opencode> \
     --cwd <product repo> --title "<tab_title>" --prompt-file <file with the first prompt>
   ```

   `--assistant` is the assistant running this session. The first prompt names
   the handoff path. The script finds the Ptyxis window, starts the assistant
   in one new tab and waits for its new process.
   Report the tab as opened only when the script prints
   `"status": "tab_opened"`, and quote its `pid`. Processes that were already
   running prove nothing. On `tab_not_opened`, keep the pushed file, report
   the `reason`, and do not improvise another way to open it. Never
   `gen sessions resume`, `ptyxis --tab`, or `ptyxis -x`.

## Quality bar

A handoff is good when the receiving agent needs **zero questions** to start and
**zero rediscovery** of anything this session already knew. If the receiving agent
would have to re-derive a decision, the handoff failed — go back to step 2.

**And it is not a handoff at all if the work is not on the remote.** The receiving
session sees only what was pushed, including `session-handoffs/<file>` in
holding-central-ai-assets. Step 4's verification gate
(`git status --porcelain` and `git log @{u}..` empty in every repo) plus the
pushed handoff file is what makes the handoff true.
