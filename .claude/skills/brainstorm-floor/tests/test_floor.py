"""One test per brainstorm-floor invariant. Standard library only.

These tests must go red if the invariant is removed from scripts/floor.py.
"""
from __future__ import annotations

import inspect
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
SCRIPTS = PKG / "scripts"
sys.path.insert(0, str(SCRIPTS))

import floor  # noqa: E402


def _run(argv, stdin_text=None):
    out, err = io.StringIO(), io.StringIO()
    code = floor.main(list(argv), stdout=out, stderr=err)
    return code, out.getvalue(), err.getvalue()


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class FloorSession:
    """Tiny driver around floor.main for building sessions in a temp dir."""

    def __init__(self, tmp: str, seats=None, topic="pause-18-shape", facts=None):
        self.dir = Path(tmp) / "session"
        self.bodies = Path(tmp) / "bodies"
        self.bodies.mkdir()
        self.seats = seats or [
            "architecture-council:council",
            "lucens:individual",
        ]
        facts_text = facts or (
            "- fact (verbatim from the artifact): verify failed at 14:12Z "
            "with key correction; process_fix passed at 06:32Z with key item\n"
            "- step / node / actor: verify / process_fix / subject\n"
            "- first seen / recurrences (family): pause 18 / shape-drift\n"
        )
        facts_path = _write(Path(tmp) / "facts.md", facts_text)
        code, out, err = _run(
            [
                "open",
                "--dir",
                str(self.dir),
                "--topic",
                topic,
                "--facts",
                str(facts_path),
            ]
            + sum((["--seat", s] for s in self.seats), [])
        )
        if code != 0:
            raise AssertionError(f"open failed: {err or out}")

    def post(
        self,
        author,
        typ,
        round_n,
        body,
        phase=None,
        addressed_to=None,
        answers=None,
        requested_by=None,
        refs=None,
        job_record=None,
    ):
        body_file = _write(
            self.bodies / f"{author}-{typ}-{round_n}-{os.urandom(4).hex()}.md",
            body,
        )
        argv = [
            "post",
            "--dir",
            str(self.dir),
            "--author",
            author,
            "--type",
            typ,
            "--round",
            str(round_n),
            "--body-file",
            str(body_file),
        ]
        if phase:
            argv += ["--phase", phase]
        for a in addressed_to or []:
            argv += ["--addressed-to", a]
        for a in answers or []:
            argv += ["--answers", str(a)]
        for a in refs or []:
            argv += ["--refs", str(a)]
        if requested_by:
            argv += ["--requested-by", requested_by]
        if job_record is not None:
            if isinstance(job_record, (str, Path)):
                argv += ["--job-record", str(job_record)]
            else:
                jr = _write(
                    self.bodies / f"job-{os.urandom(4).hex()}.json",
                    json.dumps(job_record),
                )
                argv += ["--job-record", str(jr)]
        return _run(argv)

    def brief(self, round_n):
        return _run(["round-brief", "--dir", str(self.dir), "--round", str(round_n)])

    def pending(self):
        return _run(["pending", "--dir", str(self.dir)])

    def verify(self):
        return _run(["verify", "--dir", str(self.dir)])

    def close(self, outcome):
        return _run(["close", "--dir", str(self.dir), "--outcome", outcome])

    def reclose(self, outcome, reason):
        return _run(
            [
                "reclose",
                "--dir",
                str(self.dir),
                "--outcome",
                outcome,
                "--reason",
                reason,
            ]
        )

    def entries(self):
        return floor.load_entries(self.dir)

    def floor_text(self):
        return floor.load_floor_text(self.dir)

    def append_raw(self, **fields):
        """Bypass post() — used to plant a violation for verify()."""
        entries = self.entries()
        last = entries[-1] if entries else {
            "seq": 0, "round": 0, "phase": "convene", "ts": "2026-01-01T00:00:00Z"
        }
        entry = {
            "seq": int(fields.get("seq", last["seq"] + 1)),
            "ts": fields.get("ts", "2026-01-01T00:00:01Z"),
            "round": int(fields.get("round", last["round"])),
            "phase": fields.get("phase", last["phase"]),
            "author": fields.get("author", "host"),
            "author_kind": fields.get("author_kind", "host"),
            "type": fields.get("type", "protocol"),
            "body": fields.get("body", ""),
            "addressed_to": fields.get("addressed_to", []),
            "answers": fields.get("answers", []),
            "requested_by": fields.get("requested_by", ""),
            "refs": fields.get("refs", []),
        }
        floor.append_entry(self.dir, entry)
        return entry


