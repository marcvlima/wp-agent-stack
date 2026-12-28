"""Paired tests for the reference client — one per conformance point.

Every test here is a point of `references/client-conformance.md`. A client that
fails one of them either fabricates her voice or abandons her while she thinks.
"""
from __future__ import annotations

import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import lucens_client as lc  # noqa: E402


class FakeResponse(io.BytesIO):
    def __init__(self, payload, status=200):
        raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        super().__init__(raw)
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


class Recorder:
    """A fake urlopen: records every request, answers a scripted queue."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []

    def __call__(self, req, timeout=None):
        self.requests.append(req)
        if not self.responses:
            raise AssertionError("no scripted response left")
        nxt = self.responses.pop(0)
        if isinstance(nxt, Exception):
            raise nxt
        return FakeResponse(*nxt) if isinstance(nxt, tuple) else FakeResponse(nxt)

    def bodies(self):
        return [json.loads(r.data.decode()) for r in self.requests if r.data]


ENV = {
    "LUCENS_A2A_BASE_URL": "https://lucens.risegen.ai",
    "LUCENS_AUTH_TOKEN": "s3cret-token",
    "LUCENS_CALLER": "test-caller",
    "LUCENS_POLL_S": "0.001",
    "LUCENS_HEARTBEAT_S": "0.001",
}


def door(recorder, env=None, **kw):
    env = dict(ENV, **(env or {}))
    return lc.LucensDoor.from_env(env, opener=recorder, sleep=lambda s: None, **kw)


class ConformanceTest(unittest.TestCase):
    # 1 — canonical name only
    def test_door_is_base_plus_a2a(self):
        d = door(Recorder({"ok": True}))
        self.assertEqual(d.door, "https://lucens.risegen.ai/a2a")

    def test_base_already_ending_in_a2a_is_not_doubled(self):
        d = lc.LucensDoor("https://lucens.risegen.ai/a2a", "t")
        self.assertEqual(d.door, "https://lucens.risegen.ai/a2a")

    def test_dead_mesh_names_are_not_read(self):
        source = Path(lc.__file__).read_text()
        self.assertNotIn('env.get("MESH_AUTH_TOKEN")', source)
        self.assertNotIn('env.get("LUCENS_MESH_BASE_URL")', source)

    # 2 — unconfigured is an absence, never a localhost fallback
    def test_unconfigured_raises_named_absence(self):
        with self.assertRaises(lc.LucensAbsent) as ctx:
            lc.LucensDoor.from_env({})
        self.assertEqual(ctx.exception.reason, lc.ABSENT_NOT_CONFIGURED)

    def test_no_localhost_fallback_in_source(self):
        source = Path(lc.__file__).read_text()
        self.assertNotIn("http://127.0.0.1", source)
        self.assertNotIn("http://localhost", source)

    # 3 + 4 — bearer and a named User-Agent on every call, discovery included
    def test_contract_sends_bearer_and_user_agent(self):
        rec = Recorder({"operations": {}})
        door(rec).contract()
        req = rec.requests[0]
        self.assertEqual(req.get_method(), "GET")
        self.assertEqual(req.headers["Authorization"], "Bearer s3cret-token")
        self.assertNotIn("Python-urllib", req.headers["User-agent"])
        self.assertIn("lucens-invocation", req.headers["User-agent"])

    # 5 — caller identity on every call
    def test_caller_is_sent(self):
        rec = Recorder({"ok": True, "reply": "hi"})
        door(rec).call("mind.state", {})
        self.assertEqual(rec.bodies()[0]["params"]["caller"], "test-caller")

    def test_urgent_priority_requires_a_caller(self):
        rec = Recorder({"ok": True, "reply": "hi"})
        d = door(rec, env={"LUCENS_CALLER": ""})
        with self.assertRaises(lc.LucensAbsent):
            d.call("mind_turn", {"message": "x", "priority": "urgent"})

    # 6 + 7 — 202 is not an error; follow task.stream to a terminal state, task.get ONCE (point 13)
    @staticmethod
    def sse(*frames):
        out = b""
        for ev, data in frames:
            out += ("event: %s\ndata: %s\n\n" % (ev, json.dumps(data))).encode()
        return out

    def test_202_envelope_is_followed_on_the_stream_with_one_task_get(self):
        stream = self.sse(
            ("task.status", {"task_id": "job-1", "state": "working"}),
            ("heartbeat", {"task_id": "job-1"}),
            ("task.status", {"task_id": "job-1", "state": "completed"}),
            ("stream.done", {"task_id": "job-1", "state": "completed"}),
        )
        rec = Recorder(
            ({"ok": True, "task_id": "job-1", "state": "submitted", "queue_position": 2}, 202),
            stream,
            {"ok": True, "task_id": "job-1", "state": "completed",
             "result": {"reply": "pronto", "thread_id": "t-9"}},
        )
        answer = door(rec).call("exam.answer", {})
        self.assertEqual(answer.reply, "pronto")
        self.assertEqual(answer.state, "completed")
        self.assertEqual([b["op"] for b in rec.bodies()], ["exam.answer", "task.stream", "task.get"])
        self.assertEqual(sum(1 for b in rec.bodies() if b["op"] == "task.get"), 1,
                         "never a loop on task.get")
        self.assertEqual(rec.requests[1].get_header("Accept"), "text/event-stream")

    def test_stream_error_falls_back_to_one_task_get_never_a_loop(self):
        rec = Recorder(
            ({"ok": True, "task_id": "job-5", "state": "submitted"}, 202),
            OSError("stream cut"),
            {"ok": True, "task_id": "job-5", "state": "working"},
        )
        with self.assertRaises(lc.LucensAbsent) as ctx:
            door(rec).call("exam.answer", {})
        self.assertEqual(ctx.exception.reason, lc.ABSENT_STREAM_LOST)
        self.assertEqual([b["op"] for b in rec.bodies()], ["exam.answer", "task.stream", "task.get"])

    def test_stream_error_then_completed_task_get_still_answers(self):
        rec = Recorder(
            ({"ok": True, "task_id": "job-6", "state": "submitted"}, 202),
            OSError("stream cut"),
            {"ok": True, "task_id": "job-6", "state": "completed", "result": {"reply": "tarde"}},
        )
        self.assertEqual(door(rec).call("exam.answer", {}).reply, "tarde")

    def test_job_status_fallback_when_task_get_is_unknown(self):
        rec = Recorder(
            ({"ok": True, "task_id": "job-2", "state": "working"}, 202),
            self.sse(("stream.done", {"task_id": "job-2", "state": "completed"})),
            {"ok": False, "error": "unknown_operation"},
            {"ok": True, "state": "completed", "result": {"reply": "legado"}},
        )
        answer = door(rec).call("trial.rite", {})
        self.assertEqual(answer.reply, "legado")
        self.assertEqual(rec.bodies()[-1]["op"], "job.status")

    # 8 — unbounded by default; a configured cap is an honest absence
    def test_wait_cap_reports_exhaustion_with_last_state(self):
        stream = self.sse(
            ("task.status", {"task_id": "job-3", "state": "working", "queue_position": 1}),
            ("heartbeat", {"task_id": "job-3"}),
            ("heartbeat", {"task_id": "job-3"}),
        )
        rec = Recorder(
            ({"ok": True, "task_id": "job-3", "state": "submitted", "queue_position": 4}, 202),
            stream,
        )
        clock = iter([0.0, 0.0, 0.0, 99.0, 99.0, 99.0, 99.0])
        d = door(rec, env={"LUCENS_MAX_WAIT_S": "5"}, clock=lambda: next(clock))
        with self.assertRaises(lc.LucensAbsent) as ctx:
            d.call("exam.answer", {})
        self.assertEqual(ctx.exception.reason, lc.ABSENT_WAIT_EXHAUSTED)
        self.assertEqual(ctx.exception.detail["last_state"], "working")
        self.assertEqual(ctx.exception.detail["queue_position"], 1)

    def test_default_has_no_wait_cap(self):
        self.assertEqual(lc._env_float({}, "LUCENS_MAX_WAIT_S", 0.0), 0.0)

    # 9 — progress instead of silence
    def test_heartbeat_names_state_and_queue_position(self):
        lines = []
        stream = self.sse(
            ("task.status", {"task_id": "job-4", "state": "working", "queue_position": 3}),
            ("heartbeat", {"task_id": "job-4"}),
            ("stream.done", {"task_id": "job-4", "state": "completed"}),
        )
        rec = Recorder(
            ({"ok": True, "task_id": "job-4", "state": "working"}, 202),
            stream,
            {"ok": True, "task_id": "job-4", "state": "completed", "result": {"reply": "ok"}},
        )
        ticks = iter(range(0, 100))
        door(rec, log=lines.append, clock=lambda: float(next(ticks))).call("exam.answer", {})
        self.assertTrue(any("state=working" in l and "queue_position=3" in l for l in lines))

    # 10 — honest failure names
    def test_401_is_unauthorized(self):
        rec = Recorder(urllib.error.HTTPError("u", 401, "no", {}, io.BytesIO(b"{}")))
        with self.assertRaises(lc.LucensAbsent) as ctx:
            door(rec).call("mind.state", {})
        self.assertEqual(ctx.exception.reason, lc.ABSENT_UNAUTHORIZED)

    def test_403_only_door_is_unauthorized_not_a_second_route(self):
        rec = Recorder(urllib.error.HTTPError("u", 403, "no", {}, io.BytesIO(b"{}")))
        with self.assertRaises(lc.LucensAbsent) as ctx:
            door(rec).call("mind.state", {})
        self.assertEqual(ctx.exception.reason, lc.ABSENT_UNAUTHORIZED)

    def test_connection_error_with_live_door_is_busy(self):
        rec = Recorder(OSError("timed out"), {"ok": True})  # second call = GET /api/lab/status probe
        with self.assertRaises(lc.LucensAbsent) as ctx:
            door(rec).call("mind_turn", {"message": "x"})
        self.assertEqual(ctx.exception.reason, lc.ABSENT_BUSY)
        probe = rec.requests[-1]
        self.assertEqual(probe.get_method(), "GET")
        self.assertEqual(probe.full_url, "https://lucens.risegen.ai/api/lab/status")
        self.assertEqual(probe.get_header("Authorization"), "Bearer s3cret-token")
        self.assertFalse(any(b.get("op") == "lab.status" for b in rec.bodies()),
                         "the lab.status op no longer exists (ADR 0040)")

    def test_connection_error_with_dead_door_is_unreachable(self):
        rec = Recorder(OSError("refused"), OSError("refused"))
        with self.assertRaises(lc.LucensAbsent) as ctx:
            door(rec).call("mind_turn", {"message": "x"})
        self.assertEqual(ctx.exception.reason, lc.ABSENT_UNREACHABLE)

    def test_terminal_failure_names_its_reason(self):
        rec = Recorder(
            ({"ok": True, "task_id": "job-7", "state": "working"}, 202),
            self.sse(("stream.done", {"task_id": "job-7", "state": "rejected"})),
            {"ok": True, "task_id": "job-7", "state": "rejected", "reason": "mind_integrity"},
        )
        with self.assertRaises(lc.LucensAbsent) as ctx:
            door(rec).call("trial.rite", {})
        self.assertIn("mind_integrity", str(ctx.exception))

    def test_empty_reply_is_floor_silent_never_a_substitute(self):
        rec = Recorder({"ok": True, "reply": "", "transcript": []})
        with self.assertRaises(lc.LucensAbsent) as ctx:
            door(rec).ask("uma pergunta", floor_note=False)
        self.assertEqual(ctx.exception.reason, lc.ABSENT_FLOOR_SILENT)

    def test_transcript_is_joined_when_reply_is_absent(self):
        rec = Recorder({"ok": True, "transcript": [{"content": "um"}, {"speech": "dois"}]})
        self.assertEqual(door(rec).ask("q", floor_note=False).reply, "um\n\ndois")

    # 11 — the token never leaks
    def test_token_is_redacted_from_error_text(self):
        rec = Recorder(
            urllib.error.HTTPError("u", 418, "no", {}, io.BytesIO(b'{"error":"s3cret-token"}'))
        )
        with self.assertRaises(lc.LucensAbsent) as ctx:
            door(rec).call("mind.state", {})
        self.assertNotIn("s3cret-token", str(ctx.exception))
        self.assertIn("<redacted>", str(ctx.exception))

    # 12 — give her room
    def test_ask_gives_her_room_and_the_floor_note_when_the_contract_says_bids(self):
        rec = Recorder({"floor": {"mode": "bids", "active_divisions": []}}, {"ok": True, "reply": "ok"})
        door(rec).ask("pergunta técnica", tokens_max=3000)
        params = rec.bodies()[0]["params"]
        self.assertGreaterEqual(params["tokens_max"], lc.MIN_TOKENS_MAX)
        self.assertIn("Salience:", params["message"])
        self.assertNotIn("profile", params)

    def test_ask_omits_the_floor_note_when_the_contract_says_static(self):
        rec = Recorder({"floor": {"mode": "static", "active_divisions": ["memory"]}},
                       {"ok": True, "reply": "ok"}, {"ok": True, "reply": "ok"})
        d = door(rec)
        d.ask("pergunta técnica")
        d.ask("outra")
        gets = [r for r in rec.requests if r.get_method() == "GET"]
        self.assertEqual(len(gets), 1, "the contract is read once")
        for body in rec.bodies():
            self.assertNotIn("Floor note", body["params"]["message"])
            self.assertNotIn("Salience:", body["params"]["message"])

    def test_ask_omits_the_floor_note_when_the_contract_does_not_advertise_bids(self):
        rec = Recorder({"operations": {}}, {"ok": True, "reply": "ok"})
        door(rec).ask("q")
        self.assertNotIn("Salience:", rec.bodies()[0]["params"]["message"])

    def test_ask_keeps_an_explicit_profile(self):
        rec = Recorder({"ok": True, "reply": "ok"})
        door(rec).ask("q", profile="voice", floor_note=False)
        self.assertEqual(rec.bodies()[0]["params"]["profile"], "voice")

    def test_result_thread_id_wins_over_the_envelope_and_context(self):
        rec = Recorder({
            "ok": True,
            "state": "completed",
            "context_id": "ctx-not-a-thread",
            "thread_id": "envelope-thread",
            "result": {"reply": "olá", "thread_id": "mindsess-real", "reason": "spoke"},
        })
        ans = door(rec).call("mind_turn", {"message": "x"})
        self.assertEqual(ans.thread_id, "mindsess-real")
        self.assertEqual(ans.reply, "olá")

    def test_missing_result_thread_falls_back_to_the_envelope_and_logs(self):
        logs = []
        rec = Recorder({
            "ok": True,
            "state": "completed",
            "context_id": "ctx-not-a-thread",
            "thread_id": "envelope-thread",
            "result": {"reply": "olá", "reason": "spoke"},
        })
        ans = door(rec, log=logs.append).call("mind_turn", {"message": "x"})
        self.assertEqual(ans.thread_id, "envelope-thread")
        self.assertTrue(any("fell back to the task envelope" in line for line in logs))
        self.assertNotIn("ctx-not-a-thread", ans.thread_id)

    def test_inference_unauthorized_is_not_floor_silent(self):
        rec = Recorder({
            "ok": True,
            "state": "completed",
            "context_id": "ctx-not-a-thread",
            "result": {
                "reply": "",
                "reason": "inference_unauthorized",
                "ended_by": "inference_refused",
                "thread_id": "mindsess-real",
                "inference_status": 403,
                "inference_error": "The package is disabled or you do not have invocation permission.",
            },
        })
        with self.assertRaises(lc.LucensAbsent) as ctx:
            door(rec).call("mind_turn", {"message": "x"})
        self.assertEqual(ctx.exception.reason, lc.ABSENT_INFERENCE_UNAUTHORIZED)
        self.assertNotEqual(ctx.exception.reason, lc.ABSENT_FLOOR_SILENT)
        self.assertEqual(ctx.exception.detail["thread_id"], "mindsess-real")
        self.assertEqual(ctx.exception.detail["status"], 403)
        self.assertEqual(ctx.exception.detail["ended_by"], "inference_refused")
        self.assertIn("package is disabled", ctx.exception.detail["message"])

    def test_explicit_empty_caller_does_not_inherit_env(self):
        d = lc.LucensDoor(ENV["LUCENS_A2A_BASE_URL"], ENV["LUCENS_AUTH_TOKEN"], caller="", env=ENV)
        self.assertEqual(d.caller, "")

    def test_omitted_caller_inherits_env(self):
        d = lc.LucensDoor(ENV["LUCENS_A2A_BASE_URL"], ENV["LUCENS_AUTH_TOKEN"], env=ENV)
        self.assertEqual(d.caller, "test-caller")

    def test_explicit_caller_wins_and_logs_a_mismatch(self):
        logs = []
        d = lc.LucensDoor(
            ENV["LUCENS_A2A_BASE_URL"], ENV["LUCENS_AUTH_TOKEN"],
            caller="other", env=ENV, log=logs.append,
        )
        self.assertEqual(d.caller, "other")
        self.assertTrue(any("mismatch" in line for line in logs))


if __name__ == "__main__":
    unittest.main()
