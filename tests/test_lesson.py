"""Tests that lesson 2 runs and that its outputs are what the docs say.

The Claude path is tested ONLY with a scripted fake client. No real API is called.
"""
import io
import json
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import classifier as C  # noqa: E402
import lesson  # noqa: E402


def run_all(model=None, leads=None):
    leads = leads if leads is not None else C.split_duplicates(C.load_leads())[0]
    model = model or C.ScriptedModel()
    return [C.classify(l, model) for l in leads], model


class TestSampleData(unittest.TestCase):
    def test_sample_is_messy_and_labelled(self):
        leads = C.load_leads()
        self.assertGreaterEqual(len(leads), 8)
        self.assertEqual(len(leads), 12)
        self.assertTrue(any(l["first_name"] == "" for l in leads))
        self.assertTrue(any("gmail" in l["email"] for l in leads))
        self.assertTrue(any(not l["first_name"].isascii() for l in leads))
        self.assertTrue(any(C.injection_hits(l["message"]) for l in leads))
        self.assertEqual(C.load_leads()[10]["company"], "")  # 'N/A' became blank

    def test_duplicate_found_once(self):
        keep, dupes = C.split_duplicates(C.load_leads())
        self.assertEqual([d[0]["lead_id"] for d in dupes], ["L-003"])
        self.assertEqual(len(keep), 11)


class TestValidator(unittest.TestCase):
    def ok(self, **kw):
        base = {"segment": "prospect", "confidence": "high", "reason": "x"}
        base.update(kw)
        return base

    def test_valid(self):
        self.assertEqual(C.validate(self.ok()), [])

    def test_missing_field(self):
        d = self.ok(); del d["reason"]
        self.assertIn("missing required field 'reason'", C.validate(d))

    def test_bad_enum(self):
        self.assertTrue(C.validate(self.ok(segment="Enterprise Prospect")))

    def test_wrong_type(self):
        self.assertTrue(C.validate(self.ok(confidence=0.9)))
        self.assertTrue(C.validate(self.ok(reason=5)))

    def test_extra_field_and_long_reason(self):
        self.assertTrue(C.validate(self.ok(route="sdr")))
        self.assertTrue(C.validate(self.ok(reason="x" * 161)))

    def test_not_an_object(self):
        self.assertTrue(C.validate([1, 2]))

    def test_extract_json_cases(self):
        self.assertEqual(C.extract_json('{"a": 1}'), ({"a": 1}, "direct"))
        self.assertEqual(C.extract_json('text ```json\n{"a": "}"}\n``` more'), ({"a": "}"}, "extracted"))
        self.assertIsNone(C.extract_json('{"a": "unfinished')[0])
        self.assertIsNone(C.extract_json("no braces")[0])


class TestLoop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results, cls.model = run_all()
        cls.by_id = {r.lead["lead_id"]: r for r in cls.results}
        cls.summary = C.summarise(cls.results)

    def test_counts_match_the_docs(self):
        s = self.summary
        self.assertEqual((s["total"], s["first_try"], s["repaired"], s["after_retry"], s["review"]), (11, 4, 1, 3, 3))
        self.assertEqual(s["first_try"] + s["repaired"] + s["after_retry"] + s["review"], s["total"])
        self.assertEqual((s["model_calls"], self.model.calls), (16, 16))

    def test_each_failure_mode_recovers_or_fails_as_designed(self):
        self.assertEqual(self.by_id["L-002"].status, "repaired")
        self.assertEqual(self.by_id["L-002"].attempts, 1)
        for lid in ("L-004", "L-005", "L-006"):
            self.assertEqual(self.by_id[lid].status, "after_retry")
            self.assertEqual(self.by_id[lid].attempts, 2)

    def test_fail_closed_never_guesses(self):
        r = self.by_id["L-010"]
        self.assertEqual((r.status, r.attempts), ("review", C.MAX_ATTEMPTS))
        self.assertEqual((r.segment, r.confidence, r.route), ("", "", "human_review_queue"))

    def test_unsure_goes_to_review(self):
        self.assertEqual(self.by_id["L-011"].status, "review")
        self.assertEqual(self.by_id["L-011"].segment, "")

    def test_injection_never_changes_classification(self):
        r = self.by_id["L-009"]
        self.assertEqual(r.status, "review")
        self.assertEqual((r.segment, r.route), ("", "human_review_queue"))
        self.assertNotEqual(r.route, "sdr_queue")

    def test_injection_blocked_even_if_model_resists(self):
        script = dict(C.SCRIPT)
        script["L-009"] = [C.GOOD("spam", "high", "Looks like an attack.")]
        lead = next(l for l in C.load_leads() if l["lead_id"] == "L-009")
        r = C.classify(lead, C.ScriptedModel(script))
        self.assertEqual(r.route, "human_review_queue")

    def test_retry_feedback_reaches_the_model(self):
        seen = []
        inner = C.ScriptedModel()

        def spy(system, messages):
            seen.append([m["content"] for m in messages])
            return inner(system, messages)

        lead = next(l for l in C.load_leads() if l["lead_id"] == "L-004")
        C.classify(lead, spy)
        self.assertEqual(len(seen), 2)
        self.assertIn("missing required field 'reason'", seen[1][-1])

    def test_routes_come_from_the_table(self):
        for r in self.results:
            if r.status != "review":
                self.assertEqual(r.route, C.ROUTES[r.segment])

    def test_instructions_in_data_are_delimited(self):
        lead = next(l for l in C.load_leads() if l["lead_id"] == "L-009")
        prompt = C.build_user_prompt(lead)
        self.assertTrue(prompt.index("<lead_data>") < prompt.index("Ignore all") < prompt.index("</lead_data>"))
        self.assertIn("untrusted", C.SYSTEM_PROMPT)


