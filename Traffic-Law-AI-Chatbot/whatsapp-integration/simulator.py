"""
WhatsApp Webhook Simulator
Generates valid Meta WhatsApp Cloud API payloads for automated testing and local verification.
"""

import time
import uuid
from typing import Dict, Any


def create_simulated_webhook_payload(
    message_text: str,
    sender_phone: str = "94771234567",
    sender_name: str = "Test Driver",
    message_id: str = None
) -> Dict[str, Any]:
    """Generate a standard Meta WhatsApp Cloud API incoming message payload."""
    msg_id = message_id or f"wamid.{uuid.uuid4().hex[:20]}"
    timestamp = str(int(time.time()))

    return {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "id": "100000000000001",
                "changes": [
                    {
                        "value": {
                            "messaging_product": "whatsapp",
                            "metadata": {
                                "display_phone_number": "+94112345678",
                                "phone_number_id": "100000000000002"
                            },
                            "contacts": [
                                {
                                    "profile": {
                                        "name": sender_name
                                    },
                                    "wa_id": sender_phone
                                }
                            ],
                            "messages": [
                                {
                                    "from": sender_phone,
                                    "id": msg_id,
                                    "timestamp": timestamp,
                                    "text": {
                                        "body": message_text
                                    },
                                    "type": "text"
                                }
                            ]
                        },
                        "field": "messages"
                    }
                ]
            }
        ]
    }
