"""
scheduler.py
------------
APScheduler-based nightly pipeline for the superwise-drift-detection-skill.

Runs on a configurable cron schedule (default: 06:00 UTC daily).
  1. Fetches inference records from the model endpoint
  2. Ingests them into the Superwise inference dataset
  3. Checks drift via Superwise
  4. Logs the drift summary returned by skill.run()

Also exposes a Flask /run-check endpoint so OpenClaw can trigger a manual check
via HTTP POST (e.g., from a /drift_check chat command). The endpoint
requires `Authorization: Bearer <RUN_CHECK_TOKEN>` and is disabled entirely
if RUN_CHECK_TOKEN is not set. Only one check runs at a time, and manual
checks are limited to one per RUN_CHECK_MIN_INTERVAL_SEC (default 300).

Deploy to Render (or any host) using render.yaml.
"""

import hmac
import logging
import os
import threading
import time

from apscheduler.schedulers.background import BackgroundScheduler
from dotenv import load_dotenv
from flask import Flask, jsonify, request

from skill import run as skill_run

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

app = Flask(__name__)
scheduler = BackgroundScheduler()

CRON_HOUR = int(os.getenv("SCHEDULE_HOUR_UTC", "6"))
CRON_MINUTE = int(os.getenv("SCHEDULE_MINUTE_UTC", "0"))
RUN_CHECK_TOKEN = os.getenv("RUN_CHECK_TOKEN", "")
RUN_CHECK_MIN_INTERVAL_SEC = int(os.getenv("RUN_CHECK_MIN_INTERVAL_SEC", "300"))

# Shared by the nightly job and /run-check so two pipelines never overlap.
_run_lock = threading.Lock()
_last_manual_run = 0.0


def nightly_drift_check():
    """Scheduled job: run the full drift detection pipeline."""
    if not _run_lock.acquire(blocking=False):
        logger.warning("[scheduler] Nightly drift check skipped: a check is already running")
        return
    logger.info("[scheduler] Nightly drift check starting...")
    try:
        result = skill_run()
        logger.info(f"[scheduler] Done: {result}")
    except Exception as exc:
        logger.error(f"[scheduler] Pipeline failed: {exc}", exc_info=True)
    finally:
        _run_lock.release()


def _authorized() -> bool:
    if not RUN_CHECK_TOKEN:
        return False
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return False
    return hmac.compare_digest(header[len("Bearer "):].encode(), RUN_CHECK_TOKEN.encode())


@app.route("/run-check", methods=["POST"])
def run_check():
    """HTTP endpoint for OpenClaw to trigger a manual drift check."""
    global _last_manual_run
    if not RUN_CHECK_TOKEN:
        return jsonify({"status": "error", "message": "manual checks are disabled"}), 503
    if not _authorized():
        return jsonify({"status": "error", "message": "unauthorized"}), 401
    if time.monotonic() - _last_manual_run < RUN_CHECK_MIN_INTERVAL_SEC:
        return jsonify({"status": "error", "message": "rate limited"}), 429
    if not _run_lock.acquire(blocking=False):
        return jsonify({"status": "error", "message": "a check is already running"}), 409

    _last_manual_run = time.monotonic()
    logger.info("[scheduler] Manual /run-check triggered via HTTP")
    try:
        result = skill_run()
        return jsonify({"status": "ok", "result": result})
    except Exception as exc:
        # Full detail goes to the server log only; callers get a generic error.
        logger.error(f"[scheduler] /run-check failed: {exc}", exc_info=True)
        return jsonify({"status": "error", "message": "drift check failed; see server logs"}), 500
    finally:
        _run_lock.release()


@app.route("/health")
def health():
    return jsonify({"status": "healthy"})


if __name__ == "__main__":
    scheduler.add_job(
        nightly_drift_check,
        "cron",
        hour=CRON_HOUR,
        minute=CRON_MINUTE,
        id="drift_check",
    )
    scheduler.start()
    logger.info(
        f"[scheduler] Scheduled drift check at {CRON_HOUR:02d}:{CRON_MINUTE:02d} UTC daily"
    )

    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
