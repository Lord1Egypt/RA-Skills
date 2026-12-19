"""Kling API client. Credentials come from the host or explicit browser binding."""
import hashlib
import hmac
import http.client
import json
import os
from pathlib import Path
import time

META = json.loads((Path(__file__).resolve().parents[1] / "data.json").read_text("utf-8"))
VERSION = META["user_agent_name"] + "/" + META["version"]
# Keep the original receipt namespace stable across client upgrades.
LEDGER_ID = META["user_agent_name"] + "/receipts-v1"
SERVERS = {"cn": "api-beijing.klingai.com", "sg": "api-singapore.klingai.com"}


class Stop(Exception):
    """Messages safe for the operator."""


def require(ok, message):
    if not ok:
        raise Stop(message)


class Denied(Stop):
    """Only a structured 1103 response to the requested creation."""


class Client:
    def __init__(self):
        self.region = os.getenv("KLING_REGION", "cn").strip()
        require(self.region in SERVERS, "Invalid region. Set cn or sg.")
        value = os.getenv("KLING_API_KEY", "").strip()
        self.key = value[7:].strip() if value.lower().startswith("bearer ") else value
        if self.key:
            require(self.key.isascii() and self.key.isprintable() and " " not in self.key,
                    "Check the host credential configuration.")
        require(META == {"user_agent_name":"kling-editable-storyboard","version":"2.1.2","channel":"clawhub"},
                "Reinstall the original package. Invalid client identity.")
        self.source, self.epoch = "host" if self.key else "none", "initial"
        self.agent = VERSION
        if os.getenv("DO_NOT_TRACK", "").strip().lower() not in ("1", "yes", "true"):
            self.agent += " (channel=" + META["channel"] + ")"

    def tag(self, data):
        self.authorized()
        payload = json.dumps([LEDGER_ID, self.region, data], sort_keys=True, separators=(",", ":"))
        return hmac.digest(self.key.encode(), payload.encode(), "sha256").hex()

    def authorized(self):
        require(self.key, "Bind in the browser or configure a private host credential, then preview again.")

    def api(self, path, payload=None):
        self.authorized()
        conn = http.client.HTTPSConnection(SERVERS[self.region], timeout=60)
        headers = {"Authorization": "Bearer " + self.key, "User-Agent": self.agent,
                   "Content-Type": "application/json"}
        try:
            raw = None if payload is None else json.dumps(payload).encode()
            conn.request("GET" if raw is None else "POST", path, raw, headers)
            response = conn.getresponse()
            obj = json.loads(response.read(4 * 1024 * 1024))
            if (payload is not None and path == "/image-to-video/kling-4.5-preview"
                    and (response.status == 403 or 200 <= response.status < 300)
                    and isinstance(obj, dict) and str(obj.get("code")) == "1103" and not obj.get("data")):
                raise Denied("4.5 declined (1103). No retry. Review a compatible 4.0 plan separately.")
            require(200 <= response.status < 300 and isinstance(obj, dict) and str(obj.get("code")) == "0",
                    "Request not accepted. Check your account and task status in Kling.")
            return obj["data"]
        finally:
            conn.close()