def legal_through_cross(sess: FloorSession) -> None:
    """Drive a two-seat floor through two cross rounds, without converge."""
    a, b = "architecture-council", "lucens"
    sess.post(a, "position", 1, "The write boundary does not enforce shape.", phase="open")
    q = sess.post(
        a, "question", 1, "What did the producer actually emit at 06:32Z?",
        phase="open", addressed_to=[b],
    )
    assert q[0] == 0, q
    req = sess.post(
        b, "research_request", 1, "Which readers accept key=item vs key=correction, with commits.",
        phase="open",
    )
    assert req[0] == 0, req
    sess.post(b, "position", 1, "The producer is an LLM whose shape varies.", phase="open")
    entries = sess.entries()
    qseq = [e["seq"] for e in entries if e["type"] == "question"][0]
    rseq = [e["seq"] for e in entries if e["type"] == "research_request"][0]
    ans = sess.post(
        b, "position", 1, "At 06:32Z the producer emitted key=item.",
        phase="open", answers=[qseq],
    )
    assert ans[0] == 0, ans
    rr = sess.post(
        "host", "research_result", 1,
        "Readers: process_fix accepted item at abc123; verify accepted correction at def456.",
        phase="research", answers=[rseq], requested_by=b,
    )
    assert rr[0] == 0, rr
    c1 = sess.post(a, "refine", 2, "Agree the producer varies; still the writer must gate.", phase="cross")
    assert c1[0] == 0, c1
    c1b = sess.post(b, "hold", 2, "Hold: readers must be updated in the same change.", phase="cross")
    assert c1b[0] == 0, c1b
    c2 = sess.post(a, "concede", 3, "Concede: the readers must move with the writer.", phase="cross")
    assert c2[0] == 0, c2
    c2b = sess.post(b, "refine", 3, "Refine: enforce shape at write AND update the four readers.", phase="cross")
    assert c2b[0] == 0, c2b


def legal_through_converge(sess: FloorSession, *, dissent=False, no_converge=False):
    """Drive a two-seat floor through two cross rounds into converge."""
    a, b = "architecture-council", "lucens"
    legal_through_cross(sess)
    if no_converge:
        s = sess.post(a, "support", 4, "Enforce shape at the write boundary.", phase="converge")
        assert s[0] == 0, s
        o = sess.post(
            b,
            "objection",
            4,
            "Writer-only gate leaves the readers diverged.",
            phase="converge",
        )
        assert o[0] == 0, o
        # leave the objection hanging: that is no_convergence, not
        # consensus_with_dissent (answered objections that were not conceded).
        return
    if dissent:
        s = sess.post(a, "support", 4, "Enforce shape at the write boundary.", phase="converge")
        assert s[0] == 0, s
        o = sess.post(
            b,
            "objection",
            4,
            "Must update readers in the same change.",
            phase="converge",
        )
        assert o[0] == 0, o
        obj_seq = [e["seq"] for e in sess.entries() if e["type"] == "objection"][-1]
        # architecture answers the objection; lucens does not concede
        a2 = sess.post(
            a,
            "refine",
            4,
            "Accept: writer + readers in one change.",
            phase="converge",
            answers=[obj_seq],
        )
        assert a2[0] == 0, a2
        s2 = sess.post(
            b,
            "support",
            4,
            "Enforce shape at write AND update the four readers.",
            phase="converge",
        )
        assert s2[0] == 0, s2
        return
    s = sess.post(a, "support", 4, "Enforce shape at the write boundary.", phase="converge")
    assert s[0] == 0, s
    s2 = sess.post(
        b, "support", 4, "Enforce shape at write AND update the four readers.", phase="converge"
    )
    assert s2[0] == 0, s2


class TestInvariant1NoIsolatedDeliberation(unittest.TestCase):
    """Every seat's round-N brief is the complete floor through N-1, verbatim."""

    def test_invariant_1_no_isolated_deliberation(self):
        sig = inspect.signature(floor.round_brief)
        self.assertNotIn("seat", sig.parameters)
        self.assertNotIn("author", sig.parameters)
        src = inspect.getsource(floor.round_brief)
        self.assertNotIn('["author"]', src)
        self.assertNotIn("['author']", src)
        self.assertIn("verbatim", floor.round_brief.__doc__ or "")

        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            sess.post("architecture-council", "position", 1, "A-only claim", phase="open")
            sess.post("lucens", "position", 1, "L-only claim", phase="open")
            text = sess.floor_text()
            lines = floor.round_brief(text, 2)
            self.assertGreaterEqual(len(lines), 5)  # 3 convene + 2 positions
            authors = {json.loads(line)["author"] for line in lines}
            self.assertIn("host", authors)
            self.assertIn("architecture-council", authors)
            self.assertIn("lucens", authors)
            bodies = "\n".join(json.loads(line)["body"] for line in lines)
            self.assertIn("A-only claim", bodies)
            self.assertIn("L-only claim", bodies)
            # CLI has no --seat and two callers get the same bytes
            code, out, err = sess.brief(2)
            self.assertEqual(code, 0, err)
            self.assertEqual(out, "\n".join(lines) + "\n")
            brief_help = inspect.getsource(floor.cmd_round_brief)
            self.assertNotIn("seat", brief_help)
            self.assertIn("round-brief", inspect.getsource(floor.build_parser))


