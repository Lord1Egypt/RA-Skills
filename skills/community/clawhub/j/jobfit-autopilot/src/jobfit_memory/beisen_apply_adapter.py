"""Beisen V0.1: detect, discover, inspect, and dry-run public recruitment portals only."""

from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import urljoin, urlparse

from .apply_router import ApplyAdapter
from .job_discovery import normalize_job, strip_html


BEISEN_HOSTS = ("beisen.com", "italent.cn", "italentx.cn", "italentx.com", "career.naura.com")
BEISEN_INDICATORS = ("[class*='STJobName']", "[class*='JobAd']", "[class*='job-detail']", "[class*='apply']")


def is_beisen_url(url: str) -> bool:
    host = urlparse(url).hostname or ""
    return any(host == suffix or host.endswith(f".{suffix}") for suffix in BEISEN_HOSTS)


def _walk(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, dict):
        found = [value]
        for child in value.values():
            found.extend(_walk(child))
        return found
    if isinstance(value, list):
        return [item for child in value for item in _walk(child)]
    return []


def _job_from_record(record: dict[str, Any], base_url: str, company: str) -> dict[str, Any] | None:
    job_id = str(record.get("JobAdId") or record.get("jobAdId") or record.get("Id") or record.get("id") or "")
    title = str(record.get("JobAdName") or record.get("jobAdName") or record.get("PostingName") or record.get("Title") or "")
    if not job_id or not title:
        return None
    location = str(record.get("LocationName") or record.get("WorkLocation") or record.get("Location") or "")
    detail_url = urljoin(base_url, f"/campus/detail?jobAdId={job_id}")
    raw = {"id": job_id, "title": title, "location": location, "official_url": detail_url,
           "jd_text": strip_html(str(record.get("JobDescription") or record.get("Description") or "")),
           "degree": str(record.get("Degree") or ""), "recruit_type": "正式", "source_kind": "live"}
    return normalize_job(raw, company=company, source="beisen")


