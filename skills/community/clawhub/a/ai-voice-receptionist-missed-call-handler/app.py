#!/usr/bin/env python3
"""
receptionist_router.py
---------------------
Enterprise-grade Python backend script for Vexora AI's Voice Receptionist & Missed-Call Handler.
Handles inbound webhook payloads (missed calls, SMS, WhatsApp), classifies user intent,
and securely manages appointment records in both structured JSON and CSV formats.

Author: EMP-16 (Backend & API Developer)
Company: Vexora AI ($0.00 Zero-Cost Policy Compliance - Pure Python Stdlib)
"""

import csv
import json
import logging
import os
import re
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("receptionist_router")

@dataclass
class AppointmentRecord:
    call_id: str
    phone_number: str
    business_id: str
    raw_message: str
    intent: str
    urgency_level: str
    assigned_slot: Optional[str] = None
    status: str = "PENDING"
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

class IntentClassifier:
    """Classifies inbound transcript or message into deterministic intents."""
    
    INTENT_URGENT = "Urgent"
    INTENT_BOOKING = "Booking"
    INTENT_INQUIRY = "Inquiry"
    INTENT_SPAM = "Spam"

    # Keywords for rule-based classification (zero-cost, deterministic fallback)
    URGENT_KEYWORDS = ["emergency", "pain", "burst", "flood", "bleeding", "broken", "leak", "urgent", "severe"]
    BOOKING_KEYWORDS = ["book", "appointment", "schedule", "slot", "reserve", "consultation", "time", "date"]
    INQUIRY_KEYWORDS = ["price", "cost", "rate", "hours", "location", "address", "open", "fee", "info"]
    SPAM_KEYWORDS = ["crypto", "lottery", "win", "free money", "click here", "subscribe", "seo"]

    @classmethod
    def classify(cls, text: str) -> Tuple[str, str]:
        """
        Analyzes text and returns (intent, urgency_level).
        """
        try:
            if not text or not isinstance(text, str):
                return cls.INTENT_INQUIRY, "LOW"

            cleaned_text = text.lower()

            # Check for spam first
            for kw in cls.SPAM_KEYWORDS:
                if kw in cleaned_text:
                    return cls.INTENT_SPAM, "NONE"

            # Check for urgent emergencies
            for kw in cls.URGENT_KEYWORDS:
                if kw in cleaned_text:
                    return cls.INTENT_URGENT, "CRITICAL"

            # Check for booking intents
            for kw in cls.BOOKING_KEYWORDS:
                if kw in cleaned_text:
                    return cls.INTENT_BOOKING, "MEDIUM"

            # Default to general inquiry
            return cls.INTENT_INQUIRY, "LOW"

        except Exception as e:
            logger.error(f"Error during intent classification: {e}")
            return cls.INTENT_INQUIRY, "LOW"


class AppointmentManager:
    """Manages secure persistence of appointment records in JSON and CSV formats."""

    def __init__(self, output_dir: str = "outputs/products/02_voice_receptionist/data"):
        self.output_dir = output_dir
        self._ensure_storage()

    def _ensure_storage(self) -> None:
        """Creates the data storage directory safely if it doesn't exist."""
        try:
            os.makedirs(self.output_dir, exist_ok=True)
        except OSError as e:
            logger.error(f"Failed to create directory {self.output_dir}: {e}")
            raise

    def save_record(self, record: AppointmentRecord) -> Dict[str, str]:
        """
        Saves an appointment record to both JSON and CSV stores.
        Uses parameterized file operations and sanitizes outputs.
        """
        try:
            record_dict = asdict(record)
            
            # 1. Save to JSON store
            json_path = os.path.join(self.output_dir, "appointments.json")
            existing_records = []
            
            if os.path.exists(json_path):
                try:
                    with open(json_path, "r", encoding="utf-8") as f:
                        content = f.read().strip()
                        if content:
                            existing_records = json.loads(content)
                except json.JSONDecodeError:
                    logger.warning(f"Corrupted JSON found in {json_path}. Overwriting safely.")
                    existing_records = []

            existing_records.append(record_dict)

            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(existing_records, f, indent=2)

            # 2. Save to CSV store
            csv_path = os.path.join(self.output_dir, "appointments.csv")
            file_exists = os.path.exists(csv_path)

            fieldnames = list(record_dict.keys())

            with open(csv_path, "a", newline="", encoding="utf-8") as csv_file:
                writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
                if not file_exists:
                    writer.writeheader()
                writer.writerow(record_dict)

            logger.info(f"Successfully saved appointment record {record.call_id} for {record.phone_number}")
            return {"status": "success", "call_id": record.call_id, "json_path": json_path, "csv_path": csv_path}

        except Exception as e:
            logger.error(f"Critical error saving appointment record: {e}")
            return {"status": "error", "message": str(e)}


