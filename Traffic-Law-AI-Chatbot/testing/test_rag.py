"""
Unit Tests for AI / RAG Engine
Tests retrieval, legal source verification, multilingual handling, and out-of-scope detection.
"""

import os
import sys
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)
sys.path.insert(0, os.path.join(PROJECT_ROOT, "ai-rag"))

from rag_engine import TrafficLawRAGEngine


class TestRAGEngine(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.engine = TrafficLawRAGEngine()

    def test_helmet_violation_retrieval(self):
        """Test retrieving Section 158(2) and LKR 1,000 fine for helmet violation."""
        res = self.engine.process_query("What is the fine for driving without a helmet?")
        self.assertEqual(res["status"], "success")
        self.assertTrue(res["verified"])
        self.assertGreater(len(res["sources"]), 0)
        top_section = res["sources"][0]["section"]
        self.assertIn("158", top_section)
        self.assertIn("1,000", res["sources"][0]["fine_range"])

    def test_drunk_driving_retrieval(self):
        """Test retrieving Section 151 and court fine min LKR 25,000 for drunk driving."""
        res = self.engine.process_query("What is the penalty for drunk driving in Sri Lanka?")
        self.assertEqual(res["status"], "success")
        self.assertTrue(res["verified"])
        top_section = res["sources"][0]["section"]
        self.assertIn("151", top_section)
        self.assertIn("25,000", res["sources"][0]["fine_range"])

    def test_mobile_phone_violation(self):
        """Test retrieving Section 152A and LKR 2,000 fine for mobile phone usage."""
        res = self.engine.process_query("Is it legal to use a mobile phone while driving?")
        self.assertEqual(res["status"], "success")
        self.assertTrue(res["verified"])
        top_section = res["sources"][0]["section"]
        self.assertIn("152A", top_section)
        self.assertIn("2,000", res["sources"][0]["fine_range"])

    def test_continuous_white_line_rule(self):
        """Test retrieving Section 148 for crossing solid white lines."""
        res = self.engine.process_query("What happens if I cross a double solid white line?")
        self.assertEqual(res["status"], "success")
        top_section = res["sources"][0]["section"]
        self.assertIn("148", top_section)

    def test_spot_fine_payment_timeline(self):
        """Test 14-day post office payment rule under Section 215A."""
        res = self.engine.process_query("How many days do I have to pay a spot fine ticket?")
        self.assertEqual(res["status"], "success")
        top_section = res["sources"][0]["section"]
        self.assertIn("215A", top_section)
        self.assertIn("14 days", res["sources"][0]["fine_range"])

    def test_singlish_query_understanding(self):
        """Test understanding colloquial Singlish query."""
        res = self.engine.process_query("beela car elawanna puluwanda? fine eka keeyada?")
        self.assertEqual(res["status"], "success")
        top_section = res["sources"][0]["section"]
        self.assertIn("151", top_section)

    def test_out_of_scope_rejection(self):
        """FR-09: Test rejecting out-of-scope non-traffic inquiries."""
        out_of_scope_queries = [
            "How do I bake a chocolate cake?",
            "Who won the cricket world cup?",
            "Write a python script to sort a list",
            "What is the weather in Kandy tomorrow?"
        ]
        for q in out_of_scope_queries:
            res = self.engine.process_query(q)
            self.assertEqual(res["status"], "out_of_scope", f"Failed to reject: {q}")
            self.assertFalse(res["verified"])

    def test_greeting_handling(self):
        """Test polite greeting handling."""
        greetings = ["Hello", "Hi", "Aayubowan"]
        for g in greetings:
            res = self.engine.process_query(g)
            self.assertEqual(res["status"], "greeting")
            self.assertIn("Sri Lankan Traffic Law AI", res["answer"])


if __name__ == "__main__":
    unittest.main()
