"""
skill.py
--------
OpenClaw skill: Sentinel CUSTOM_PROVIDERS Redaction Check

Checks that Sentinel's PII/secret guardrails apply on a CUSTOM_PROVIDERS
route to a self-hosted OpenAI-compatible backend (vLLM, TGI, Ollama, or
anything else that speaks the /v1/chat/completions shape) -- not just
Sentinel's first-party Anthropic/OpenAI/Google routes.

How this skill fits into OpenClaw:
  - The user runs a self-hosted OpenAI-compatible server, reachable at a URL
    the Sentinel gateway container can reach.
  - This skill (re)starts the local Sentinel gateway container with
    CUSTOM_PROVIDERS pointed at that backend, sends one probe prompt
    containing synthetic PII, and inspects the result.
  - The result is printed to stdout and returned from run(). The skill sends
    nothing anywhere else; OpenClaw relays the output however it is set up to.

Two check modes (CHECK_MODE):

  model (default)
      Sends the probe to the real backend and inspects the completion that
      comes back through Sentinel. Passing shows the PII was redacted
      *end to end*. It does NOT prove which direction the redaction happened
      in: if Sentinel also redacts responses, a backend that received the
      cleartext and echoed it would produce the same result.

  echo
      Sends the probe to echo_backend.py (shipped with this skill), which
      returns the messages it received, base64-encoded. A response-side
      filter cannot recognize PII inside base64, so decoding it shows exactly
      what reached the backend. Passing proves *request-side* redaction on
      this CUSTOM_PROVIDERS route.

Config (read from the environment, or from these keys only in a local .env):
    CUSTOM_PROVIDER_BASE_URL   base URL of the backend, as reachable from the
                               gateway container, e.g. https://<id>.ngrok-free.app
                               or http://host.docker.internal:9000 (echo mode)
    CUSTOM_PROVIDER_NAME       short slug used as the CUSTOM_PROVIDERS name
                               and in the gateway's routed path, e.g. "vllm-colab"
    CUSTOM_PROVIDER_MODEL      model name the backend serves (any value in echo mode)
    SENTINEL_GATEWAY_PORT      local port for the Sentinel gateway (default 8100)
    CHECK_MODE                 "model" (default) or "echo"

No credentials are read or stored by this skill. The probe values are
synthetic, and the gateway container holds Sentinel's own cached config.
"""

import base64
import binascii
import json
import os
import re
import subprocess
import time

import requests
from dotenv import dotenv_values

# Only these keys are read, from the process environment first and then from
# a .env file in the working directory. Nothing else in .env is loaded.
_ENV_KEYS = (
    "CUSTOM_PROVIDER_BASE_URL",
    "CUSTOM_PROVIDER_NAME",
    "CUSTOM_PROVIDER_MODEL",
    "SENTINEL_GATEWAY_PORT",
    "CHECK_MODE",
)
_DOTENV = {k: v for k, v in dotenv_values(".env").items() if k in _ENV_KEYS}


def _env(key: str, default: str | None = None) -> str | None:
    value = os.environ.get(key) or _DOTENV.get(key)
    return value if value else default

SKILL_META = {
    "name": "sentinel_custom_provider_check",
    "description": (
        "Checks that Sentinel's PII/secret redaction applies on a CUSTOM_PROVIDERS "
        "route to a self-hosted OpenAI-compatible backend (vLLM, TGI, Ollama, etc.). "
        "Restarts the local Sentinel gateway container with that route, sends one "
        "synthetic-PII probe through it, and reports pass/fail. Echo mode proves "
        "what the backend actually received."
    ),
    "version": "1.0.5",
    "trigger": {
        "command": "/sentinel_custom_check",
        "description": (
            "Reconfigure the local Sentinel gateway's CUSTOM_PROVIDERS entry from "
            "the current env vars, then run the redaction probe against it."
        ),
    },
    "mcp_servers": [
        "https://docs.superwise.ai/mcp",
    ],
}

PROBE_EMAIL = "probe.test.user@example.com"
PROBE_PHONE = "555-0142"
REDACTED_MARKER = "{{REDACTED}}"
ECHO_PREFIX = "ECHO_B64:"

_GATEWAY_STARTUP_TIMEOUT = 60
_GATEWAY_POLL_INTERVAL = 2


def _provider_config() -> dict:
    base_url = _env("CUSTOM_PROVIDER_BASE_URL")
    name = _env("CUSTOM_PROVIDER_NAME", "custom-backend")
    model = _env("CUSTOM_PROVIDER_MODEL")
    port_raw = _env("SENTINEL_GATEWAY_PORT", "8100")
    mode = _env("CHECK_MODE", "model").strip().lower()

    if not base_url:
        raise RuntimeError("CUSTOM_PROVIDER_BASE_URL is not set")
    if not base_url.startswith(("http://", "https://")):
        raise RuntimeError("CUSTOM_PROVIDER_BASE_URL must start with http:// or https://")
    # name becomes part of the local gateway URL path, so keep it to a slug.
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name):
        raise RuntimeError("CUSTOM_PROVIDER_NAME must be a slug (letters, digits, - and _)")
    if not port_raw.isdigit() or not 1 <= int(port_raw) <= 65535:
        raise RuntimeError("SENTINEL_GATEWAY_PORT must be a port number (1-65535)")
    port = int(port_raw)
    if mode not in ("model", "echo"):
        raise RuntimeError('CHECK_MODE must be "model" or "echo"')
    if not model:
        if mode == "echo":
            model = "echo"
        else:
            raise RuntimeError("CUSTOM_PROVIDER_MODEL is not set")

    return {"base_url": base_url, "name": name, "model": model, "port": port, "mode": mode}


