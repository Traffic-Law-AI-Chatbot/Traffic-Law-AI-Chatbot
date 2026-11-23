"""
Unit Tests for WhatsApp Cloud API Integration
Tests payload parsing, webhook verification, deduplication, and message formatting.
"""

import os
import sys
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)
sys.path.insert(0, os.path.join(PROJECT_ROOT, "whatsapp-integration"))

from parser import parse_whatsapp_webhook, deduplicator
from simulator import create_simulated_webhook_payload
from client import WhatsAppClient


class TestWhatsAppIntegration(unittest.TestCase):

    def test_create_and_parse_simulated_payload(self):
        """Test simulating Meta webhook payload and parsing it."""
        payload = create_simulated_webhook_payload(
            message_text="What is the fine for speeding?",
            sender_phone="94779876543",
            sender_name="Sunil Perera",
            message_id="test_msg_001"
        )
        parsed = parse_whatsapp_webhook(payload)
        self.assertEqual(len(parsed), 1)
        msg = parsed[0]
        self.assertEqual(msg["from"], "94779876543")
        self.assertEqual(msg["name"], "Sunil Perera")
        self.assertEqual(msg["text"], "What is the fine for speeding?")
        self.assertEqual(msg["message_id"], "test_msg_001")

    def test_message_deduplication(self):
        """Test that duplicate incoming message IDs are filtered out."""
        msg_id = "test_dup_unique_999"
        payload = create_simulated_webhook_payload(
            message_text="First delivery",
            message_id=msg_id
        )
        # First parse should succeed
        parsed1 = parse_whatsapp_webhook(payload)
        self.assertEqual(len(parsed1), 1)

        # Immediate second parse with same ID should be suppressed
        parsed2 = parse_whatsapp_webhook(payload)
        self.assertEqual(len(parsed2), 0)

    def test_client_simulation_mode(self):
        """Test that WhatsAppClient operates cleanly in test/simulated mode when unconfigured."""
        client = WhatsAppClient(phone_number_id="", access_token="")
        self.assertFalse(client.is_configured)
        
        result = client.send_text_message("94771234567", "Test alert")
        self.assertEqual(result["status"], "simulated")
        self.assertEqual(result["recipient"], "94771234567")

    def test_interactive_message_parsing(self):
        """Test parsing interactive button reply from WhatsApp."""
        interactive_payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "id": "12345",
                    "changes": [
                        {
                            "field": "messages",
                            "value": {
                                "messaging_product": "whatsapp",
                                "messages": [
                                    {
                                        "from": "94770001111",
                                        "id": "wamid.button_01",
                                        "timestamp": "1700000001",
                                        "type": "interactive",
                                        "interactive": {
                                            "type": "button_reply",
                                            "button_reply": {
                                                "id": "btn_helmet",
                                                "title": "Check Helmet Fine"
                                            }
                                        }
                                    }
                                ]
                            }
                        }
                    ]
                }
            ]
        }
        parsed = parse_whatsapp_webhook(interactive_payload)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["text"], "Check Helmet Fine")


if __name__ == "__main__":
    unittest.main()
