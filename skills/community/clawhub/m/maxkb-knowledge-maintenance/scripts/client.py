"""Shared MaxKB HTTP transport. Never follow redirects or retry uncertain writes."""

from dataclasses import dataclass, field
from http.client import HTTPException
import json
import mimetypes
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener
import uuid


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
FILE_ROUTES = {
    ("document", "split"): ("POST", "/document/split_by_file_ids"),
    ("document", "import"): ("POST", "/document/import"),
    ("image", "preview"): ("POST", "/document/image/preview"),
    ("image", "import"): ("PUT", "/document/image/batch_create"),
}
IMAGE_HELP = (
    "Use image import --file-id FILE_ID for standalone images. "
    "Check image list first. Preview with image preview --file-id FILE_ID."
)


class SkillError(Exception):
    """An actionable configuration, input, transport, or API error."""


@dataclass
class Config:
    api_base: str
    api_key: str = field(repr=False)
    workspace_id: str = ""
    knowledge_id: str = ""
    timeout: float = 60
    version: str = "auto"


@dataclass
class Plan:
    method: str
    path: str
    payload: dict | list | None = None
    query: dict = field(default_factory=dict)
    files: tuple[Path, ...] = ()
    requires_version: str | None = None


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # A redirected request must never forward a user key or silently change a write's method.
        return None


def multipart(files, fields):
    boundary = "maxkb-" + uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        for item in value if isinstance(value, list) else [value]:
            text = str(item).lower() if isinstance(item, bool) else str(item)
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{text}\r\n'.encode())
    for path in files:
        filename = re.sub(r'["\\\r\n]', "_", path.name)
        mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        parts.append(
            (
                f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\n'
                f"Content-Type: {mime}\r\n\r\n"
            ).encode()
        )
        parts.extend((path.read_bytes(), b"\r\n"))
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


class Client:
    def __init__(self, config):
        self.config = config
        self.opener = build_opener(NoRedirect())

    def url(self, plan):
        url = self.config.api_base + plan.path
        return url + ("?" + urlencode(plan.query) if plan.query else "")

    def resolve_version(self):
        if self.config.version != "auto":
            return self.config.version
        try:
            profile = self.execute(Plan("GET", "/profile"))
        except SkillError as exc:
            raise SkillError(
                f"Cannot detect MaxKB via GET /profile. Check MAXKB_API_BASE or set MAXKB_VERSION=v2 or v3. {exc}"
            ) from exc
        # Some installations append "-lts" or "-dev (build at ..., commit: ...)".
        raw = profile.get("version") if isinstance(profile, dict) else None
        match = re.match(r"^v?([23])(?:[.]\d+)*(?=$|[-+\s(])", raw.strip(), re.I) if isinstance(raw, str) else None
        if not match:
            raise SkillError(
                "Unknown MaxKB version in GET /profile. Verify the release and set MAXKB_VERSION=v2 or v3."
            )
        return "v" + match[1]

    def describe(self, plan):
        result = {"method": plan.method, "url": self.url(plan), "body": plan.payload}
        if plan.files:
            files = [{"path": str(p), "size": p.stat().st_size} for p in plan.files]
            if plan.path == "/oss/file":
                result["upload"] = files[0]
            else:
                result["files"] = files
        return result

    def execute(self, plan):
        # Hand-built plans can otherwise send the same uploaded files to guessed endpoints.
        route = re.fullmatch(r"/workspace/[^/]+/knowledge/[^/]+(/.*)", plan.path)
        if route:
            suffix = route[1].rstrip("/")
            if suffix in {"/image", "/document/image"} or suffix.startswith("/image/"):
                raise SkillError(IMAGE_HELP)
            if isinstance(plan.payload, dict) and "file_id_list" in plan.payload:
                if (plan.method, suffix) not in FILE_ROUTES.values():
                    raise SkillError(f"Unsupported file import request. {IMAGE_HELP}")
        headers = {"Accept": "application/json"}
        if plan.path != "/profile":
            headers["Authorization"] = f"Bearer {self.config.api_key}"
        body = None
        if plan.files:
            body, headers["Content-Type"] = multipart(plan.files, plan.payload or {})
        elif plan.payload is not None:
            body = json.dumps(plan.payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = Request(self.url(plan), data=body, headers=headers, method=plan.method)
        try:
            with self.opener.open(request, timeout=self.config.timeout) as response:
                raw = response.read()
        except HTTPError as exc:
            with exc:
                try:
                    error_body = exc.read()
                except (HTTPException, OSError):
                    error_body = b""
            message = ""
            try:
                error = json.loads(error_body)
                if isinstance(error, dict):
                    message = str(error.get("message", ""))[:1500]
            except (ValueError, UnicodeError):
                pass
            if 300 <= exc.code < 400:
                message = "Redirect refused; set MAXKB_API_BASE to the final admin API address"
            raise SkillError(
                f"HTTP {exc.code}: {message or 'Request failed'}; verify state before retrying writes"
            ) from exc
        except (URLError, OSError, HTTPException) as exc:
            raise SkillError(
                "Network request failed; no automatic retry. A write may have completed; query its state first"
            ) from exc
        try:
            result = json.loads(raw)
        except (ValueError, UnicodeError) as exc:
            raise SkillError(
                "Expected JSON from the admin API; verify API address and write state before retrying"
            ) from exc
        if not isinstance(result, dict) or "code" not in result:
            raise SkillError("Unexpected API envelope; expected code/message/data. Verify write state before retrying")
        if result["code"] != 200:
            raise SkillError(f"MaxKB code {result['code']}: {str(result.get('message', 'Request failed'))[:1500]}")
        if "data" not in result:
            raise SkillError("API returned no data field; verify write state before retrying")
        data = result["data"]
        if plan.files and plan.path == "/oss/file":
            match = re.fullmatch(r"\./oss/file/([0-9a-fA-F-]{36})", data or "") if isinstance(data, str) else None
            try:
                file_id = str(uuid.UUID(match[1])) if match else None
            except ValueError:
                file_id = None
            if not file_id:
                raise SkillError(
                    "Upload succeeded but its file ID could not be parsed; do not automatically upload again"
                )
            data = {"file_id": file_id, "file_url": data}
            if plan.files[0].suffix.lower() in IMAGE_EXTENSIONS:
                data["image_commands"] = {
                    "preview": f"image preview --file-id {file_id}",
                    "import": f"image import --file-id {file_id}",
                }
        return data