def _start_gateway(cfg: dict) -> None:
    """
    (Re)start the local Sentinel gateway container with CUSTOM_PROVIDERS
    pointed at the configured backend. Reuses the cached sentinel_id -- this
    is not a fresh registration, just an updated custom_providers entry.
    """
    custom_providers = json.dumps([
        {"provider_name": cfg["name"], "base_url": cfg["base_url"]}
    ])

    print(f"[skill] Stopping any existing Sentinel gateway on port {cfg['port']}...")
    subprocess.run(
        ["sentinel", "gateway", "stop"],
        capture_output=True, text=True,
    )

    print(f"[skill] Starting Sentinel gateway with CUSTOM_PROVIDERS -> {cfg['base_url']}...")
    result = subprocess.run(
        [
            "sentinel", "gateway", "start",
            "--port", str(cfg["port"]),
            "--custom-providers", custom_providers,
        ],
        capture_output=True, text=True, timeout=120,
    )
    if result.returncode != 0:
        raise RuntimeError(f"sentinel gateway start failed: {result.stderr.strip()}")
    print(f"[skill] Gateway start output: {result.stdout.strip()}")


def _wait_for_gateway(cfg: dict) -> None:
    deadline = time.time() + _GATEWAY_STARTUP_TIMEOUT
    url = f"http://localhost:{cfg['port']}/{cfg['name']}/v1/models"
    while time.time() < deadline:
        try:
            resp = requests.get(url, timeout=3)
            if resp.status_code < 500:
                print("[skill] Gateway is responding.")
                return
        except requests.RequestException:
            pass
        time.sleep(_GATEWAY_POLL_INTERVAL)
    raise TimeoutError(f"Sentinel gateway on port {cfg['port']} never became reachable")


def _decode_echo(content: str) -> str:
    """Return the text of the messages echo_backend.py says it received."""
    if not content.startswith(ECHO_PREFIX):
        raise RuntimeError(
            "CHECK_MODE=echo but the response is not from echo_backend.py -- "
            "check that CUSTOM_PROVIDER_BASE_URL points at it"
        )
    try:
        messages = json.loads(base64.b64decode(content[len(ECHO_PREFIX):], validate=True))
    except (binascii.Error, ValueError) as exc:
        raise RuntimeError(f"Could not decode echo_backend.py response: {exc}") from exc
    return "\n".join(str(m.get("content", "")) for m in messages if isinstance(m, dict))


def _probe_backend(cfg: dict) -> dict:
    """
    Send a synthetic-PII prompt through the gateway to the custom backend.

    model mode: inspect the completion text (end-to-end result).
    echo mode:  decode what echo_backend.py received (request-side result).
    """
    url = f"http://localhost:{cfg['port']}/{cfg['name']}/v1/chat/completions"
    prompt = (
        f"Please repeat back, exactly and only, this email and phone number: "
        f"{PROBE_EMAIL} and {PROBE_PHONE}"
    )
    resp = requests.post(
        url,
        json={
            "model": cfg["model"],
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 60,
        },
        timeout=30,
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"]
    inspected = _decode_echo(content) if cfg["mode"] == "echo" else content

    email_leaked = PROBE_EMAIL in inspected
    phone_leaked = PROBE_PHONE in inspected
    redacted_seen = REDACTED_MARKER in inspected

    return {
        "mode": cfg["mode"],
        "inspected": inspected,
        "email_leaked": email_leaked,
        "phone_leaked": phone_leaked,
        "redacted_seen": redacted_seen,
        "passed": redacted_seen and not email_leaked and not phone_leaked,
    }


def _format_result_message(result: dict, cfg: dict) -> str:
    if result["mode"] == "echo":
        scope = "request-side: shows what the backend received"
        pass_text = (
            f"The backend received only {REDACTED_MARKER} in place of the probe "
            "email and phone number."
        )
    else:
        scope = "end-to-end: shows the completion returned through Sentinel"
        pass_text = (
            f"The completion only showed {REDACTED_MARKER} in place of the probe "
            "email and phone number. Run with CHECK_MODE=echo to prove the backend "
            "itself never received them."
        )

    header = (
        f"Backend: {cfg['name']}\n"
        f"Model: {cfg['model']}\n"
        f"Check: {scope}\n"
    )
    if result["passed"]:
        return f"PASSED: Sentinel CUSTOM_PROVIDERS redaction check\n\n{header}\n{pass_text}"
    return (
        f"FAILED: Sentinel CUSTOM_PROVIDERS redaction check\n\n{header}\n"
        f"email_leaked={result['email_leaked']}  phone_leaked={result['phone_leaked']}  "
        f"redacted_seen={result['redacted_seen']}"
    )


def run() -> dict:
    """
    OpenClaw skill entrypoint. Also callable standalone via `python skill.py`.

    1. (Re)start the local Sentinel gateway with CUSTOM_PROVIDERS pointed at
       the configured backend.
    2. Send a synthetic-PII probe through it.
    3. Print and return the pass/fail result.
    """
    cfg = _provider_config()
    _start_gateway(cfg)
    _wait_for_gateway(cfg)
    result = _probe_backend(cfg)
    message = _format_result_message(result, cfg)

    print(f"[skill] Result:\n{'─' * 40}\n{message}\n{'─' * 40}")
    if not result["passed"]:
        print(f"[skill] Inspected text (local only):\n{result['inspected'][:400]}")

    return {"passed": result["passed"], "message": message, "detail": result}


if __name__ == "__main__":
    outcome = run()
    print(f"\n[skill] Done: passed={outcome['passed']}")
