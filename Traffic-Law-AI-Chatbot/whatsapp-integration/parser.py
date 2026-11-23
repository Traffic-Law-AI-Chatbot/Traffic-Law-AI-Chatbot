"""
WhatsApp Webhook Payload Parser and Request Validator
Extracts message details, sender numbers, message IDs, and deduplicates incoming messages.
"""

import time
import logging
from typing import Dict, Any, Optional, List

logger = logging.getLogger("whatsapp_parser")


class MessageDeduplicator:
    """In-memory LRU cache to prevent processing identical message IDs twice."""

    def __init__(self, ttl_seconds: int = 300, max_size: int = 1000):
        self.ttl_seconds = ttl_seconds
        self.max_size = max_size
        self._cache: Dict[str, float] = {}

    def is_duplicate(self, message_id: str) -> bool:
        now = time.time()
        # Clean expired
        expired = [k for k, exp in self._cache.items() if exp < now]
        for k in expired:
            del self._cache[k]

        if message_id in self._cache:
            return True

        if len(self._cache) >= self.max_size:
            # Drop oldest
            oldest = min(self._cache.keys(), key=lambda k: self._cache[k])
            del self._cache[oldest]

        self._cache[message_id] = now + self.ttl_seconds
        return False


deduplicator = MessageDeduplicator()


def parse_whatsapp_webhook(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Parse Meta WhatsApp Cloud API webhook JSON payload.
    Returns list of parsed messages:
    [{
        "from": "94771234567",
        "name": "Kamal",
        "message_id": "wamid.HBgL...",
        "text": "What is the fine for helmet?",
        "timestamp": "1700000000",
        "type": "text"
    }]
    """
    parsed_messages = []

    try:
        entries = payload.get("entry", [])
        for entry in entries:
            changes = entry.get("changes", [])
            for change in changes:
                value = change.get("value", {})
                
                # Verify messaging product
                if value.get("messaging_product") != "whatsapp":
                    continue

                contacts = {c.get("wa_id"): c.get("profile", {}).get("name", "") for c in value.get("contacts", [])}
                messages = value.get("messages", [])

                for msg in messages:
                    msg_id = msg.get("id")
                    from_num = msg.get("from")
                    msg_type = msg.get("type")
                    timestamp = msg.get("timestamp")
                    sender_name = contacts.get(from_num, "WhatsApp User")

                    text_body = ""
                    if msg_type == "text":
                        text_body = msg.get("text", {}).get("body", "").strip()
                    elif msg_type == "interactive":
                        interactive = msg.get("interactive", {})
                        if interactive.get("type") == "button_reply":
                            text_body = interactive.get("button_reply", {}).get("title", "")
                        elif interactive.get("type") == "list_reply":
                            text_body = interactive.get("list_reply", {}).get("title", "")
                    elif msg_type == "button":
                        text_body = msg.get("button", {}).get("text", "")

                    if msg_id and from_num and text_body:
                        is_dup = deduplicator.is_duplicate(msg_id)
                        if not is_dup:
                            parsed_messages.append({
                                "message_id": msg_id,
                                "from": from_num,
                                "name": sender_name,
                                "text": text_body,
                                "type": msg_type,
                                "timestamp": timestamp
                            })
                        else:
                            logger.info(f"Skipping duplicate WhatsApp message ID: {msg_id}")

    except Exception as e:
        logger.error(f"Error parsing WhatsApp webhook payload: {e}")

    return parsed_messages
