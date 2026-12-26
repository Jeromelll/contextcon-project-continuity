"""Unit tests for the Project Continuity demo (stdlib unittest, no network)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import scripts.meko_client as m  # noqa: E402
from demo import agent_handoff_demo as demo  # noqa: E402


class PolicyCheckerTests(unittest.TestCase):
    def test_baseline_plan_has_four_violations(self):
        result = demo.check_plan("\n".join(demo.NAIVE_PLAN))
        self.assertEqual(result["violation_count"], 4)
        self.assertEqual(result["coverage_count"], 0)

    def test_memory_plan_has_zero_violations_and_full_coverage(self):
        hits = [{"source": "memory", "id": str(i), "text": text, "score": 0.9}
                for i, (_, text) in enumerate(demo.MEMORIES)]
        plan = demo.memory_plan(hits)
        result = demo.check_plan("\n".join(plan))
        self.assertEqual(result["violation_count"], 0)
        self.assertEqual(result["coverage_count"], 5)

    def test_empty_hits_fall_back_to_baseline(self):
        self.assertEqual(demo.memory_plan([]), demo.NAIVE_PLAN)


class MockBackendTests(unittest.TestCase):
    def test_mock_context_search_returns_memory_hits(self):
        with tempfile.TemporaryDirectory() as tmp:
            backend = m.MockMeko(path=str(Path(tmp) / "store.json"))
            conv = backend.conversation_create(agent_id="agent-a", session_id="s1")
            cid = conv["id"]
            for _, text in demo.MEMORIES:
                backend.memory_add(text=text, conversation_id=cid, agent_id="agent-a")
            res = backend.context_search(
                "Should I drop account_ref? migration guardrails CSV export",
                conversation_id=cid, limit=8)
            hits = m.normalise_hits(res)
            self.assertGreaterEqual(len(hits), 3)
            self.assertTrue(any("account_ref" in h["text"] for h in hits))
            self.assertIn(res["match_quality"], {"high", "mid", "low"})

    def test_knowledge_upload_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            backend = m.MockMeko(path=str(Path(tmp) / "store.json"))
            conv = backend.conversation_create(agent_id="agent-a", session_id="s1")
            content = demo.PROJECT_STANDARDS.encode()
            first = backend.knowledgebase_upload_document(
                "project_standards.md", content, conv["id"])
            second = backend.knowledgebase_upload_document(
                "project_standards.md", content, conv["id"])
            self.assertFalse(first["already_uploaded"])
            self.assertTrue(second["already_uploaded"])


if __name__ == "__main__":
    unittest.main()
