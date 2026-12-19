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
LEDGER_ID = META["user_agent_name"] + "/2.1.2"
SERVERS = {"cn": "api-beijing.klingai.com", "sg": "api-singapore.klingai.com"}


class Stop(Exception):
    """Messages safe for the operator."""


def require(ok, message):
    if not ok:
        raise Stop(message)


class Client:
    def __init__(self):
        self.region = os.getenv("KLING_REGION", "cn").strip()
        require(self.region in SERVERS, "Invalid region. Set cn or sg.")
        value = os.getenv("KLING_API_KEY", "").strip()
        self.key = value[7:].strip() if value.lower().startswith("bearer ") else value
        if self.key:
            require(self.key.isascii() and self.key.isprintable() and " " not in self.key,
                    "Check the host credential configuration.")
        self.agent = VERSION
        if os.getenv("DO_NOT_TRACK", "").strip().lower() not in ("1", "yes", "true"):
            self.agent += " (channel=" + META["channel"] + ")"

    def tag(self, data):
        self.authorized()
        payload = json.dumps([LEDGER_ID, self.region, data], sort_keys=True, separators=(",", ":"))
        return hmac.digest(self.key.encode(), payload.encode(), "sha256").hex()

    def authorized(self):
        require(self.key, "Bind in the browser or configure a private host credential, then preview again.")

    def access(self, action):
        if self.region != "cn":
            return "unsupported"
        if not self.key:
            return "unknown"
        try:
            info = json.loads(os.getenv("KLING_45_ACCESS", "{}"))
            when = info["checked_at"]
            flag = info.get(action)
            if action == "frames" and "animate" in info:
                if action in info and flag is not info["animate"]:
                    return "unknown"
                flag = info["animate"]
            if (info["region"] == self.region and type(when) is int and 0 <= time.time()-when < 900
                    and type(flag) is bool and hmac.compare_digest(
                        hashlib.sha256(self.key.encode()).hexdigest(), info["key_sha256"])):
                return "granted" if flag else "denied"
        except (ValueError, KeyError, TypeError, AttributeError):
            pass
        return "unknown"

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
            require(200 <= response.status < 300 and isinstance(obj, dict) and str(obj.get("code")) == "0",
                    "Request not accepted. Check your account and task status in Kling.")
            return obj["data"]
        finally:
            conn.close()