class BeisenApplyAdapter(ApplyAdapter):
    name = "beisen"

    def can_handle(self, manifest: dict[str, Any]) -> bool:
        return manifest.get("source") == "beisen" or is_beisen_url(str(manifest.get("official_url", "")))

    def discover_jobs(self, source: dict[str, Any]) -> dict[str, Any]:
        base_url = str(source.get("base_url", "https://career.naura.com"))
        list_url = str(source.get("list_url", urljoin(base_url, "/campus/jobs")))
        company = str(source.get("company", "北方华创"))
        try:
            from playwright.sync_api import sync_playwright
            payloads: list[Any] = []
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(channel="chrome", headless=True)
                page = browser.new_page()
                def capture(response: Any) -> None:
                    if "/api/" not in response.url.lower():
                        return
                    try:
                        if "json" in (response.headers.get("content-type") or ""):
                            payloads.append(response.json())
                    except Exception:
                        pass
                page.on("response", capture)
                page.goto(list_url, wait_until="networkidle", timeout=45_000)
                page.wait_for_timeout(1_500)
                links = page.locator("a[href*='jobAdId']").evaluate_all("els => els.map(e => ({href:e.href,text:e.innerText}))")
                browser.close()
            found: dict[str, dict[str, Any]] = {}
            for payload in payloads:
                for record in _walk(payload):
                    job = _job_from_record(record, base_url, company)
                    if job:
                        found[job["source_job_id"]] = job
            for link in links:
                href, text = str(link.get("href", "")), str(link.get("text", "")).strip()
                if "jobAdId=" not in href or not text:
                    continue
                job_id = href.split("jobAdId=", 1)[1].split("&", 1)[0]
                found.setdefault(job_id, normalize_job({"id": job_id, "title": text, "official_url": href, "source_kind": "live"}, company, "beisen"))
            return {"source": "beisen", "mode": "live", "company": company, "count": len(found), "jobs": list(found.values()), "list_url": list_url}
        except Exception as exc:
            return {"source": "beisen", "mode": "live", "status": "BLOCKED", "reason": "beisen_discovery_failed", "detail": str(exc)[:240], "jobs": []}

    def open_job(self, manifest: dict[str, Any]) -> dict[str, Any]:
        url = str(manifest.get("official_url", ""))
        if not is_beisen_url(url):
            return {"step": "open_job", "status": "BLOCKED", "reason": "not_beisen_url"}
        if not manifest.get("browser_probe", False):
            return {"step": "open_job", "status": "planned", "url": url}
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(channel="chrome", headless=True)
                page = browser.new_page()
                page.goto(url, wait_until="domcontentloaded", timeout=45_000)
                page.wait_for_timeout(1_000)
                title = page.title()
                body = page.locator("body").inner_text(timeout=5_000)
                indicators = sum(page.locator(selector).count() for selector in BEISEN_INDICATORS)
                job_ad_id = url.split("jobAdId=", 1)[1].split("&", 1)[0] if "jobAdId=" in url else ""
                detail = page.evaluate("""async (jobAdId) => {
                    const display = encodeURIComponent(JSON.stringify(['JobAdName', 'Org']));
                    const response = await fetch('/api/JobAd/GetJobAdInfo?jobAdId=' + encodeURIComponent(jobAdId) + '&displayFields=' + display);
                    return response.ok ? await response.json() : null;
                }""", job_ad_id)
                browser.close()
            data = (detail or {}).get("Data") or {}
            requirement = str(data.get("Require") or "")
            raw = {"id": data.get("Id") or job_ad_id, "title": data.get("JobAdName") or title,
                   "location": ", ".join(data.get("LocNames") or []) or "未披露", "official_url": url,
                   "jd_text": strip_html(f"{data.get('Duty', '')} {data.get('Require', '')}"),
                   "degree": data.get("Degree") or next(iter(re.findall(r"(?:本科|硕士|博士)(?:及以上)?", requirement)), "未披露"),
                   "recruit_type": "正式", "source_kind": "live"}
            job = normalize_job(raw, company=str(data.get("Org") or "北方华创"), source="beisen")
            year = re.search(r"20\d{2}", job["job_title"])
            job["cycle"] = year.group(0) + "届校招" if year else "未披露"
            return {"step": "open_job", "status": "opened", "url": url, "page_title": title,
                    "beisen_indicator_count": indicators, "job_active": bool(data.get("Status", 1)) and bool(body.strip()), "job": job}
        except Exception as exc:
            return {"step": "open_job", "status": "BLOCKED", "reason": "browser_probe_failed", "detail": str(exc)[:240]}

    def ensure_login(self, manifest: dict[str, Any]) -> dict[str, Any]:
        return {"step": "ensure_login", "status": "requires_user", "reason": "login_not_automated_in_beisen_v0_1"}

    def inspect_form(self, manifest: dict[str, Any]) -> dict[str, Any]:
        url = str(manifest.get("official_url", ""))
        if not manifest.get("browser_probe", False):
            return {"step": "inspect_form", "status": "planned", "scope": "public structure only; no field values or submissions in V0.1"}
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(channel="chrome", headless=True)
                page = browser.new_page()
                page.goto(url, wait_until="domcontentloaded", timeout=45_000)
                page.wait_for_timeout(600)
                fields = page.locator("input, textarea, select, [role='combobox']").count()
                labels = page.locator("label, [class*='label'], [class*='Label']").all_inner_texts()[:20]
                browser.close()
            return {"step": "inspect_form", "status": "inspected", "control_count": fields,
                    "labels": [text.strip() for text in labels if text.strip()], "scope": "no values read or written"}
        except Exception as exc:
            return {"step": "inspect_form", "status": "BLOCKED", "reason": "form_inspection_failed", "detail": str(exc)[:240]}

    def fill_profile(self, manifest: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]: return {"step": "fill_profile", "status": "NOT_IMPLEMENTED"}
    def upload_resume(self, manifest: dict[str, Any], resume_path: str | None = None) -> dict[str, Any]: return {"step": "upload_resume", "status": "NOT_IMPLEMENTED"}
    def fill_extra_fields(self, manifest: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]: return {"step": "fill_extra_fields", "status": "NOT_IMPLEMENTED"}
    def pre_submit_check(self, manifest: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]: return {"status": "NOT_IMPLEMENTED"}
    def submit(self, manifest: dict[str, Any]) -> dict[str, Any]: return {"step": "submit", "status": "NOT_IMPLEMENTED"}
    def verify_result(self, manifest: dict[str, Any]) -> dict[str, Any]: return {"step": "verify_result", "status": "NOT_IMPLEMENTED"}
