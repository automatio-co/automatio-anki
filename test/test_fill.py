import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "addon"))

from client import AutomatioError, Client  # noqa: E402
from fill import expand, fill  # noqa: E402


def opener(answers, seen):
    def open_(request, timeout):
        seen.append((request.full_url, json.loads(request.data) if request.data else None, dict(request.headers)))
        answer = answers.pop(0)
        if isinstance(answer, int):
            body = io.BytesIO(json.dumps({"error": "No credits.", "remedy": {"action": "Add credits."}}).encode())
            raise urllib.error.HTTPError(request.full_url, answer, "x", {}, body)
        return io.BytesIO(json.dumps(answer).encode())

    return open_


class FillTest(unittest.TestCase):
    def test_fields_go_into_the_request_without_html(self):
        self.assertEqual(expand("Use {Front}.", {"Front": "<b>chien</b>&nbsp;"}), "Use chien.")
        with self.assertRaises(KeyError):
            expand("{Nope}", {"Front": "a"})

    def test_task_is_polled_and_escaped(self):
        seen = []
        answers = [{"jobId": "j1"}, {"status": "running"}, {"status": "completed", "result": "a < b\nc"}]
        client = Client("k", opener=opener(answers, seen), sleep=lambda _: None)
        self.assertEqual(fill(client, "task", "Say {Front}", {"Front": "hi"}), "a &lt; b<br>c")
        self.assertIn("Say hi", seen[0][1]["goal"])
        self.assertTrue(seen[0][1]["idempotencyKey"].startswith("anki-"))
        self.assertEqual(seen[0][2]["Authorization"], "Bearer k")

    def test_a_remark_before_the_text_stays_out_of_the_field(self):
        answers = [{"jobId": "j1"}, {"status": "completed", "result": "I have the facts. Here is the text:\n\n=== TEXT ===\n\na dog\n"}]
        client = Client("k", opener=opener(answers, []), sleep=lambda _: None)
        self.assertEqual(fill(client, "task", "chien", {}), "a dog")

    def test_search_makes_links_and_drops_other_schemes(self):
        answers = [{"success": True, "data": {"results": [
            {"url": "https://a.example/", "title": "A<", "description": "d"},
            {"url": "javascript:alert(1)", "title": "bad"}]}}]
        client = Client("k", opener=opener(answers, []))
        out = fill(client, "search", "x", {})
        self.assertEqual(out, '<a href="https://a.example/">A&lt;</a>: d')

    def test_refusal_carries_the_remedy(self):
        client = Client("k", opener=opener([402], []))
        with self.assertRaisesRegex(AutomatioError, "402.*No credits. Add credits."):
            fill(client, "read", "https://example.com", {})

    def test_no_key(self):
        with self.assertRaises(AutomatioError):
            Client("")


if __name__ == "__main__":
    unittest.main()
