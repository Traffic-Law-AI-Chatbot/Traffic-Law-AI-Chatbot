"""
Integration Tests for FastAPI Backend Endpoints
Tests /health, /webhook, /api/chat, /api/categories, and /api/whatsapp/simulate.
"""

import os
import sys
import unittest
from fastapi.testclient import TestClient

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)
sys.path.insert(0, os.path.join(PROJECT_ROOT, "backend"))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "ai-rag"))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "whatsapp-integration"))

from backend.main import app, settings
from simulator import create_simulated_webhook_payload


class TestBackendAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_endpoint(self):
        """Test GET /health returns 200 OK and expected components."""
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "healthy")
        self.assertIn("rag_engine", data)
        self.assertIn("whatsapp_integration", data)

    def test_root_serves_html(self):
        """Test GET / serves Web UI HTML."""
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("text/html", res.headers["content-type"])
        self.assertIn("Sri Lanka Traffic Law", res.text)

    def test_whatsapp_webhook_verification_success(self):
        """Test GET /webhook with valid challenge and token."""
        token = settings.WHATSAPP_VERIFY_TOKEN
        params = {
            "hub.mode": "subscribe",
            "hub.verify_token": token,
            "hub.challenge": "1158201444"
        }
        res = self.client.get("/webhook", params=params)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.text, "1158201444")

    def test_whatsapp_webhook_verification_failure(self):
        """Test GET /webhook with invalid token returns 403 Forbidden."""
        params = {
            "hub.mode": "subscribe",
            "hub.verify_token": "wrong_unauthorized_token",
            "hub.challenge": "1158201444"
        }
        res = self.client.get("/webhook", params=params)
        self.assertEqual(res.status_code, 403)

    def test_whatsapp_webhook_post_message(self):
        """Test POST /webhook processes Meta message payload."""
        payload = create_simulated_webhook_payload(
            message_text="What is the fine for helmet?",
            sender_phone="94770002222",
            message_id="api_test_msg_001"
        )
        res = self.client.post("/webhook", json=payload)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "received")

    def test_api_chat_valid_traffic_law_query(self):
        """Test POST /api/chat with valid traffic query."""
        req_data = {"message": "What is the fine for driving without a helmet?"}
        res = self.client.post("/api/chat", json=req_data)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "success")
        self.assertTrue(data["verified"])
        self.assertIn("158(2)", data["answer"])
        self.assertIn("1,000", data["answer"])

    def test_api_chat_out_of_scope(self):
        """Test POST /api/chat with out-of-scope query."""
        req_data = {"message": "Can you give me a recipe for chocolate cake?"}
        res = self.client.post("/api/chat", json=req_data)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "out_of_scope")
        self.assertFalse(data["verified"])

    def test_api_categories(self):
        """Test GET /api/categories returns the 6 official categories."""
        res = self.client.get("/api/categories")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(len(data["categories"]), 6)

    def test_api_whatsapp_simulate(self):
        """Test POST /api/whatsapp/simulate returns answer for phone screen."""
        req_data = {"message": "beela car elawanna puluwanda?", "sender": "94771234567"}
        res = self.client.post("/api/whatsapp/simulate", json=req_data)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "success")
        self.assertIn("151", data["answer"])


if __name__ == "__main__":
    unittest.main()
