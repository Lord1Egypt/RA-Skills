"""Dedicated local browser sessions owned by the JobFit Runtime.

The runtime never attaches to a user's everyday Chrome window.  Each session
holds the Playwright objects needed for DOM work and persists a small,
non-sensitive recovery record in the application context.  A restarted server
can therefore reopen the same dedicated persistent profile and target URL.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import socket
import subprocess
import time
from typing import Any
from urllib.parse import unquote, urlparse
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[2]
DEDICATED_PROFILE = ROOT / "data" / "private" / "ats-browser-profile"
CDP_HOST = "127.0.0.1"


@dataclass
class BrowserSession:
    session_id: str
    playwright: Any
    context: Any
    page: Any
    analysis_id: int
    company: str
    job_id: str
    target_url: str
    adapter: str
    browser: Any | None = None
    process: subprocess.Popen[Any] | None = None
    debug_port: int | None = None
    browser_mode: str = "chrome_cdp"
    diagnostics: dict[str, list[dict[str, str]]] | None = None
    profile_directory: Path = DEDICATED_PROFILE
    stage: str = "open_job"
    pause_reason: str = ""

    @property
    def current_url(self) -> str:
        return str(self.page.url)

    def public_state(self) -> dict[str, str | int]:
        return {
            "session_id": self.session_id,
            "analysis_id": self.analysis_id,
            "company": self.company,
            "job_id": self.job_id,
            "target_url": self.target_url,
            "current_url": self.current_url,
            "adapter": self.adapter,
            "stage": self.stage,
            "pause_reason": self.pause_reason,
            "profile_directory": str(self.profile_directory),
            "browser_mode": self.browser_mode,
            "debug_port": self.debug_port,
            "launch_arguments": runtime_chrome_arguments(self.debug_port or 0),
        }


_SESSIONS: dict[str, BrowserSession] = {}


def runtime_chrome_arguments(debug_port: int, profile_directory: Path = DEDICATED_PROFILE) -> list[str]:
    """Minimal Chrome arguments for the user-assisted CDP mode.

    In particular this intentionally does not contain ``--no-sandbox``,
    ``--disable-web-security``, a fake user agent, stealth flags, or a proxy.
    """
    return [
        f"--user-data-dir={profile_directory}",
        f"--remote-debugging-address={CDP_HOST}",
        f"--remote-debugging-port={debug_port}",
    ]


def manual_login_chrome_arguments(profile_directory: Path = DEDICATED_PROFILE) -> list[str]:
    """Arguments for human-only login bootstrap.

    There is deliberately no remote debugging switch here: Chrome is an
    ordinary browser process while the user completes SMS/QR/CAPTCHA.
    """
    return [f"--user-data-dir={profile_directory}"]


def find_system_chrome() -> Path:
    """Find an installed stable Chrome without falling back to Playwright Chromium."""
    roots = [os.environ.get("PROGRAMFILES", ""), os.environ.get("PROGRAMFILES(X86)", ""), os.environ.get("LOCALAPPDATA", "")]
    candidates = [
        Path(root) / "Google" / "Chrome" / "Application" / "chrome.exe"
        for root in roots if root
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("System Google Chrome was not found. Install Chrome before starting a live ATS session.")


def _reserve_local_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind((CDP_HOST, 0))
        return int(probe.getsockname()[1])


def _safe_url(value: str) -> str:
    parsed = urlparse(value)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}" if parsed.scheme and parsed.netloc else ""


def _safe_text(value: Any) -> str:
    text = str(value)[:300]
    text = re.sub(r"(?i)(token|cookie|authorization|code|otp|phone|mobile)=([^\s&]+)", r"\1=[redacted]", text)
    text = re.sub(r"(?<!\d)1\d{10}(?!\d)", "[redacted-phone]", text)
    return text


def _attach_diagnostics(page: Any, session: BrowserSession) -> None:
    session.diagnostics = {"console_errors": [], "failed_requests": [], "http_failures": []}

    def on_console(message: Any) -> None:
        if str(message.type) == "error":
            session.diagnostics["console_errors"].append({"message": _safe_text(message.text)})

    def on_request_failed(request: Any) -> None:
        session.diagnostics["failed_requests"].append({"url": _safe_url(request.url), "failure": _safe_text(request.failure)})

    def on_response(response: Any) -> None:
        if int(response.status) >= 400:
            session.diagnostics["http_failures"].append({"url": _safe_url(response.url), "status": str(response.status)})

    page.on("console", on_console)
    page.on("requestfailed", on_request_failed)
    page.on("response", on_response)


def open_manual_login_bootstrap(
    url: str, *, job_id: str | None = None, company: str = "", profile_directory: str | Path | None = None,
) -> dict[str, Any]:
    """Open ordinary system Chrome for user-only authentication.

    This function does not create a Playwright object, use CDP, inspect the
    page, or observe user interaction.  The browser profile is the only bridge
    to the later Runtime stage, and Chrome itself persists the login cookies.
    """
    expected_job_id = _expected_job_id(url, job_id)
    profile_path = Path(profile_directory or DEDICATED_PROFILE).resolve()
    profile_path.mkdir(parents=True, exist_ok=True)
    chrome = find_system_chrome()
    arguments = [str(chrome), *manual_login_chrome_arguments(profile_path), url]
    process = subprocess.Popen(arguments, cwd=str(chrome.parent))
    return {
        "bootstrap_id": str(uuid4()), "company": company, "job_id": expected_job_id,
        "target_url": url, "profile_directory": str(profile_path), "process_id": process.pid,
        "browser_mode": "manual_login", "launch_arguments": manual_login_chrome_arguments(profile_path),
        "runtime_attached": False, "next_action": "用户完成登录后关闭该专用 Chrome 窗口，再对 WorkBuddy 说“继续”。",
    }


def _expected_job_id(url: str, job_id: str | None) -> str:
    value = str(job_id or "").strip()
    if value:
        return value
    parts = [part for part in urlparse(url).path.split("/") if part]
    for marker in ("position", "resume"):
        if marker in parts:
            index = parts.index(marker) + 1
            if index < len(parts):
                return parts[index]
    raise ValueError("A target ATS URL must contain a position/resume id or supply job_id.")


def validate_page_identity(page_url: str, target_url: str, job_id: str, allowed_hosts: tuple[str, ...] = ("hr-jobs.sensetime.com",)) -> dict[str, Any]:
    """Validate the actual Playwright ``page.url`` before any DOM write.

    The final ATS application URL may change from ``/position/<id>/detail`` to
    ``/resume/<id>/apply`` after login.  Both are accepted only if host and id
    match the session target.  This function deliberately has no desktop/OCR
    dependency and is testable with a regular Playwright Page or page double.
    """
    parsed = urlparse(page_url)
    target = urlparse(target_url)
    parts = [part for part in parsed.path.split("/") if part]
    ids = {parts[index + 1] for index, part in enumerate(parts[:-1]) if part in {"position", "resume"}}
    # Feishu redirects unauthenticated users to /edu/login?redirect_path=<job>.
    # The redirect target is still part of the browser's real page.url, so it
    # can safely prove which job will resume after human login without any OCR.
    decoded_url = unquote(page_url)
    login_redirect_ok = parsed.path.rstrip("/").endswith("/login") and any(
        f"/{marker}/{job_id}/" in decoded_url for marker in ("position", "resume")
    )
    host_ok = parsed.scheme == "https" and parsed.hostname in allowed_hosts
    target_host_ok = target.scheme == "https" and target.hostname in allowed_hosts
    job_ok = str(job_id) in ids or login_redirect_ok
    return {
        "status": "verified" if host_ok and target_host_ok and job_ok else "BLOCKED",
        "page_url": page_url,
        "host": parsed.hostname or "",
        "job_id": str(job_id),
        "host_ok": host_ok and target_host_ok,
        "job_id_ok": job_ok,
        "page_kind": "login_redirect" if login_redirect_ok else "job_or_application_page",
        "reason": "" if host_ok and target_host_ok and job_ok else "runtime_page_identity_mismatch",
    }


def open_dedicated_session(
    analysis_id: int, url: str, *, job_id: str | None = None,
    company: str = "", adapter: str = "feishu", profile_directory: str | Path | None = None,
) -> dict[str, Any]:
    """Launch normal Chrome, attach over localhost CDP, then verify ``page.url``.

    Chrome itself is deliberately started outside Playwright so the login page
    runs in a normal headful browser process.  Playwright attaches only after
    Chrome is listening on the loopback-only debugging endpoint.
    """
    from playwright.sync_api import sync_playwright
    expected_job_id = _expected_job_id(url, job_id)
    profile_path = Path(profile_directory or DEDICATED_PROFILE).resolve()
    profile_path.mkdir(parents=True, exist_ok=True)
    playwright = sync_playwright().start()
    process: subprocess.Popen[Any] | None = None
    try:
        debug_port = _reserve_local_port()
        chrome = find_system_chrome()
        launch_args = [str(chrome), *runtime_chrome_arguments(debug_port, profile_path), "about:blank"]
        process = subprocess.Popen(launch_args, cwd=str(chrome.parent))
        endpoint = f"http://{CDP_HOST}:{debug_port}"
        browser = None
        deadline = time.monotonic() + 15
        last_error: Exception | None = None
        while time.monotonic() < deadline:
            try:
                browser = playwright.chromium.connect_over_cdp(endpoint, timeout=2_000)
                break
            except Exception as exc:  # Chrome may still be creating its profile.
                last_error = exc
                time.sleep(0.25)
        if browser is None:
            raise RuntimeError(f"Chrome CDP did not become available on localhost: {last_error}")
        context = browser.contexts[0] if browser.contexts else browser.new_context()
        page = context.pages[0] if context.pages else context.new_page()
        session_id = str(uuid4())
        session = BrowserSession(
            session_id=session_id, playwright=playwright, context=context, page=page,
            analysis_id=analysis_id, company=company, job_id=expected_job_id,
            target_url=url, adapter=adapter, browser=browser, process=process,
            debug_port=debug_port, diagnostics={}, profile_directory=profile_path,
        )
        _attach_diagnostics(page, session)
        page.goto(url, wait_until="domcontentloaded", timeout=45_000)
        identity = validate_page_identity(str(page.url), url, expected_job_id)
        if identity["status"] != "verified":
            raise ValueError(f"Refusing ATS form access: {identity['reason']}")
        _SESSIONS[session_id] = session
        return {**session.public_state(), "page_identity": identity, "diagnostics": session_diagnostics(session_id)}
    except Exception:
        if process and process.poll() is None:
            process.terminate()
        playwright.stop()
        raise


def get_session(session_id: str) -> BrowserSession | None:
    return _SESSIONS.get(session_id)


def has_active_sessions() -> bool:
    """Keep the localhost service alive while a user is completing an ATS step."""
    return bool(_SESSIONS)


def session_page_url(session_id: str) -> str | None:
    session = get_session(session_id)
    return session.current_url if session else None


def verify_session_page(session_id: str) -> dict[str, Any]:
    session = get_session(session_id)
    if not session:
        return {"status": "BLOCKED", "reason": "browser_session_expired"}
    return validate_page_identity(session.current_url, session.target_url, session.job_id)


def update_session_stage(session_id: str, stage: str, pause_reason: str = "") -> dict[str, Any] | None:
    session = get_session(session_id)
    if not session:
        return None
    session.stage = stage
    session.pause_reason = pause_reason
    return session.public_state()


def session_diagnostics(session_id: str) -> dict[str, Any]:
    """Return safe diagnostics for login/captcha diagnosis; never emit cookies or form values."""
    session = get_session(session_id)
    if not session:
        return {"status": "BLOCKED", "reason": "browser_session_expired"}
    try:
        frames = [{"url": _safe_url(frame.url)} for frame in session.page.frames if _safe_url(frame.url)]
    except Exception:
        frames = []
    diagnostics = session.diagnostics or {"console_errors": [], "failed_requests": [], "http_failures": []}
    return {
        "status": "captured", "current_url": _safe_url(session.current_url), "iframe_count": max(len(frames) - 1, 0),
        "iframe_urls": frames[1:], "console_errors": list(diagnostics["console_errors"]),
        "failed_requests": list(diagnostics["failed_requests"]), "http_failures": list(diagnostics["http_failures"]),
    }


def close_session(session_id: str) -> None:
    session = _SESSIONS.pop(session_id, None)
    if session:
        # Closing is graceful when possible so Chrome flushes cookies to the
        # dedicated profile.  The next bootstrap connects to the same profile.
        try:
            if session.browser:
                session.browser.close()
            else:
                session.context.close()
        except Exception:
            pass
        if session.process and session.process.poll() is None:
            try:
                session.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                session.process.terminate()
        session.playwright.stop()