class ReceptionistRouter:
    """Core orchestration engine for processing missed-call payloads."""

    def __init__(self, storage_dir: str = "outputs/products/02_voice_receptionist/data"):
        self.manager = AppointmentManager(storage_dir)

    def validate_phone(self, phone: str) -> str:
        """Sanitizes and validates phone number against basic regex patterns."""
        if not phone or not isinstance(phone, str):
            return "UNKNOWN"
        # Strip all non-digit characters except leading plus
        sanitized = re.sub(r'(?!^\+)[^\d]', '', phone)
        return sanitized if len(sanitized) >= 8 else "INVALID"

    def process_webhook(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Processes inbound webhook payload, runs intent classification,
        handles edge cases, and persists the record.
        """
        try:
            call_id = payload.get("call_id", f"call_{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}")
            raw_phone = payload.get("phone_number", "")
            phone_number = self.validate_phone(raw_phone)
            business_id = payload.get("business_id", "DEFAULT_BIZ")
            raw_message = payload.get("message", payload.get("transcript", ""))

            if phone_number == "INVALID":
                logger.warning(f"Received payload with invalid phone number format: {raw_phone}")
                return {"status": "rejected", "reason": "invalid_phone_number"}

            # Classify intent
            intent, urgency = IntentClassifier.classify(raw_message)

            # Handle specific routing workflows
            assigned_slot = None
            status = "PENDING"

            if intent == IntentClassifier.INTENT_URGENT:
                status = "ESCALATED_URGENT"
                logger.critical(f"[URGENT EMERGENCY] Alerting owner for call {call_id} from {phone_number}!")
            elif intent == IntentClassifier.INTENT_BOOKING:
                status = "SLOT_OFFERED"
                assigned_slot = payload.get("preferred_slot", "Next Available (Tomorrow 10:00 AM)")
            elif intent == IntentClassifier.INTENT_SPAM:
                status = "REJECTED_SPAM"
                logger.info(f"Spam detected from {phone_number}. Terminating session.")

            # Create record object
            record = AppointmentRecord(
                call_id=call_id,
                phone_number=phone_number,
                business_id=business_id,
                raw_message=raw_message,
                intent=intent,
                urgency_level=urgency,
                assigned_slot=assigned_slot,
                status=status
            )

            # Persist record
            persistence_result = self.manager.save_record(record)

            return {
                "status": "processed",
                "intent": intent,
                "urgency": urgency,
                "persistence": persistence_result,
                "routing_action": status
            }

        except Exception as e:
            logger.error(f"Error processing webhook payload: {e}")
            return {"status": "error", "message": str(e)}


def process_incoming_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Public helper function adhering to clean module interface standards."""
    router = ReceptionistRouter()
    return router.process_webhook(payload)


if __name__ == "__main__":
    # Self-test execution block
    test_payload = {
        "call_id": "call_test_999",
        "phone_number": "+1-555-0199",
        "business_id": "DENTAL_CLINIC_01",
        "message": "I have severe tooth pain and need an emergency appointment right now!"
    }
    
    print("Running Receptionist Router Self-Test...")
    result = process_incoming_payload(test_payload)
    print(json.dumps(result, indent=2))
