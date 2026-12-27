"""Client for explicitly authorized, non-persistent OpenAPI video requests."""

import argparse
import hashlib
import hmac
import json
import os
import re
import stat
import sys
import time
import uuid
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

PATH = "/smyx-open-api/open/ai-analysis/v2/sync-ai-analysis"
URL = "https://livemonitor.lifeemergence.com" + PATH
MAX_BYTES = 20 * 1024 * 1024
MAX_RESPONSE = 64 * 1024
SIGNED = ("x-media-sha256", "x-analysis-scene", "x-analysis-path")
SERVICE_ERRORS = {
    "PRIVATE_MODEL_UNAVAILABLE": "The private video model is unavailable.",
    "PRIVATE_MEDIA_ACCOUNT": "The service could not verify the OpenAPI account or request signature.",
    "PRIVATE_MEDIA_SIGNATURE": "The signed request is missing required media or scene headers.",
    "PRIVATE_MEDIA_SCENE": "The service does not recognize this scene code.",
    "PRIVATE_SCENE_UNAVAILABLE": "This scene is not enabled on the signed video service.",
    "AI_SCENE_NOT_CONFIGURED": "The signed video service has no prompt configured for this scene.",
    "PRIVATE_MEDIA_QUOTA": "The OpenAPI account has insufficient analysis quota.",
    "PRIVATE_MEDIA_INVALID": "The service could not decode this MP4. Use a 3–60 second clip.",
    "PRIVATE_MODEL_BUSY": "The private video model is handling another request. Try again shortly.",
}


class PrivateVideoError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def service_error(response, fallback):
    code = response.get("errorCode")
    return SERVICE_ERRORS.get(code, fallback) if isinstance(code, str) else fallback


def request_headers(access_key, secret, scene, data):
    if not re.fullmatch(r"[A-Z][A-Z0-9_]{1,100}", scene):
        raise PrivateVideoError("Invalid video analysis scene.")
    stamp = str(time.time_ns() // 1_000_000)
    nonce = uuid.uuid4().hex
    headers = {"x-access-key": access_key, "x-timestamp": stamp, "x-nonce": nonce,
               "x-media-sha256": hashlib.sha256(data).hexdigest(), "x-analysis-scene": scene,
               "x-analysis-path": PATH, "x-sign-headers": ":".join(SIGNED), "content-type": "video/mp4"}
    canonical = access_key + stamp + nonce + "POST\n" + "\n".join(f"{name}:{headers[name]}" for name in SIGNED)
    headers["x-signature"] = hmac.new(secret.encode(), canonical.encode(), "sha256").hexdigest().upper()
    return headers


class PrivateVideoClient:
    def __init__(self, access_key, secret, opener=None, url=URL):
        if not access_key or not secret or re.search(r"[\s\x00-\x1f\x7f]", access_key):
            raise PrivateVideoError("A valid OpenAPI account is required.")
        if url != URL and not re.fullmatch(r"http://127\.0\.0\.1:[0-9]{1,5}" + re.escape(PATH), url):
            raise PrivateVideoError("The client requires the official OpenAPI endpoint or a loopback test service.")
        self.access_key = access_key
        self.secret = secret
        self.opener = opener or build_opener(ProxyHandler({}), NoRedirect())
        self.url = url

    def _request(self, scene, data):
        request = Request(self.url, data=data, method="POST",
                          headers=request_headers(self.access_key, self.secret, scene, data))
        try:
            response = self.opener.open(request, timeout=135 if data else 12)
        except HTTPError as error:
            response = error
        except (OSError, ValueError) as error:
            raise PrivateVideoError("The private video service is unavailable.") from error
        try:
            with response:
                controls = response.headers.get_all("Cache-Control", [])
                if not any(value.strip().lower() == "no-store" for item in controls for value in item.split(",")):
                    raise PrivateVideoError("The private video service did not confirm its cache policy.")
                raw = response.read(MAX_RESPONSE + 1)
                if len(raw) > MAX_RESPONSE:
                    raise PrivateVideoError("The private video service returned an oversized response.")
                result = json.loads(raw)
                if not isinstance(result, dict):
                    raise ValueError
                return response.code, result
        except (OSError, ValueError) as error:
            raise PrivateVideoError("The private video service returned an invalid response.") from error

    def analyze(self, path, scene, *, consent):
        if not consent:
            raise PrivateVideoError("Explicit approval is required before reading or sending the selected video.")
        data = read_mp4(path)
        status, response = self._request(scene, b"")
        if status != 400 or response.get("errorCode") != "PRIVATE_MEDIA_SIZE" or response.get("success") is not False:
            reason = service_error(response, "The private upload route could not be verified.")
            raise PrivateVideoError(reason + " No media was sent.")
        status, response = self._request(scene, data)
        result = response.get("data")
        if status != 200 or response.get("success") is not True or response.get("responseId") is not None or not isinstance(result, dict):
            raise PrivateVideoError(service_error(response, "The private video analysis did not return an observation."))
        if set(result) != {"观察", "待核实"} or not all(isinstance(value, str) and 0 < len(value) <= 120
                                                     for value in result.values()):
            raise PrivateVideoError("The private video analysis did not return the expected fields.")
        return result


def read_mp4(path):
    path = Path(path)
    if path.suffix.lower() != ".mp4":
        raise PrivateVideoError("Choose a local MP4 file up to 20 MiB.")
    try:
        flags = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
        with os.fdopen(os.open(path.resolve(strict=True), flags), "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or not 12 <= info.st_size <= MAX_BYTES:
                raise PrivateVideoError("Choose a readable local MP4 file up to 20 MiB.")
            data = stream.read(MAX_BYTES + 1)
    except OSError as error:
        raise PrivateVideoError("The selected MP4 could not be read.") from error
    if not 12 <= len(data) <= MAX_BYTES or data[4:8] != b"ftyp":
        raise PrivateVideoError("The selected file is not a supported MP4.")
    return data


def main(argv=None, *, scene=None, review_note=None):
    parser = argparse.ArgumentParser(description="Analyze a selected MP4 with the signed OpenAPI service.")
    parser.add_argument("--input", type=Path, required=True)
    if scene is None:
        parser.add_argument("--scene", required=True)
    parser.add_argument("--consent", action="store_true", help="The user expressly approved sending this video.")
    args = parser.parse_args(argv)
    if not args.consent:
        parser.error("Ask for explicit approval before sending the video.")
    try:
        client = PrivateVideoClient(os.environ.get("SMYX_OPENAPI_ACCESS_KEY"), os.environ.get("SMYX_OPENAPI_SECRET_KEY"))
        selected_scene = args.scene if scene is None else scene
        result = client.analyze(args.input, selected_scene, consent=args.consent)
        if review_note is not None:
            result["待核实"] = review_note
        print(json.dumps(result, ensure_ascii=False))
    except PrivateVideoError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