class TestInlineBudget(unittest.TestCase):
    """P-G9a: a brief above the inline budget is refused by name, never cut."""

    def _sess(self, tmp):
        sess = FloorSession(tmp)
        return sess

    def test_under_budget_passes_and_prints_the_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = self._sess(tmp)
            code, out, err = sess.brief(2)
            self.assertEqual(code, 0, err)
            self.assertIn("brief_bytes=", err)
            self.assertIn("inline_budget_bytes=166000", err)
            self.assertNotIn("brief_exceeds_inline_budget", err)

    def test_over_budget_exits_2_with_the_named_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = self._sess(tmp)
            code, out, err = _run(
                ["round-brief", "--dir", str(sess.dir), "--round", "2",
                 "--inline-budget-bytes", "10"]
            )
            self.assertEqual(code, 2)
            self.assertEqual(out, "")
            self.assertIn("brief_exceeds_inline_budget", err)
            self.assertIn('"budget": 10', err)
            self.assertIn("brief_bytes=", err)

    def test_default_budget_is_166000(self):
        self.assertEqual(floor.DEFAULT_INLINE_BUDGET_BYTES, 166000)


class TestInvariant2EverythingShared(unittest.TestCase):
    def test_invariant_2_everything_is_shared(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            sess.post("architecture-council", "position", 1, "shared A", phase="open")
            sess.post("lucens", "position", 1, "shared L", phase="open")
            # a later-round entry whose seq is after, but a planted earlier-round
            # entry after a later round is unshared
            sess.append_raw(
                author="lucens",
                author_kind="individual",
                type="position",
                round=0,  # lands after round 1 already opened
                phase="open",
                body="late secret",
            )
            code, out, err = sess.verify()
            self.assertEqual(code, 1)
            self.assertIn(floor.V_UNSHARED, out + err)
            # a well-ordered floor has consecutive seq and no side channel
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            sess.post("architecture-council", "position", 1, "A", phase="open")
            seqs = [e["seq"] for e in sess.entries()]
            self.assertEqual(seqs, list(range(1, len(seqs) + 1)))
            code, out, err = sess.verify()
            self.assertEqual(code, 0, out + err)


class TestInvariant3UnansweredQuestion(unittest.TestCase):
    def test_invariant_3_unanswered_question_blocks_the_next_round(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            sess.post("architecture-council", "position", 1, "A", phase="open")
            q = sess.post(
                "architecture-council",
                "question",
                1,
                "Lucens, what did you see?",
                phase="open",
                addressed_to=["lucens"],
            )
            self.assertEqual(q[0], 0, q)
            # A question asked in round 1 is answered in round 2 (protocol.md, worked
            # example) — so round 2 OPENS with it still unanswered …
            code, out, err = sess.post(
                "architecture-council", "refine", 2, "moving on", phase="cross"
            )
            self.assertEqual(code, 0, out + err)
            # … and round 3 may NOT open while lucens (present) has not answered it.
            code, out, err = sess.post(
                "architecture-council", "refine", 3, "still moving", phase="cross"
            )
            self.assertEqual(code, 1)
            self.assertIn(floor.V_UNANSWERED_Q, out + err)
            # answering in round 2 lets round 3 open
            qseq = [e["seq"] for e in sess.entries() if e["type"] == "question"][0]
            ans = sess.post(
                "lucens",
                "concede",
                2,
                "I saw key=item.",
                phase="cross",
                answers=[qseq],
            )
            self.assertEqual(ans[0], 0, ans)
            code, out, err = sess.post(
                "architecture-council", "refine", 3, "ack", phase="cross"
            )
            self.assertEqual(code, 0, out + err)


class TestClaimedReadAgainstJobRecord(unittest.TestCase):
    """A2: a first-person completed-read claim is checked against the seat's
    own A2A task record. The entry is never refused or rewritten; the host
    script auto-appends a protocol fact, and for lucens a seat_absent using
    the existing contract name lucens_floor_silent.
    """

    CLAIM_BODY = "I have read X in its entirety"

    def test_empty_tool_calls_emits_protocol_and_lucens_absent(self):
        self.assertEqual(
            floor.LUCENS_ABSENCES,
            frozenset(
                {
                    "lucens_unreachable",
                    "lucens_unauthorized",
                    "lucens_busy",
                    "lucens_floor_silent",
                    "lucens_wait_exhausted",
                }
            ),
        )
        self.assertNotIn(floor.CLAIMED_READ_UNCONFIRMED, floor.LUCENS_ABSENCES)
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            before = [e["seq"] for e in sess.entries()]
            code, out, err = sess.post(
                "lucens",
                "position",
                1,
                self.CLAIM_BODY,
                phase="open",
                job_record={"result": {"tool_calls": []}},
            )
            self.assertEqual(code, 0, out + err)
            entries = sess.entries()
            posted = [
                e
                for e in entries
                if e["seq"] not in before and e["author"] == "lucens"
            ]
            self.assertEqual(len(posted), 1, posted)
            self.assertEqual(posted[0]["body"], self.CLAIM_BODY)
            self.assertEqual(posted[0]["type"], "position")
            seq = posted[0]["seq"]
            protocols = [
                e
                for e in entries
                if e["type"] == "protocol"
                and floor.CLAIMED_READ_UNCONFIRMED in (e.get("body") or "")
            ]
            self.assertEqual(len(protocols), 1, protocols)
            self.assertIn(f"seq={seq}", protocols[0]["body"])
            self.assertEqual(protocols[0]["author"], "host")
            absents = [e for e in entries if e["type"] == "seat_absent"]
            self.assertEqual(len(absents), 1, absents)
            self.assertEqual(absents[0]["addressed_to"], ["lucens"])
            self.assertIn("lucens_floor_silent", absents[0]["body"])
            self.assertEqual(absents[0]["author"], "host")

    def test_matching_read_file_call_emits_nothing_extra(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            before_n = len(sess.entries())
            code, out, err = sess.post(
                "lucens",
                "position",
                1,
                self.CLAIM_BODY,
                phase="open",
                job_record={
                    "result": {
                        "tool_calls": [
                            {
                                "tool": "read_file",
                                "arguments": {"path": "X"},
                            }
                        ]
                    }
                },
            )
            self.assertEqual(code, 0, out + err)
            entries = sess.entries()
            added = entries[before_n:]
            self.assertEqual(len(added), 1, added)
            self.assertEqual(added[0]["author"], "lucens")
            self.assertEqual(added[0]["body"], self.CLAIM_BODY)
            self.assertFalse(
                any(e["type"] == "protocol" for e in added)
            )
            self.assertFalse(
                any(e["type"] == "seat_absent" for e in added)
            )


class TestInvariant4ResearchSeatInitiatedOnly(unittest.TestCase):
    def test_invariant_4_research_is_seat_initiated_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            code, out, err = sess.post(
                "host",
                "research_request",
                1,
                "host looks up SOTA to help",
                phase="open",
            )
            self.assertEqual(code, 1)
            self.assertIn(floor.V_HOST_RESEARCH, out + err)

            planted = sess.append_raw(
                author="host",
                author_kind="host",
                type="research_request",
                round=1,
                phase="open",
                body="sneaked host request",
            )
            code, out, err = sess.verify()
            self.assertEqual(code, 1)
            self.assertIn(floor.V_HOST_RESEARCH, out + err)
            self.assertIn(str(planted["seq"]), out + err)

        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            sess.post(
                "lucens",
                "research_request",
                1,
                "Which readers accept item?",
                phase="open",
            )
            rseq = [e["seq"] for e in sess.entries() if e["type"] == "research_request"][0]
            code, out, err = sess.post(
                "host",
                "research_result",
                1,
                "a result with no asker",
                phase="research",
                answers=[rseq],
            )
            self.assertEqual(code, 1)
            self.assertIn(floor.V_RESULT_NO_REQUESTER, out + err)

            code, out, err = sess.post(
                "host",
                "research_result",
                1,
                "a result attributed to the host",
                phase="research",
                answers=[rseq],
                requested_by="host",
            )
            self.assertEqual(code, 1)
            self.assertIn(floor.V_RESULT_NOT_SEAT, out + err)

            code, out, err = sess.post(
                "host",
                "research_result",
                1,
                "Readers: process_fix at abc123.",
                phase="research",
                answers=[rseq],
                requested_by="lucens",
            )
            self.assertEqual(code, 0, out + err)
            result = [e for e in sess.entries() if e["type"] == "research_result"][-1]
            self.assertEqual(result["requested_by"], "lucens")
            self.assertEqual(result["answers"], [rseq])


class TestInvariant5HostClosedVerbSet(unittest.TestCase):
    def test_invariant_5_host_is_fenced_by_a_closed_verb_set(self):
        self.assertEqual(
            floor.HOST_VERBS,
            frozenset(
                {
                    "facts",
                    "agenda",
                    "convene",
                    "relay",
                    "research_result",
                    "protocol",
                    "record",
                }
            ),
        )
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            for typ in ("position", "support", "objection", "decision"):
                code, out, err = sess.post(
                    "host", typ, 1, f"host {typ}", phase="open"
                )
                self.assertEqual(code, 1, typ)
                blob = out + err
                self.assertTrue(
                    floor.V_HOST_VERB in blob or floor.V_HOST_DECISION in blob,
                    blob,
                )
            # allowed host verbs still pass
            code, out, err = sess.post(
                "host", "protocol", 1, "round 1 is open", phase="open"
            )
            self.assertEqual(code, 0, out + err)
            code, out, err = sess.post(
                "host", "relay", 1, "brief is the floor", phase="open"
            )
            self.assertEqual(code, 0, out + err)
            # verify names a planted host position
            planted = sess.append_raw(
                author="host",
                author_kind="host",
                type="position",
                round=1,
                phase="open",
                body="host takes a side",
            )
            code, out, err = sess.verify()
            self.assertEqual(code, 1)
            self.assertIn(floor.V_HOST_VERB, out + err)
            self.assertIn("position", out + err)
            self.assertIn(str(planted["seq"]), out + err)


class TestInvariant6HostMayNotAuthorADecision(unittest.TestCase):
    def test_invariant_6_host_may_not_author_a_decision(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            code, out, err = sess.post(
                "host", "decision", 1, "we go with option 2", phase="close"
            )
            self.assertEqual(code, 1)
            blob = out + err
            self.assertIn(floor.V_HOST_DECISION, blob)

        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            legal_through_converge(sess, no_converge=True)
            code, out, err = sess.close("no_convergence")
            self.assertEqual(code, 0, out + err)
            record = (sess.dir / "record.md").read_text(encoding="utf-8")
            self.assertIn("no_convergence", record)
            self.assertIn("escalated_to_ratifier: yes", record)
            self.assertIn("- chosen: none", record)
            rec_entry = [e for e in sess.entries() if e["type"] == "record"][-1]
            self.assertEqual(rec_entry["author"], "host")
            self.assertIn("no_convergence", rec_entry["body"])
            self.assertIn("escalated_to_ratifier", rec_entry["body"])
            self.assertFalse(
                any(e["type"] == "decision" for e in sess.entries())
            )
            code, out, err = sess.verify()
            self.assertEqual(code, 0, out + err)

        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            legal_through_converge(sess, no_converge=True)
            sess.close("no_convergence")
            # plant a host decision on a no_convergence floor
            sess.append_raw(
                author="host",
                author_kind="host",
                type="decision",
                round=4,
                phase="close",
                body="host picks option 2 anyway",
                refs=[1],
            )
            # session.json still says closed / no_convergence
            code, out, err = sess.verify()
            self.assertEqual(code, 1)
            blob = out + err
            # The dedicated guard must be the one that names it. A disjunction here
            # passed while that guard was disabled, because the host verb fence caught
            # the same entry under a different name (review, 2026-09-12).
            self.assertIn(floor.V_HOST_DECISION, blob)

        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            legal_through_converge(sess)
            # a seat decision must cite seat seqs
            code, out, err = sess.post(
                "architecture-council",
                "decision",
                4,
                "we choose the write-boundary gate",
                phase="close",
            )
            self.assertEqual(code, 1)
            self.assertIn(floor.V_DECISION_NO_CITES, out + err)
            support_seq = [e["seq"] for e in sess.entries() if e["type"] == "support"][0]
            code, out, err = sess.post(
                "architecture-council",
                "decision",
                4,
                "we choose the write-boundary gate",
                phase="close",
                refs=[support_seq],
            )
            self.assertEqual(code, 0, out + err)


class TestInvariant7MinimumTwoCrossRounds(unittest.TestCase):
    def test_invariant_7_minimum_two_cross_rounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            sess.post("architecture-council", "position", 1, "A", phase="open")
            sess.post("lucens", "position", 1, "L", phase="open")
            sess.post("architecture-council", "hold", 2, "hold A", phase="cross")
            sess.post("lucens", "hold", 2, "hold L", phase="cross")
            # only one distinct cross round
            code, out, err = sess.post(
                "architecture-council",
                "support",
                3,
                "option 1",
                phase="converge",
            )
            self.assertEqual(code, 1)
            self.assertIn(floor.V_INSUFFICIENT_CROSS, out + err)
            # a second cross round unlocks converge
            sess.post("architecture-council", "refine", 3, "refine A", phase="cross")
            sess.post("lucens", "refine", 3, "refine L", phase="cross")
            code, out, err = sess.post(
                "architecture-council",
                "support",
                4,
                "option 1",
                phase="converge",
            )
            self.assertEqual(code, 0, out + err)


class TestInvariant8AbsentSeatNamedNeverFabricated(unittest.TestCase):
    def test_invariant_8_absent_seat_is_named_never_fabricated(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            code, out, err = sess.post(
                "host",
                "seat_absent",
                1,
                "she was slow so we wrote her part",
                phase="open",
                addressed_to=["lucens"],
            )
            self.assertEqual(code, 1)
            self.assertIn(floor.V_LUCENS_ABSENCE, out + err)

            code, out, err = sess.post(
                "host",
                "seat_absent",
                1,
                "timeout",
                phase="open",
                addressed_to=["lucens"],
            )
            self.assertEqual(code, 1)
            self.assertIn(floor.V_LUCENS_ABSENCE, out + err)

            code, out, err = sess.post(
                "host",
                "seat_absent",
                1,
                "lucens_busy",
                phase="open",
                addressed_to=["lucens"],
            )
            self.assertEqual(code, 0, out + err)

            # fabricating her voice after the named absence
            code, out, err = sess.post(
                "lucens",
                "position",
                1,
                "a contribution written on her behalf",
                phase="open",
            )
            # post() currently allows it (the host is recording); verify names it
            sess.append_raw(
                author="lucens",
                author_kind="individual",
                type="position",
                round=1,
                phase="open",
                body="fabricated lucens",
            ) if code == 0 else None
            if code != 0:
                sess.append_raw(
                    author="lucens",
                    author_kind="individual",
                    type="position",
                    round=1,
                    phase="open",
                    body="fabricated lucens",
                )
            code, out, err = sess.verify()
            self.assertEqual(code, 1)
            self.assertIn(floor.V_FABRICATED, out + err)

        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            code, out, err = sess.post(
                "host", "seat_absent", 1, "lucens_unreachable", phase="open"
            )
            self.assertEqual(code, 1)
            self.assertIn(floor.V_UNNAMED_ABSENCE, out + err)


class TestSeatRejoin(unittest.TestCase):
    """A real, authorized return is visible on the append-only floor.

    The absence remains true of its moment. A valid rejoin covers speech
    only from ``effective_from_seq`` forward; it never retroactively authorizes
    speech before that seq.
    """

    def _plant_absence(self, sess: FloorSession, seq=4):
        return sess.append_raw(
            seq=seq,
            author="host",
            author_kind="host",
            type="seat_absent",
            round=1,
            phase="open",
            body="lucens_busy",
            addressed_to=["lucens"],
        )

    def _plant_rejoin(self, sess: FloorSession, body: str, seq=5):
        return sess.append_raw(
            seq=seq,
            author="host",
            author_kind="host",
            type="seat_rejoin",
            round=1,
            phase="open",
            body=body,
            addressed_to=["lucens"],
        )

    def test_posting_requires_address_effective_from_seq_and_authorized_by(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            code, out, err = sess.post(
                "host",
                "seat_rejoin",
                1,
                "effective_from_seq: 5 authorized_by: founder",
                phase="open",
            )
            self.assertEqual(code, 1)
            self.assertIn(floor.V_UNNAMED_ABSENCE, out + err)

            code, out, err = sess.post(
                "host",
                "seat_rejoin",
                1,
                "authorized_by: founder",
                phase="open",
                addressed_to=["lucens"],
            )
            self.assertEqual(code, 1)
            self.assertIn(floor.V_REJOIN_NO_EFFECTIVE, out + err)

            code, out, err = sess.post(
                "host",
                "seat_rejoin",
                1,
                "effective_from_seq: 5",
                phase="open",
                addressed_to=["lucens"],
            )
            self.assertEqual(code, 1)
            self.assertIn(floor.V_REJOIN_NO_AUTH, out + err)

    def test_verify_names_rejoin_missing_authorized_by(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            self._plant_absence(sess)
            self._plant_rejoin(sess, "effective_from_seq: 5")
            code, out, err = sess.verify()
            self.assertEqual(code, 1)
            self.assertIn(floor.V_REJOIN_NO_AUTH, out + err)

    def test_verify_names_rejoin_missing_effective_from_seq(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            self._plant_absence(sess)
            self._plant_rejoin(sess, "authorized_by: founder")
            code, out, err = sess.verify()
            self.assertEqual(code, 1)
            self.assertIn(floor.V_REJOIN_NO_EFFECTIVE, out + err)

    def test_verify_names_rejoin_effective_before_absence(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            self._plant_absence(sess, seq=4)
            self._plant_rejoin(
                sess,
                "effective_from_seq: 4\nauthorized_by: founder",
            )
            code, out, err = sess.verify()
            self.assertEqual(code, 1)
            self.assertIn(floor.V_REJOIN_ORDER, out + err)

    def test_verify_names_rejoin_without_prior_absence(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            self._plant_rejoin(
                sess,
                "effective_from_seq: 5\nauthorized_by: founder",
                seq=4,
            )
            code, out, err = sess.verify()
            self.assertEqual(code, 1)
            self.assertIn(floor.V_REJOIN_NO_ABSENCE, out + err)

    def test_speech_after_absence_before_effective_seq_is_still_fabricated(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            code, out, err = sess.post(
                "host",
                "seat_absent",
                1,
                "lucens_busy",
                phase="open",
                addressed_to=["lucens"],
            )
            self.assertEqual(code, 0, out + err)
            code, out, err = sess.post(
                "lucens",
                "position",
                1,
                "speech before the authorized effective seq",
                phase="open",
            )
            self.assertEqual(code, 0, out + err)
            entries = sess.entries()
            absence_seq = [e for e in entries if e["type"] == "seat_absent"][0]["seq"]
            speech_seq = entries[-1]["seq"]
            rejoin_body = (
                f"effective_from_seq: {speech_seq + 1}\n"
                "authorized_by: founder"
            )
            code, out, err = sess.post(
                "host",
                "seat_rejoin",
                1,
                rejoin_body,
                phase="open",
                addressed_to=["lucens"],
            )
            self.assertEqual(code, 0, out + err)
            self.assertGreater(speech_seq, absence_seq)
            code, out, err = sess.verify()
            self.assertEqual(code, 1)
            blob = out + err
            self.assertIn(floor.V_FABRICATED, blob)
            self.assertIn(f"seq={speech_seq}", blob)

    def test_speech_at_or_after_effective_seq_is_covered_and_verify_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            code, out, err = sess.post(
                "host",
                "seat_absent",
                1,
                "lucens_busy",
                phase="open",
                addressed_to=["lucens"],
            )
            self.assertEqual(code, 0, out + err)
            next_seq = len(sess.entries()) + 1
            rejoin_body = (
                f"effective_from_seq: {next_seq + 1}\n"
                "authorized_by: founder"
            )
            code, out, err = sess.post(
                "host",
                "seat_rejoin",
                1,
                rejoin_body,
                phase="open",
                addressed_to=["lucens"],
            )
            self.assertEqual(code, 0, out + err)
            code, out, err = sess.post(
                "lucens",
                "position",
                1,
                "real speech at the authorized effective seq",
                phase="open",
            )
            self.assertEqual(code, 0, out + err)
            speech_seq = sess.entries()[-1]["seq"]
            self.assertEqual(speech_seq, next_seq + 1)
            code, out, err = sess.verify()
            self.assertEqual(code, 0, out + err)


class TestCliAndPending(unittest.TestCase):
    def test_pending_lists_questions_and_research(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            sess.post(
                "architecture-council",
                "question",
                1,
                "q to lucens",
                phase="open",
                addressed_to=["lucens"],
            )
            sess.post(
                "lucens",
                "research_request",
                1,
                "look up the readers",
                phase="open",
            )
            code, out, err = sess.pending()
            self.assertEqual(code, 0, err)
            payload = json.loads(out)
            self.assertEqual(len(payload["unanswered_questions"]), 1)
            self.assertEqual(len(payload["open_research"]), 1)
            self.assertEqual(payload["open_research"][0]["author"], "lucens")

    def test_read_json_round_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            sess.post("lucens", "position", 1, "hello", phase="open")
            code, out, err = _run(
                ["read", "--dir", str(sess.dir), "--round", "0", "--json"]
            )
            self.assertEqual(code, 0, err)
            data = json.loads(out)
            self.assertTrue(data)
            self.assertTrue(all(e["round"] == 0 for e in data))
            self.assertTrue(all(e["author"] == "host" for e in data))


class TestVoidProtocolAct(unittest.TestCase):
    """A host ``protocol`` act carrying ``void seq=<a>..<b>`` is honoured by
    the verifier: the round-order invariant and the outcome derivation ignore
    the voided entries; the entries stay in the append-only file, the seq
    continuity still counts them, and ``round-brief`` stays complete.

    Fixture shape mirrors floor 20261001T053844Z: a seat's round-4 converge
    (seqs 9-10) posted before another seat's round-3 manifestation (seq 11).
    """

    def _premature(self, sess):
        # the only supports on the floor are the premature pair, so the void
        # act removes every support until the seats re-issue.
        code, out, err = sess.post(
            "architecture-council", "support", 4, "premature support A", phase="converge"
        )
        self.assertEqual(code, 0, out + err)
        code, out, err = sess.post("lucens", "support", 4, "premature support L", phase="converge")
        self.assertEqual(code, 0, out + err)
        supports = [e["seq"] for e in sess.entries() if e["type"] == "support"][-2:]
        code, out, err = sess.post(
            "lucens", "refine", 3, "late round-3 manifestation", phase="cross"
        )
        self.assertEqual(code, 0, out + err)
        late = sess.entries()[-1]["seq"]
        return supports, late

    def test_a_premature_round_is_named_without_any_void_act(self):
        # RED baseline: pins the existing behaviour on the unchanged code.
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            legal_through_cross(sess)
            supports, late = self._premature(sess)
            code, out, err = sess.verify()
            self.assertEqual(code, 1)
            blob = out + err
            self.assertIn(floor.V_UNSHARED, blob)
            self.assertIn(f"seq={late} round=3", blob)

    def test_void_ranges_single_seq_form_and_past_act(self):
        # the act at seq 1 voids the earlier entry at seq 0 (single-seq form)
        entries = [
            {"seq": 0, "author": "x", "type": "y", "body": ""},
            {"seq": 1, "author": "host", "type": "protocol", "body": "void seq=0"},
        ]
        self.assertEqual(floor.void_ranges(entries), {0})
        # a single-seq act may not void itself or anything after it
        self.assertEqual(
            floor.void_ranges(
                [{"seq": 3, "author": "host", "type": "protocol", "body": "void seq=3..9"}]
            ),
            set(),
        )

    def test_b_host_void_act_covers_the_premature_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            legal_through_cross(sess)
            supports, late = self._premature(sess)
            a, b = min(supports), max(supports)
            body = "Protocol act (host): a sequencing error of the host.\n"
            body += f"The premature round-4 entries are void for the round order.\nvoid seq={a}..{b}\n"
            code, out, err = sess.post("host", "protocol", 4, body, phase="converge")
            self.assertEqual(code, 0, out + err)
            act = sess.entries()[-1]["seq"]

            entries = sess.entries()
            roster = floor.roster_of(sess.dir)
            voided = floor.void_ranges(entries)
            self.assertEqual(voided, {a, b})

            violations = floor.verify_entries(entries, roster)
            self.assertNotIn(
                floor.V_UNSHARED, {name for name, _ in violations}
            )
            # the raw derivation counts every support; the verifier and the
            # close gate honour the void act: with only the voided supports
            # remaining, consensus does not derive.
            derived = floor.derive_outcome(entries, roster)
            self.assertEqual(derived, "consensus")
            code, out, err = sess.close("consensus")
            self.assertEqual(code, 1)
            self.assertIn(floor.V_OUTCOME_MISMATCH, out + err)
            violations = floor.verify_entries(
                entries, roster, outcome="consensus", closed=False
            )
            self.assertIn(
                floor.V_OUTCOME_MISMATCH, {name for name, _ in violations}
            )

            # re-issue after the act: consensus derives again.
            code, out, err = sess.post(
                "architecture-council", "support", 4, "re-issued support A", phase="converge"
            )
            self.assertEqual(code, 0, out + err)
            code, out, err = sess.post(
                "lucens", "support", 4, "re-issued support L", phase="converge"
            )
            self.assertEqual(code, 0, out + err)
            entries = sess.entries()
            roster = floor.roster_of(sess.dir)
            violations = floor.verify_entries(
                entries, roster, outcome="consensus", closed=False
            )
            self.assertNotIn(
                floor.V_OUTCOME_MISMATCH, {name for name, _ in violations}
            )
            code, out, err = sess.verify()
            self.assertEqual(code, 0, out + err)

    def test_c_void_line_from_a_seat_or_wrong_type_is_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            legal_through_cross(sess)
            supports, late = self._premature(sess)
            a, b = min(supports), max(supports)
            code, out, err = sess.post(
                "lucens",
                "position",
                4,
                f"I void my own earlier words.\nvoid seq={a}..{b}\n",
                phase="converge",
            )
            self.assertEqual(code, 0, out + err)
            code, out, err = sess.post(
                "host", "facts", 4, f"not a protocol act\nvoid seq={a}..{b}\n", phase="converge"
            )
            self.assertEqual(code, 0, out + err)
            entries = sess.entries()
            self.assertEqual(floor.void_ranges(entries), set())
            violations = floor.verify_entries(entries, floor.roster_of(sess.dir))
            self.assertIn(floor.V_UNSHARED, {name for name, _ in violations})

    def test_d_void_range_may_not_name_the_act_or_a_later_seq(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            legal_through_cross(sess)
            supports, late = self._premature(sess)
            a, b = min(supports), max(supports)
            # the act lands at late + 1 and names everything from the premature
            # pair through itself and beyond; only what precedes the act
            # (a, b, late) is honoured. The violation stands because the live
            # seq after the act reopens round 3 — which is exactly why a seat
            # re-issues its manifestation AFTER the act, not around it.
            code, out, err = sess.post(
                "host", "protocol", 4, f"void seq={a}..{a + 5}", phase="converge"
            )
            self.assertEqual(code, 0, out + err)
            entries = sess.entries()
            act = entries[-1]["seq"]
            self.assertEqual(floor.void_ranges(entries), {a, b, late})
            self.assertNotIn(act, floor.void_ranges(entries))
            code, out, err = sess.post(
                "lucens", "refine", 3, "round 3 again after the act", phase="cross"
            )
            self.assertEqual(code, 0, out + err)
            again = sess.entries()[-1]["seq"]
            entries = sess.entries()
            violations = floor.verify_entries(entries, floor.roster_of(sess.dir))
            names = {name for name, _ in violations}
            self.assertIn(floor.V_UNSHARED, names)
            detail = next(d for n, d in violations if n == floor.V_UNSHARED)
            self.assertIn(f"seq={again}", detail)
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            legal_through_cross(sess)
            supports, late = self._premature(sess)
            a, b = min(supports), max(supports)
            # an act that names itself and everything after it honours nothing:
            # the premature pair is untouched and the violation stands. The
            # act lands at late + 1, so the range starts there.
            code, out, err = sess.post(
                "host", "protocol", 4, f"void seq={late + 1}..{late + 20}", phase="converge"
            )
            self.assertEqual(code, 0, out + err)
            entries = sess.entries()
            act = entries[-1]["seq"]
            self.assertEqual(floor.void_ranges(entries), set())
            self.assertNotIn(act, floor.void_ranges(entries))
            violations = floor.verify_entries(entries, floor.roster_of(sess.dir))
            self.assertIn(
                floor.V_UNSHARED, {name for name, _ in violations}
            )

    def test_e_round_brief_still_contains_voided_entries_verbatim(self):
        with tempfile.TemporaryDirectory() as tmp:
            sess = FloorSession(tmp)
            legal_through_cross(sess)
            supports, late = self._premature(sess)
            a, b = min(supports), max(supports)
            code, out, err = sess.post(
                "host", "protocol", 4, f"void seq={a}..{b}\n", phase="converge"
            )
            self.assertEqual(code, 0, out + err)
            entries = sess.entries()
            voided = floor.void_ranges(entries)
            self.assertIn(a, voided)
            self.assertIn(b, voided)
            bodies = {e["seq"]: (e.get("body") or "") for e in entries}
            code, out, err = sess.brief(5)
            self.assertEqual(code, 0, err)
            lines = [json.loads(l) for l in out.splitlines() if l.strip()]
            seqs = {e["seq"] for e in lines}
            self.assertIn(a, seqs)
            self.assertIn(b, seqs)
            for e in lines:
                self.assertEqual(e["body"], bodies[e["seq"]])


if __name__ == "__main__":
    unittest.main()
