from __future__ import annotations

import asyncio
import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from urllib.parse import urlsplit

import httpx

from .errors import SkillError


class Transport:
    def __init__(
        self,
        origins: set[str],
        *,
        transport: httpx.AsyncBaseTransport | httpx.BaseTransport | None = None,
        total_timeout: float = 20,
    ) -> None:
        self.origins = origins
        self.transport = transport
        self.total_timeout = total_timeout
        self.deadline: float | None = None

    def remaining(self) -> float:
        if self.deadline is None:
            return self.total_timeout
        return max(0, min(self.total_timeout, self.deadline - time.monotonic()))

    @contextmanager
    def budget(self, seconds: float) -> Iterator[None]:
        previous = self.deadline
        self.deadline = min(previous or float("inf"), time.monotonic() + seconds)
        try:
            yield
        finally:
            self.deadline = previous

    async def _send(self, method: str, url: str, **kwargs: Any) -> tuple[int, dict[str, Any]]:
        # MockTransport implements both interfaces; production always uses AsyncHTTPTransport.
        async_transport = (
            self.transport if isinstance(self.transport, httpx.AsyncBaseTransport) else None
        )
        async with (
            httpx.AsyncClient(
                verify=True,
                trust_env=False,
                follow_redirects=False,
                timeout=httpx.Timeout(10, connect=5, read=10, write=10, pool=5),
                transport=async_transport,
            ) as client,
            client.stream(method, url, **kwargs) as response,
        ):
            if 300 <= response.status_code < 400:
                raise SkillError(
                    "REDIRECT_REJECTED", "API and authorization redirects are not followed.", 4
                )
            chunks = bytearray()
            async for chunk in response.aiter_bytes():
                chunks.extend(chunk)
                if len(chunks) > 2 * 1024 * 1024:
                    raise SkillError("RESPONSE_TOO_LARGE", "Response exceeded the client limit.", 4)
            if not chunks:
                return response.status_code, {}
            import json

            try:
                value = json.loads(chunks)
            except ValueError:
                if not 200 <= response.status_code < 300:
                    return response.status_code, {}
                raise SkillError(
                    "INVALID_RESPONSE", "Server returned an invalid response.", 4
                ) from None
            if not isinstance(value, dict):
                if not 200 <= response.status_code < 300:
                    return response.status_code, {}
                raise SkillError("INVALID_RESPONSE", "Server response must be an object.", 4)
            return response.status_code, value

    def send(self, method: str, url: str, **kwargs: Any) -> tuple[int, dict[str, Any]]:
        parsed = urlsplit(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self.origins or parsed.username or parsed.password or parsed.fragment:
            raise SkillError(
                "UNTRUSTED_TARGET", "Request target is outside the configured trusted origins.", 2
            )

        async def bounded() -> tuple[int, dict[str, Any]]:
            return await asyncio.wait_for(self._send(method, url, **kwargs), self.remaining())

        try:
            return asyncio.run(bounded())
        except SkillError:
            raise
        except (httpx.HTTPError, TimeoutError, OSError):
            raise SkillError(
                "NETWORK_UNCERTAIN",
                "Request failed or timed out. Submission recovery must reuse its existing key.",
                4,
            ) from None


def require_success(
    status: int,
    response: dict[str, Any] | None = None,
    *,
    action_origin: str | None = None,
) -> None:
    if 200 <= status < 300:
        return
    # Only fixed API status/code pairs are trusted. OAuth calls keep status-only
    # handling, and remote detail/action URLs never become terminal output.
    code = (response or {}).get("code")
    body_status = (response or {}).get("status", status)
    messages = {
        (409, "DRAFT_MATERIALS_UNAVAILABLE"): (
            "Retained materials are unavailable for this job.",
            None,
        ),
        (409, "PREPROCESSING_DISABLED"): ("New local preparations are disabled.", None),
        (412, "PREPROCESSING_RATE_CHANGED"): ("Check usage and confirm the new preprocessing rate.", None),
        (409, "DRAFT_REVISION_CHANGED"): (
            "Draft inputs changed; prepare a fresh workspace before continuing.",
            None,
        ),
        (404, "INTEGRATION_DISABLED"): ("This integration is disabled on the service.", None),
        (409, "INSUFFICIENT_CREDITS"): (
            "Insufficient credits. Open the credits page to recharge, then check usage and confirm before retrying.",
            "/credits",
        ),
        (402, "INSUFFICIENT_CREDITS"): (
            "Insufficient credits. Open the credits page to recharge, then check usage and confirm before retrying.",
            "/credits",
        ),
        (403, "FEATURE_NOT_ENTITLED"): (
            "The current plan does not include this analysis or option. Review the pricing page and choose an entitled option before confirming again.",
            "/pricing",
        ),
        (409, "IDEMPOTENCY_KEY_CONFLICT"): (
            "The submission key is bound to another request. Restore the original request; do not generate a new key to bypass the conflict.",
            None,
        ),
        (412, "CREDITS_BALANCE_CHANGED"): (
            "The credits balance changed. No new analysis was accepted; review usage before confirming another attempt. Keep the original request and condition for recovery.",
            None,
        ),
    }
    if isinstance(code, str) and type(body_status) is int and body_status == status:
        classification = messages.get((status, code))
        if classification is not None:
            message, action = classification
            raise SkillError(
                code,
                message,
                3 if status == 403 else 5,
                action_url=action_origin + action if action_origin and action else None,
            )
    if status == 401:
        raise SkillError("LOGIN_REQUIRED", "Authorization expired or was revoked; log in again.", 3)
    if status == 403:
        raise SkillError(
            "PERMISSION_DENIED", "The account is not allowed to perform this operation.", 3
        )
    if status == 402:
        raise SkillError(
            "INSUFFICIENT_CREDITS",
            "Insufficient credits. Open the credits page to recharge, then check usage and confirm before retrying.",
            5,
            action_url=action_origin + "/credits" if action_origin else None,
        )
    if status == 409:
        raise SkillError(
            "CONFLICT",
            "Request conflicts with the persisted submission or current resource state.",
            5,
        )
    if not 200 <= status < 300:
        raise SkillError("API_ERROR", f"Server rejected the request (HTTP {status}).", 5)
