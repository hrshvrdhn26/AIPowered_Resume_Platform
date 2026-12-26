"""Run from backend with python -m unittest -v. No network or credentials required."""
import csv
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

import evaluate
import main
import portfolio as p
from evidence import review


class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.http = TestClient(main.app)
        self.addCleanup(self.http.close)
        p.structured_resume.cache_clear()
        p.history = p.History()
        fake = patch.object(p, "client")
        self.client = fake.start().return_value
        self.addCleanup(fake.stop)

    def ask(self, text):
        response = self.http.post("/chat", json={"question": text, "conversation_id": "test"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers["content-type"].startswith("text/plain"))
        return response.text

    def test_health(self):
        self.assertEqual(self.http.get("/").json(), {"message": "Resume AI Backend is running"})

    def test_pdf(self):
        self.assertIn("FastAPI", p.resume_text())

    def test_match(self):
        text = "Skills: Python\nBuilt an API with Python.\nStudying AWS."
        with patch.object(main, "resume_text", return_value=text):
            data = self.http.post("/match", json={"skills": ["Python", "AWS", "SQL"]}).json()
        self.assertEqual([x["status"] for x in data], ["demonstrated", "learning", "unverified"])
        self.assertEqual(data[0]["quote"], text.splitlines()[data[0]["line"] - 1])
        self.assertFalse(data[-1]["quote"])

    def test_match_validation(self):
        for skills in ([], ["   "], ["a"] * 21, ["x" * 81]):
            self.assertEqual(self.http.post("/match", json={"skills": skills}).status_code, 422)

    def test_blank(self):
        for q in ("  ", "x" * 8001):
            self.assertEqual(self.http.post("/chat", json={"question": q, "conversation_id":"test"}).status_code, 422)

    def test_direct_evidence(self):
        answer = self.ask("Check skills: FastAPI, Python, Django")
        self.assertIn("**Python** · demonstrated", answer)
        self.assertIn("**FastAPI** · demonstrated", answer)
        self.assertIn("**Django** · unverified", answer)
        self.client.chat.completions.create.assert_not_called()

    def test_invalid_list(self):
        self.assertIn("Please provide", self.ask("Check skills: , "))

    def test_jd(self):
        with patch.object(p, "complete", return_value='{"skills":["FastAPI","Rust"]}'):
            answer = self.ask("JD: Need FastAPI")
        self.assertIn("FastAPI", answer)
        self.assertNotIn("Rust", answer)

    def test_unrelated(self):
        with patch.object(p, "complete", return_value="OUT_OF_SCOPE"):
            self.assertEqual(self.ask("Weather?"), p.OUTSIDE)

    def test_stream_and_followup(self):
        chunks = [SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=t))])
                  for t in ["a", "b"]]
        self.client.chat.completions.create.return_value = chunks
        with patch.object(p, "complete", side_effect=["FACTUAL", "bad json", "FOLLOW_UP"]):
            self.assertEqual(self.ask("Skills?"), "ab")
            self.assertEqual(self.ask("Which project?"), "ab")
        messages = self.client.chat.completions.create.call_args.kwargs["messages"]
        self.assertEqual(messages[1]["content"], "Skills?")
        self.assertEqual(messages[2]["content"], "ab")
        self.assertNotIn("Résumé:", str(p.history.get("test")))

    def test_error_is_redacted(self):
        with patch.object(p, "complete", side_effect=RuntimeError("sensitive")):
            self.assertEqual(self.ask("Projects?").strip(), p.UNAVAILABLE)
        self.assertFalse(p.history.get("test"))

    def test_bounded_history(self):
        for _ in range(10):
            p.history.save("a", "q", "a")
        self.assertEqual(len(p.history.get("a")), 2 * p.MAX_TURNS)
        self.assertEqual(p.history.get("b"), [])
        for n in range(p.MAX_SESSIONS):
            p.history.save(str(n), "q", "a")
        self.assertFalse(p.history.get("a"))

    def test_history_expiry(self):
        with patch.object(p.time, "monotonic", side_effect=[1, 1 + p.TTL]):
            p.history.save("a", "q", "a")
            self.assertFalse(p.history.get("a"))

    def test_dev_examples(self):
        with evaluate.CASES.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(set(r["id"] for r in rows)), 40)
        for r in rows:
            if r["split"] == "dev":
                with self.subTest(case=r["id"]):
                    self.assertEqual(review(r["text"], r["skill"]).status, r["status"])

    def test_scoring(self):
        rows = [{"text":"Built a Python tool", "skill":"Python", "status":"demonstrated", "id":"demo"}]
        with patch.object(p, "complete", return_value='{"status":"demonstrated","quote":"wrong"}'):
            result = evaluate.measure(rows, lambda t, s: evaluate.predict_model(t, s, evaluate.V2))
        self.assertEqual(result["exact_quote_rate"], 0)
        self.assertEqual(len(result["failures"]), 1)


if __name__ == "__main__":
    unittest.main()
