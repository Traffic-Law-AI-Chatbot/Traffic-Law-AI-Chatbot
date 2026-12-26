"""
WhatsApp Cloud API Client
Handles sending WhatsApp text messages, interactive messages, and status callbacks.
"""

import os
import logging
from typing import Dict, Any, Optional
import requests

logger = logging.getLogger("whatsapp_client")

GRAPH_API_VERSION = "v21.0"
BASE_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}"


class WhatsAppClient:
    """Client for Meta WhatsApp Cloud API."""

    def __init__(
        self,
        phone_number_id: Optional[str] = None,
        access_token: Optional[str] = None
    ):
        self.phone_number_id = (
            os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
            if phone_number_id is None
            else phone_number_id
        )
        self.access_token = (
            os.getenv("WHATSAPP_TOKEN", "")
            if access_token is None
            else access_token
        )

    @property
    def is_configured(self) -> bool:
        """Check whether credentials are provided and not placeholders."""
        return bool(
            self.phone_number_id and
            self.access_token and
            not self.access_token.startswith("your_") and
            not self.phone_number_id.startswith("your_")
        )

    def send_text_message(
        self,
        recipient_phone: str,
        message_text: str,
        preview_url: bool = False
    ) -> Dict[str, Any]:
        """
        Send a plain or formatted text message via WhatsApp Cloud API.
        Formats markdown bold/italics suitable for WhatsApp.
        """
        # WhatsApp limits text body to 4096 characters
        if len(message_text) > 4000:
            message_text = message_text[:3990] + "\n\n...[Content truncated]"

        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": recipient_phone,
            "type": "text",
            "text": {
                "preview_url": preview_url,
                "body": message_text
            }
        }

        if not self.is_configured:
            logger.info(
                f"[SIMULATED WHATSAPP OUTGOING] To: {recipient_phone}\n"
                f"Content:\n{message_text}\n"
                f"(Credentials not configured in .env, logged in test mode)"
            )
            return {
                "status": "simulated",
                "recipient": recipient_phone,
                "message": message_text,
                "note": "WhatsApp Cloud API credentials not configured; simulated successfully."
            }

        url = f"{BASE_URL}/{self.phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }

        try:
            response = requests.post(url, json=payload, headers=headers, timeout=10)
            data = response.json()
            if response.status_code in [200, 201]:
                logger.info(f"WhatsApp message successfully sent to {recipient_phone}: {data}")
                return {"status": "success", "data": data}
            else:
                logger.error(f"WhatsApp API error ({response.status_code}): {data}")
                return {"status": "error", "error": data, "code": response.status_code}
        except requests.RequestException as e:
            logger.error(f"Failed to connect to WhatsApp Cloud API: {e}")
            return {"status": "network_error", "error": str(e)}

    def mark_as_read(self, message_id: str) -> bool:
        """Mark incoming user message as read."""
        if not self.is_configured:
            return True

        url = f"{BASE_URL}/{self.phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
        payload = {
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": message_id
        }
        try:
            res = requests.post(url, json=payload, headers=headers, timeout=5)
            return res.status_code in [200, 201]
        except Exception:
            return False
