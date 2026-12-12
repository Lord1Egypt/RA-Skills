from __future__ import annotations

import hashlib
import json
import time
import uuid
from typing import Any
from urllib.parse import urlsplit

import httpx

from .auth import OAuth
from .config import Config
from .errors import SkillError
from .http import Transport, require_success
from .store import CredentialStore, StateStore


def resource_id(value: str) -> str:
    try:
        return str(uuid.UUID(value))
    except ValueError:
        raise SkillError("INVALID_RESOURCE_ID", "Resource ID must be a UUID.", 2) from None


class ApiClient:
    def __init__(
        self,
        config: Config,
        state: StateStore,
        credentials: CredentialStore,
        *,
        transport: httpx.BaseTransport | httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config
        self.state = state
        self.credentials = credentials
        issuer = urlsplit(config.issuer)
        self.network = Transport(
            {config.base_url, f"{issuer.scheme}://{issuer.netloc}"}, transport=transport
        )
        self.oauth = OAuth(config, state, credentials, self.network)

    def request(
        self,
        method: str,
        path: str,
        *,
        payload: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
        expected_subject: str | None = None,
        expected_credits_balance: int | None = None,
    ) -> dict[str, Any]:
        with self.network.budget(20):
            return self._request(
                method,
                path,
                payload=payload,
                params=params,
                idempotency_key=idempotency_key,
                expected_subject=expected_subject,
                expected_credits_balance=expected_credits_balance,
            )

    def _request(
        self,
        method: str,
        path: str,
        *,
        payload: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
        expected_subject: str | None = None,
        expected_credits_balance: int | None = None,
    ) -> dict[str, Any]:
        if not path.startswith("/api/v1/") or ".." in path or "?" in path or "#" in path:
            raise SkillError("INVALID_API_PATH", "Only fixed versioned API paths are allowed.", 2)
        if expected_credits_balance is not None and (
            type(expected_credits_balance) is not int
            or not 0 <= expected_credits_balance <= 2_147_483_647
            or method != "POST"
            or path != "/api/v1/analysis-submissions"
            or not isinstance(idempotency_key, str)
            or not 1 <= len(idempotency_key) <= 128
            or not isinstance(expected_subject, str)
            or not expected_subject
        ):
            raise SkillError(
                "INVALID_CREDITS_CONDITION",
                "A credits condition requires a non-negative database-range integer, the fixed submission POST, its original key and account.",
                2,
            )
        subject = self.state.account(self.config.base_url)
        if expected_subject is not None and subject != expected_subject:
            raise SkillError(
                "ACCOUNT_CHANGED",
                "The active account changed; the original submission is retained and was not posted with another account.",
                3,
            )
        tokens = self.credentials.load(self.config.base_url, subject)
        if not tokens or not isinstance(tokens.get("access_token"), str):
            raise SkillError(
                "LOGIN_REQUIRED", "Log in through the browser before calling the API.", 3
            )
        refreshed = False
        if float(tokens.get("expires_at", 0)) <= time.time() + 15:
            tokens = self.oauth.refresh(subject, tokens["access_token"])
            refreshed = True
        retryable = method == "GET" or (method == "POST" and bool(idempotency_key))
        for attempt in range(3):
            if self.state.account(self.config.base_url) != subject:
                raise SkillError(
                    "ACCOUNT_CHANGED",
                    "The active account changed during this request; retry under the original account.",
                    3,
                )
            headers = {
                "Authorization": "Bearer " + tokens["access_token"],
                "Accept": "application/json",
            }
            if idempotency_key:
                headers["Idempotency-Key"] = idempotency_key
            if expected_credits_balance is not None:
                headers["If-Credits-Balance"] = str(expected_credits_balance)
            try:
                status, response = self.network.send(
                    method,
                    self.config.base_url + path,
                    json=payload,
                    params=params,
                    headers=headers,
                )
            except SkillError as error:
                if error.code == "NETWORK_UNCERTAIN" and retryable and attempt < 2:
                    self._backoff(attempt)
                    continue
                raise
            if status == 401 and not refreshed and attempt < 2:
                if self.state.account(self.config.base_url) != subject:
                    raise SkillError(
                        "ACCOUNT_CHANGED",
                        "The active account changed; no refresh or replay was attempted.",
                        3,
                    )
                tokens = self.oauth.refresh(subject, tokens["access_token"])
                refreshed = True
                continue
            if status in (429, 502, 503, 504) and retryable and attempt < 2:
                self._backoff(attempt)
                continue
            require_success(status, response, action_origin=self.config.base_url)
            return response
        raise SkillError("LOGIN_REQUIRED", "Log in again.", 3)

    def _backoff(self, attempt: int) -> None:
        delay = 0.25 * 2**attempt
        if self.network.remaining() <= delay:
            raise SkillError(
                "NETWORK_UNCERTAIN",
                "The bounded request budget expired; keep the existing submission key.",
                4,
            )
        time.sleep(delay)

    def submit(self, source_url: str, options: dict[str, Any]) -> dict[str, Any]:
        source = urlsplit(source_url)
        if (
            source.scheme not in ("http", "https")
            or not source.hostname
            or source.username
            or source.password
            or source.fragment
        ):
            raise SkillError(
                "INVALID_SOURCE_URL",
                "Provide a public video URL without credentials or fragment.",
                2,
            )
        if len(source_url) > 4096 or len(json.dumps(options).encode()) > 16384:
            raise SkillError("INVALID_SUBMISSION", "Submission exceeds the client input limit.", 2)
        subject = self.state.account(self.config.base_url)
        identity_options = dict(options)
        if options.get("localPreprocessingRate") is not None:
            identity_options["localPreprocessingRate"] = "quoted"
        lock = hashlib.sha256(
            json.dumps(
                [self.config.base_url, subject, source_url, identity_options], sort_keys=True
            ).encode()
        ).hexdigest()
        with self.state.guard("submission:" + lock, timeout=25):
            submission = self.state.submission(
                self.config.base_url, subject, source_url, identity_options
            )
            if submission["result"] is not None:
                return dict(submission["result"])
            payload: dict[str, Any] = {"sourceUrl": source_url, "mode": "skill"}
            if options:
                payload["options"] = options
            result = self.request(
                "POST",
                "/api/v1/analysis-submissions",
                payload=payload,
                idempotency_key=submission["key"],
                expected_subject=subject,
            )
            if not all(
                isinstance(result.get(field), str) and result[field]
                for field in ("jobId", "mediaId", "acceptedAt")
            ):
                raise SkillError(
                    "INVALID_SUBMISSION_RESPONSE",
                    "The accepted submission response is incomplete; retry with the existing key.",
                    4,
                )
            result["jobUrl"] = self.config.base_url + "/tasks/" + result["jobId"]
            if options.get("localPreprocessingRate") is None:
                result["reportUrl"] = self.config.base_url + "/reports/" + result["jobId"]
            result["submissionKey"] = submission["key"]
            self.state.accepted(submission["fingerprint"], result)
            return result

    def jobs(self, *, limit: int = 20, cursor: str | None = None) -> dict[str, Any]:
        if not 1 <= limit <= 100:
            raise SkillError("INVALID_LIMIT", "Job limit must be between 1 and 100.", 2)
        params: dict[str, Any] = {"limit": limit}
        if cursor:
            params["cursor"] = cursor
        result = self.request("GET", "/api/v1/analysis-jobs", params=params)
        result["listComplete"] = result.get("nextCursor") is None
        return result

    def status(self, job_id: str) -> dict[str, Any]:
        job_id = resource_id(job_id)
        result = self.request("GET", "/api/v1/analysis-jobs/" + job_id)
        result.pop("actionUrl", None)
        if result.get("status") == "FAILED" and result.get("errorCode") == "INSUFFICIENT_CREDITS":
            result["actionUrl"] = self.config.base_url + "/credits"
            result["jobUrl"] = self.config.base_url + "/tasks/" + job_id
            result["message"] = (
                "用同一 LLMAnalyzeVideo 账号充值。到账后回 WorkBuddy 查询余额，"
                "确认费用，再打开原任务页面点「重新运行」。回到 WorkBuddy 用原任务 ID 查看进度。"
            )
        return result

    def poll(self, job_id: str, *, interval: float = 5, budget: float = 120) -> dict[str, Any]:
        if interval < 1 or not 0 < budget <= 120:
            raise SkillError(
                "INVALID_POLL_BUDGET",
                "Polling requires interval >=1 second and a budget <=120 seconds.",
                2,
            )
        deadline = time.monotonic() + budget
        result: dict[str, Any] = {
            "jobId": job_id,
            "jobUrl": self.config.base_url + "/tasks/" + job_id,
            "reportUrl": self.config.base_url + "/reports/" + job_id,
        }
        while time.monotonic() < deadline:
            try:
                with self.network.budget(deadline - time.monotonic()):
                    result.update(self.status(job_id))
            except SkillError as error:
                if error.code in ("NETWORK_UNCERTAIN", "STATE_LOCK_TIMEOUT"):
                    return {**result, "pollTimedOut": True, "pollStoppedReason": error.code}
                raise
            if (
                result.get("preprocessingCreditsPerStartedMinute")
                or result.get("status") == "MATERIALS_READY"
                or result.get("errorCode") == "INSUFFICIENT_CREDITS"
            ):
                result.pop("reportUrl", None)
            if str(result.get("status", "")).upper() in {
                "MATERIALS_READY",
                "COMPLETED",
                "PARTIAL",
                "FAILED",
                "CANCELLED",
                "EXPIRED",
                "BLOCKED",
            }:
                return {**result, "pollTimedOut": False}
            remaining = deadline - time.monotonic()
            if remaining > 0:
                time.sleep(min(interval, remaining))
        return {**result, "pollTimedOut": True}

    def report(self, job_id: str, view: str, *, max_pages: int = 100) -> dict[str, Any]:
        if view == "all":
            summary = self.report(job_id, "summary", max_pages=max_pages)
            views = {"summary": summary}
            identity = (summary["reportId"], summary["contentVersion"])
            available = summary["availableViews"]
            missing = summary["missingViews"]
            for part in ("analysis", "creative"):
                if part not in available or part in missing:
                    continue
                content = self.report(job_id, part, max_pages=max_pages)
                current_identity = (content["reportId"], content["contentVersion"])
                if current_identity != identity:
                    raise SkillError(
                        "STALE_REPORT",
                        "Report identity/version changed between views; full delivery was not claimed.",
                        4,
                    )
                views[part] = content
            complete = set(views) == {"summary", "analysis", "creative"} and all(
                content["viewComplete"] and content["reportReady"] for content in views.values()
            )
            return {
                "jobId": job_id,
                "reportId": identity[0],
                "contentVersion": identity[1],
                "views": views,
                "availableViews": available,
                "missingViews": missing,
                "reportStatus": summary["reportStatus"],
                "reportReady": all(content["reportReady"] for content in views.values()),
                "reportComplete": complete,
                "reportUrl": self.config.base_url + "/reports/" + job_id,
            }
        if not 1 <= max_pages <= 100:
            raise SkillError("INVALID_PAGE_LIMIT", "Report pagination limit must be 1..100.", 2)
        if view not in ("summary", "analysis", "creative"):
            raise SkillError("INVALID_REPORT_VIEW", "Choose summary, analysis or creative.", 2)
        # UUID validation is performed at the CLI boundary; the fixed path cannot be caller supplied.
        if "/" in job_id or ".." in job_id or "?" in job_id or "#" in job_id:
            raise SkillError(
                "INVALID_RESOURCE_ID", "Resource ID must not contain path or query characters.", 2
            )
        seen: set[str] = set()
        cursor: str | None = None
        pages: list[str] = []
        version: str | int | None = None
        report_id: str | None = None
        latest: dict[str, Any] = {}
        for _ in range(max_pages):
            params: dict[str, Any] = {"view": view}
            if cursor:
                params["cursor"] = cursor
            latest = self.request("GET", f"/api/v1/reports/{job_id}/content", params=params)
            if (
                latest.get("view") != view
                or latest.get("jobId") != job_id
                or not isinstance(latest.get("content"), str)
                or "complete" not in latest
                or not isinstance(latest["complete"], bool)
            ):
                raise SkillError(
                    "INVALID_REPORT_RESPONSE",
                    "Report page does not match the requested view/resource.",
                    4,
                )
            page_version = latest.get("contentVersion")
            page_report_id = latest.get("reportId")
            if (
                not isinstance(page_version, str)
                or not page_version
                or not isinstance(page_report_id, str)
                or not page_report_id
                or not isinstance(latest.get("missingViews"), list)
                or not isinstance(latest.get("availableViews"), list)
            ):
                raise SkillError(
                    "INVALID_REPORT_RESPONSE",
                    "Report version and availability metadata are required.",
                    4,
                )
            if report_id is not None and page_report_id != report_id:
                raise SkillError("STALE_REPORT", "Report identity changed during pagination.", 4)
            report_id = page_report_id
            if version is not None and page_version != version:
                raise SkillError(
                    "STALE_REPORT", "Report changed during pagination; retry reading this view.", 4
                )
            version = page_version
            pages.append(latest["content"])
            next_cursor = latest.get("nextCursor")
            if latest["complete"] and next_cursor is None:
                return {
                    **latest,
                    "content": "".join(pages),
                    "pageCount": len(pages),
                    "viewComplete": True,
                    "reportReady": latest.get("reportStatus") == "COMPLETED"
                    and not latest.get("missingViews"),
                    "reportComplete": False,
                    "reportUrl": self.config.base_url + "/reports/" + job_id,
                }
            if not isinstance(next_cursor, str) or not next_cursor or next_cursor in seen:
                raise SkillError(
                    "INCOMPLETE_REPORT",
                    "Report pagination is incomplete or cyclic; no complete report was claimed.",
                    4,
                )
            seen.add(next_cursor)
            cursor = next_cursor
        return {
            **latest,
            "content": "".join(pages),
            "pageCount": len(pages),
            "viewComplete": False,
            "reportComplete": False,
            "reportReady": latest.get("reportStatus") == "COMPLETED"
            and not latest.get("missingViews"),
            "nextCursor": cursor,
        }