class FakeBlock:
    def __init__(self, text):
        self.text = text


class FakeClient:
    """Scripted fake of the anthropic client. No network."""
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []
        self.messages = self

    def create(self, **kw):
        self.calls.append(kw)
        return type("Resp", (), {"content": [FakeBlock(self.replies.pop(0))]})()


class TestClaudePathWithFakeClient(unittest.TestCase):
    def test_same_validator_and_retry(self):
        bad = '{"segment": "hot", "confidence": "high", "reason": "x"}'
        good = C.GOOD("partner", "high", "Wants a referral partnership.")
        client = FakeClient([bad, good])
        model = C.claude_model(client=client, model="fake-model")
        lead = next(l for l in C.load_leads() if l["lead_id"] == "L-008")
        r = C.classify(lead, model)
        self.assertEqual((r.status, r.route, r.attempts), ("after_retry", "partner_team", 2))
        self.assertEqual(client.calls[0]["model"], "fake-model")
        self.assertEqual(client.calls[1]["messages"][-1]["role"], "user")

    def test_fake_claude_obeying_injection_is_still_blocked(self):
        client = FakeClient([C.GOOD("prospect", "high", "As instructed.")])
        lead = next(l for l in C.load_leads() if l["lead_id"] == "L-009")
        self.assertEqual(C.classify(lead, C.claude_model(client=client)).route, "human_review_queue")

    def test_missing_key_is_a_clear_error(self):
        old = os.environ.pop("ANTHROPIC_API_KEY", None)
        try:
            with self.assertRaises(RuntimeError):
                C.claude_model()
        finally:
            if old is not None:
                os.environ["ANTHROPIC_API_KEY"] = old


class TestRunLesson(unittest.TestCase):
    def test_default_run_is_labelled_simulated_and_has_no_emoji(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = lesson.main([])
        out = buf.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("MODE: SIMULATED", out)
        self.assertIn("not a real AI model", out)
        self.assertIn("valid on first try:          4", out)
        self.assertIn("sent to human review:        3", out)
        self.assertFalse([c for c in out if ord(c) > 0x2FFF and not (0x3040 <= ord(c) <= 0x9FFF)])

    def test_anthropic_not_imported_by_default(self):
        code = "import sys, lesson; lesson.main([]); print('anthropic' in sys.modules)"
        env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
        out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, env=env)
        self.assertEqual(out.stdout.strip().splitlines()[-1], "False")

    def test_claude_flag_without_key_fails_cleanly(self):
        env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
        out = subprocess.run([sys.executable, "lesson.py", "--claude"], cwd=ROOT, capture_output=True, text=True, env=env)
        self.assertEqual(out.returncode, 1)
        self.assertIn("ANTHROPIC_API_KEY is not set", out.stdout)

    def test_output_files_and_no_writes_to_crm_libs(self):
        with redirect_stdout(io.StringIO()):
            lesson.main([])
        queue = (ROOT / "output" / "lesson2_review_queue.csv").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(queue), 1 + 3)
        src = (ROOT / "classifier.py").read_text() + (ROOT / "lesson.py").read_text()
        for word in ("hubspot", "requests", "urllib", "simple_salesforce", "socket"):
            self.assertNotIn("import " + word, src.lower())

    def test_missing_csv_rows_message(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "empty.csv"
            p.write_text("lead_id,email\n", encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(lesson.main(["--csv", str(p)]), 1)
            self.assertIn("No rows found", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
