"""Unified, local-first discovery sources. Feishu reuses the proven response-capture approach."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


FEISHU_API_MARK = "/api/v1/search/job/posts"


def strip_html(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()


def _value(value: Any) -> str:
    return str((value or {}).get("name", "")) if isinstance(value, dict) else str(value or "")


def normalize_job(record: dict[str, Any], company: str = "商汤科技", source: str = "feishu") -> dict[str, Any]:
    """One schema for live Feishu posts, legacy snapshots, and future sources."""
    title = str(record.get("title") or record.get("job_title") or "").strip()
    location = str(record.get("location") or record.get("city") or "").strip()
    job_id = str(record.get("id") or record.get("source_job_id") or "").strip()
    jd_text = str(record.get("jd_text") or "").strip()
    return {
        "id": job_id,
        "source_job_id": job_id,
        "source": source,
        "company": str(record.get("company") or company).strip(),
        "job_title": title,
        "city": location,
        "degree_requirement": str(record.get("degree") or record.get("degree_requirement") or ""),
        "cycle": str(record.get("subject") or record.get("cycle") or ""),
        "recruit_type": str(record.get("recruit_type") or ""),
        "official_url": str(record.get("official_url") or ""),
        "jd_text": jd_text,
        "source_metadata": {
            "category": record.get("category", ""),
            "publish_time": record.get("publish_time", ""),
            "subject": record.get("subject", ""),
            "source_kind": record.get("source_kind", "live"),
        },
    }


def _post_to_job(post: dict[str, Any], base_url: str, company: str) -> dict[str, Any]:
    job_id = str(post.get("id", ""))
    cities = ", ".join(str(item.get("name", "")) for item in post.get("city_list", []) if item.get("name"))
    raw = {
        "id": job_id,
        "title": post.get("title", ""),
        "location": cities,
        "degree": strip_html(post.get("job_post_info", "") if isinstance(post.get("job_post_info"), str) else ""),
        "subject": _value(post.get("job_subject")),
        "recruit_type": _value(post.get("recruit_type")),
        "category": _value(post.get("job_category")),
        "publish_time": post.get("publish_time", ""),
        "official_url": f"{base_url.rstrip('/')}/edu/position/{job_id}/detail",
        "jd_text": strip_html(f"{post.get('description', '')} {post.get('requirement', '')}")[:6000],
    }
    return normalize_job(raw, company=company, source="feishu")


def discover_feishu_jobs(
    base_url: str, subject_id: str = "", company: str = "商汤科技", timeout_ms: int = 45_000,
) -> dict[str, Any]:
    """Capture Feishu ATS's signed browser response; never calls its protected API directly."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:  # optional until browser discovery is installed
        raise RuntimeError("Live Feishu discovery needs the optional playwright dependency.") from exc
    captured: list[str] = []
    base_url = base_url.rstrip("/")

    def page_url(page_number: int) -> str:
        return (f"{base_url}/edu/?keywords=&category=&location=&project={subject_id}"
                f"&type=&job_hot_flag=&current={page_number}&limit=10&functionCategory=&tag=")

    def capture(response: Any) -> None:
        if FEISHU_API_MARK in response.url:
            try:
                body = response.text()
                if len(body) > 200:
                    captured.append(body)
            except Exception:
                return

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.on("response", capture)
        try:
            page.goto(page_url(1), wait_until="networkidle", timeout=timeout_ms)
            page.wait_for_timeout(2_000)
            total = max((int((json.loads(body).get("data") or {}).get("count") or 0) for body in captured), default=0)
            for page_number in range(2, total // 10 + 2):
                page.goto(page_url(page_number), wait_until="networkidle", timeout=timeout_ms)
                page.wait_for_timeout(1_000)
        finally:
            browser.close()
    posts: dict[str, dict[str, Any]] = {}
    for body in captured:
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError:
            continue
        for post in (parsed.get("data") or {}).get("job_post_list") or []:
            if post.get("id"):
                posts[str(post["id"])] = post
    jobs = [_post_to_job(post, base_url, company) for post in posts.values()]
    return {"source": "feishu", "mode": "live", "count": len(jobs), "jobs": jobs}


def load_snapshot(path: str | Path, company: str = "商汤科技") -> dict[str, Any]:
    records = json.loads(Path(path).read_text(encoding="utf-8"))
    jobs = [normalize_job({**record, "source_kind": "snapshot"}, company=company, source="feishu") for record in records]
    return {"source": "feishu", "mode": "snapshot", "count": len(jobs), "jobs": jobs,
            "notice": "这是公开岗位快照，用于离线演示；请用 live 模式获得当前职位。"}
