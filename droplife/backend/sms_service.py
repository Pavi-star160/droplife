"""
SMS notification service for emergency blood requests.
Integrates with Twilio to send SMS and WhatsApp notifications to donors and hospitals.
"""

import os
from datetime import datetime
from typing import Optional, Tuple
import logging

logger = logging.getLogger(__name__)

# Try to import Twilio, but don't fail if not installed
try:
    from twilio.rest import Client
    TWILIO_AVAILABLE = True
except ImportError:
    TWILIO_AVAILABLE = False
    logger.warning("Twilio not installed. SMS/WhatsApp functionality disabled.")


class SMSService:
    """Service for sending SMS and WhatsApp notifications via Twilio."""

    def __init__(self):
        self.account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        self.auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        # may be sms or whatsapp prefixed
        self.from_number = os.getenv("TWILIO_PHONE_NUMBER") or os.getenv("TWILIO_WHATSAPP_NUMBER")
        # ensure we have at least one channel and credentials
        self.enabled = TWILIO_AVAILABLE and all([self.account_sid, self.auth_token, self.from_number])

        if TWILIO_AVAILABLE and self.enabled:
            self.client = Client(self.account_sid, self.auth_token)
        else:
            self.client = None

    def send_emergency_notification(self,
                                   phone_number: str,
                                   blood_group: str,
                                   hospital: str,
                                   units: int,
                                   location: str) -> Tuple[bool, Optional[str]]:
        """
        Send emergency blood request SMS notification to donor.
        This is kept for backward compatibility; use `send_whatsapp_message`
        when you want WhatsApp channel.
        """
        if not phone_number:
            return False, "Phone number is empty"
        message_text = (
            f"🩸 EMERGENCY BLOOD REQUEST 🩸\n"
            f"Blood Group: {blood_group}\n"
            f"Units: {units}\n"
            f"Hospital: {hospital}\n"
            f"Location: {location}\n"
            f"Please check your dashboard immediately!"
        )
        if not self.enabled:
            logger.info(f"SMS Service Disabled. Would send to {phone_number}: {message_text}")
            return True, "SMS_MOCK_SUCCESS"
        try:
            message = self.client.messages.create(
                body=message_text,
                from_=self.from_number,
                to=phone_number
            )
            logger.info(f"SMS sent successfully. SID: {message.sid}")
            return True, message.sid
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Failed to send SMS to {phone_number}: {error_msg}")
            return False, error_msg

    def send_whatsapp_message(self, phone_number: str, body: str) -> Tuple[bool, Optional[str]]:
        """
        Send a WhatsApp message via Twilio.

        The `from_number` must begin with "whatsapp:" (e.g. the sandbox number)
        and the `phone_number` should include country code (no prefix) or
        already be prefixed with "whatsapp:'.
        Returns (success, sid_or_error).
        """
        if not phone_number:
            return False, "Phone number is empty"
        if not self.enabled or not self.from_number.startswith("whatsapp:"):
            # mock mode when not configured
            logger.info(f"WhatsApp disabled. Would send to {phone_number}: {body}")
            return True, "WHATSAPP_MOCK_SUCCESS"
        to_addr = phone_number if phone_number.startswith("whatsapp:") else f"whatsapp:{phone_number}"
        try:
            message = self.client.messages.create(
                body=body,
                from_=self.from_number,
                to=to_addr
            )
            logger.info(f"WhatsApp sent successfully. SID: {message.sid}")
            return True, message.sid
        except Exception as e:
            err = str(e)
            logger.error(f"Failed to send WhatsApp to {phone_number}: {err}")
            return False, err

    def is_enabled(self) -> bool:
        """Check if Twilio service is enabled and configured."""
        return self.enabled


# Global SMS service instance
sms_service = SMSService()
