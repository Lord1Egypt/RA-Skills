"""Small loopback-only HTTP client; never uses proxies or follows redirects."""
import http.client
import ipaddress
import json
import re
from urllib.parse import urlsplit

LIMIT = 4 * 1024 * 1024


def endpoint(url):
    if not isinstance(url, str) or not url or any(ord(c) <= 32 for c in url):
        raise ValueError("Use an explicit HTTP loopback address.")
    try:
        p = urlsplit(url)
        host = "127.0.0.1" if p.hostname == "localhost" else p.hostname
        ip = ipaddress.ip_address(host or "")
        if (p.scheme != "http" or not ip.is_loopback or p.username is not None
                or p.password is not None or p.port is None or not p.port
                or p.path not in ("", "/") or "?" in url or "#" in url):
            raise ValueError
    except ValueError:
        raise ValueError("Use http://127.0.0.1:PORT or http://[::1]:PORT.") from None
    return str(ip), p.port


def model_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9._/-]+(?::[A-Za-z0-9._-]+)?", value):
        raise ValueError("Use an exact model ID shown by the local server.")
    if value.lower().endswith(("-cloud", ":cloud")) or value.lower().startswith("ollama.com/"):
        raise ValueError("Cloud model IDs are not supported.")
    return value


def request(url, path, timeout=5, payload=None, token=None):
    host, port = endpoint(url)
    if path not in ("/api/version", "/api/tags", "/api/ps", "/v1/models", "/api/generate"):
        raise ValueError("Unapproved endpoint.")
    if (path == "/api/generate") != (payload is not None):
        raise ValueError("Unexpected request type.")
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
    headers = {"Accept": "application/json"}
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload).encode("utf-8")
    if token:
        headers["Authorization"] = "Bearer " + token
    try:
        conn.request("POST" if body is not None else "GET", path, body, headers)
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"Local service returned HTTP {response.status}.")
        data = response.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError("Local response exceeded size limit.")
        result = json.loads(data)
        if not isinstance(result, dict):
            raise ValueError("Unexpected local response format.")
        return result
    except (OSError, http.client.HTTPException, UnicodeError, json.JSONDecodeError):
        raise ValueError("Local service unreachable or returned invalid JSON.") from None
    finally:
        conn.close()


def local_ollama_model(catalog, requested):
    model_id(requested)
    exact = requested if ":" in requested else requested + ":latest"
    entries = catalog.get("models")
    if not isinstance(entries, list):
        raise ValueError("Unexpected Ollama catalog.")
    for entry in entries:
        if not isinstance(entry, dict) or exact not in (entry.get("name"), entry.get("model")):
            continue
        if entry.get("remote_host") or entry.get("remote_model"):
            raise ValueError("Remote-backed Ollama models are not allowed.")
        digest = entry.get("digest")
        size = entry.get("size")
        if (not isinstance(digest, str) or not re.fullmatch(r"(?:sha256:)?[0-9a-f]{64}", digest)
                or type(size) is not int or size <= 0):
            raise ValueError("No verifiable local-model catalog entry.")
        return exact, digest
    raise ValueError("Model not in Ollama's installed catalog; no download was attempted.")
