"""
Module: lead_qualifier_engine.py
Author: EMP-16 (Backend & API Developer)
Project: Instant AI Lead Qualifier & Meeting Booker (Enterprise Edition)
Company: Vexora AI / Agensi.io Standard
Description: Production-grade BANT scoring engine with type safety, robust error handling,
             Hot/Warm/Cold classification, and structured CSV/JSON outputs. Strictly $0.00 zero-cost (stdlib only).
"""

import os
import sys
import csv
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

# Configure logging following strict observability rules (no secret exposure, structured formatting)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] EMP-16-ENGINE: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

class LeadQualifierEngine:
    """
    Evaluates incoming lead payloads against the BANT framework (Budget, Authority, Need, Timeline),
    computes a deterministic 0-100 score, assigns a classification (Hot, Warm, Cold),
    and generates structured outputs.
    """

    def __init__(self) -> None:
        # BANT Maximum Weights totaling 100 points
        self.WEIGHTS = {
            "need": 35,
            "budget": 30,
            "authority": 20,
            "timeline": 15
        }

    def _score_need(self, need_text: str) -> float:
        """Evaluates the Need (Pain point severity & alignment)."""
        if not need_text or not isinstance(need_text, str):
            return 0.0
        text = need_text.lower()
        if any(kw in text for kw in ["urgent", "critical", "bleeding", "high volume", "manual bottleneck", "scaling fast"]):
            return float(self.WEIGHTS["need"])
        elif any(kw in text for kw in ["exploring", "improving", "curious", "moderating"]):
            return float(self.WEIGHTS["need"]) * 0.6
        return float(self.WEIGHTS["need"]) * 0.3

    def _score_budget(self, budget_val: Any) -> float:
        """Evaluates the Budget capacity."""
        if budget_val is None:
            return 0.0
        
        # Handle numeric budget
        if isinstance(budget_val, (int, float)):
            if budget_val >= 1500:
                return float(self.WEIGHTS["budget"])
            elif budget_val >= 500:
                return float(self.WEIGHTS["budget"]) * 0.7
            elif budget_val > 0:
                return float(self.WEIGHTS["budget"]) * 0.3
            return 0.0

        # Handle string budget representation
        if isinstance(budget_val, str):
            text = budget_val.lower()
            if any(kw in text for kw in ["enterprise", "unlimited", "2000", "1500", "high"]):
                return float(self.WEIGHTS["budget"])
            elif any(kw in text for kw in ["500", "1000", "growth", "standard"]):
                return float(self.WEIGHTS["budget"]) * 0.7
            elif any(kw in text for kw in ["low", "bootstrap", "free", "trial"]):
                return float(self.WEIGHTS["budget"]) * 0.2
        return 10.0

    def _score_authority(self, authority_val: Any) -> float:
        """Evaluates Decision-Making Authority."""
        if not authority_val:
            return float(self.WEIGHTS["authority"]) * 0.4
        
        if isinstance(authority_val, bool):
            return float(self.WEIGHTS["authority"]) if authority_val else float(self.WEIGHTS["authority"]) * 0.5

        if isinstance(authority_val, str):
            text = authority_val.lower()
            if any(kw in text for kw in ["owner", "founder", "ceo", "decision maker", "director", "head"]):
                return float(self.WEIGHTS["authority"])
            elif any(kw in text for kw in ["manager", "lead", "evaluating"]):
                return float(self.WEIGHTS["authority"]) * 0.7
            elif any(kw in text for kw in ["influencer", "assistant", "researcher"]):
                return float(self.WEIGHTS["authority"]) * 0.4
        return float(self.WEIGHTS["authority"]) * 0.5

    def _score_timeline(self, timeline_val: str) -> float:
        """Evaluates Purchase Urgency / Timeline."""
        if not timeline_val or not isinstance(timeline_val, str):
            return float(self.WEIGHTS["timeline"]) * 0.3
        
        text = timeline_val.lower()
        if any(kw in text for kw in ["immediate", "now", "this week", "asap", "7 days"]):
            return float(self.WEIGHTS["timeline"])
        elif any(kw in text for kw in ["month", "30 days", "soon"]):
            return float(self.WEIGHTS["timeline"]) * 0.7
        elif any(kw in text for kw in ["quarter", "months", "next year", "later"]):
            return float(self.WEIGHTS["timeline"]) * 0.3
        return float(self.WEIGHTS["timeline"]) * 0.4

    def evaluate_lead(self, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Takes raw lead dictionary, calculates BANT score (0-100), and classifies the lead.
        
        Expected keys in lead_data:
            - lead_id (str)
            - name (str)
            - company (str)
            - channel (str)
            - need (str)
            - budget (Union[int, float, str])
            - authority (Union[bool, str])
            - timeline (str)
        """
        try:
            # Input validation & sanitization
            lead_id = str(lead_data.get("lead_id", "UNKNOWN_ID"))
            name = str(lead_data.get("name", "Anonymous"))
            company = str(lead_data.get("company", "Unknown Corp"))
            channel = str(lead_data.get("channel", "Web Chat"))

            # Calculate individual component scores
            need_score = self._score_need(lead_data.get("need", ""))
            budget_score = self._score_budget(lead_data.get("budget", 0))
            authority_score = self._score_authority(lead_data.get("authority", ""))
            timeline_score = self._score_timeline(lead_data.get("timeline", ""))

            # Aggregate total score
            total_score = round(need_score + budget_score + authority_score + timeline_score, 2)
            total_score = max(0.0, min(100.0, total_score)) # Clamp between 0 and 100

            # Classification logic
            if total_score >= 80.0:
                classification = "Hot"
                action_item = "Instant Calendar Booking Link Dispatched + Priority SDR Handoff"
            elif total_score >= 50.0:
                classification = "Warm"
                action_item = "Nurture Sequence Triggered + Follow-up in 24 Hours"
            else:
                classification = "Cold"
                action_item = "Automated Educational Newsletter / Low-Priority Retargeting"

            result = {
                "lead_id": lead_id,
                "name": name,
                "company": company,
                "channel": channel,
                "bant_breakdown": {
                    "need_score": need_score,
                    "budget_score": budget_score,
                    "authority_score": authority_score,
                    "timeline_score": timeline_score
                },
                "total_score": total_score,
                "classification": classification,
                "action_item": action_item,
                "evaluated_at": datetime.utcnow().isoformat() + "Z"
            }
            logger.info(f"Successfully evaluated Lead ID {lead_id} ({name}): Score={total_score}, Class={classification}")
            return result

        except Exception as e:
            logger.error(f"Error evaluating lead payload: {e}")
            return {
                "lead_id": lead_data.get("lead_id", "ERROR_ID"),
                "error": str(e),
                "total_score": 0.0,
                "classification": "Cold",
                "action_item": "Manual Review Required Due to Processing Exception",
                "evaluated_at": datetime.utcnow().isoformat() + "Z"
            }

def process_batch_leads(input_json_path: str, output_dir: str) -> None:
    """
    Reads a batch of leads from a JSON file, processes each through the engine,
    and writes results to both JSON and CSV formats in the designated output directory.
    """
    try:
        if not os.path.exists(input_json_path):
            logger.warning(f"Input file not found at {input_json_path}. Creating sample evaluation dataset.")
            os.makedirs(os.path.dirname(input_json_path), exist_ok=True)
            sample_data = [
                {
                    "lead_id": "LEAD-1001",
                    "name": "Dr. Aris Thorne",
                    "company": "Thorne Dental Care",
                    "channel": "WhatsApp",
                    "need": "Urgent need to eliminate missed patient calls and automate booking 24/7.",
                    "budget": 1500,
                    "authority": "Owner / Principal Dentist",
                    "timeline": "Immediate (This week)"
                },
                {
                    "lead_id": "LEAD-1002",
                    "name": "Sarah Jenkins",
                    "company": "Apex Real Estate",
                    "channel": "Web Chat",
                    "need": "Looking to improve lead response time for property inquiries.",
                    "budget": "500-1000/mo",
                    "authority": "Marketing Manager",
                    "timeline": "Within 30 days"
                },
                {
                    "lead_id": "LEAD-1003",
                    "name": "John Doe",
                    "company": "Side Hustle Coaching",
                    "channel": "Email",
                    "need": "Just curious about pricing.",
                    "budget": "Free / Trial",
                    "authority": "Solo Entrepreneur",
                    "timeline": "Next year"
                }
            ]
            with open(input_json_path, "w", encoding="utf-8") as f:
                json.dump(sample_data, f, indent=2)

        with open(input_json_path, "r", encoding="utf-8") as f:
            leads: List[Dict[str, Any]] = json.load(f)

        engine = LeadQualifierEngine()
        results: List[Dict[str, Any]] = [engine.evaluate_lead(lead) for lead in leads]

        os.makedirs(output_dir, exist_ok=True)
        
        # Save JSON Output
        json_out_path = os.path.join(output_dir, "qualified_leads_output.json")
        with open(json_out_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)
        logger.info(f"Saved JSON results to {json_out_path}")

        # Save CSV Output
        csv_out_path = os.path.join(output_dir, "qualified_leads_output.csv")
        csv_columns = [
            "lead_id", "name", "company", "channel", 
            "total_score", "classification", "action_item", "evaluated_at"
        ]
        
        with open(csv_out_path, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=csv_columns)
            writer.writeheader()
            for res in results:
                flat_row = {
                    "lead_id": res.get("lead_id"),
                    "name": res.get("name"),
                    "company": res.get("company"),
                    "channel": res.get("channel"),
                    "total_score": res.get("total_score"),
                    "classification": res.get("classification"),
                    "action_item": res.get("action_item"),
                    "evaluated_at": res.get("evaluated_at")
                }
                writer.writerow(flat_row)
        logger.info(f"Saved CSV results to {csv_out_path}")

    except Exception as e:
        logger.error(f"Critical error during batch lead processing: {e}")
        sys.exit(1)

if __name__ == "__main__":
    target_output_dir = "outputs/products/01_lead_qualifier"
    sample_input_file = os.path.join(target_output_dir, "sample_leads.json")
    process_batch_leads(sample_input_file, target_output_dir)
