from __future__ import annotations

import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from common import (
    ToolError,
    create_temp_profile,
    ensure_dir,
    log,
    require,
    safe_component,
    write_json,
    write_text,
)


VIDEO_ID_RE = re.compile(r"/(?:video|note)/(\d{8,})")


def _import_playwright():
    try:
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise ToolError(
            "Playwright is not installed. Run: python -m pip install -r scripts/requirements.txt"
        ) from exc
    return sync_playwright, PlaywrightTimeoutError


def _launch_context(playwright, config: dict[str, Any], profile_dir: Path):
    browser = config["browser"]
    viewport = {
        "width": int(require(browser, "viewport_width", "browser")),
        "height": int(require(browser, "viewport_height", "browser")),
    }
    launch_options: dict[str, Any] = {
        "user_data_dir": str(profile_dir),
        "headless": bool(require(browser, "headless", "browser")),
        "locale": require(browser, "locale", "browser"),
        "timezone_id": require(browser, "timezone", "browser"),
        "viewport": viewport,
        "args": [
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-background-networking",
            "--disable-component-update",
            "--autoplay-policy=no-user-gesture-required",
        ],
    }
    channel = browser.get("channel")
    if channel:
        launch_options["channel"] = channel
    return playwright.chromium.launch_persistent_context(**launch_options)


def _open_page(context, url: str, config: dict[str, Any]):
    browser = config["browser"]
    page = context.pages[0] if context.pages else context.new_page()
    page.set_default_navigation_timeout(int(require(browser, "navigation_timeout_ms", "browser")))
    page.set_default_timeout(int(require(browser, "navigation_timeout_ms", "browser")))
    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_timeout(int(require(browser, "initial_wait_seconds", "browser")) * 1000)
    return page


def _dismiss_light_overlays(page) -> None:
    try:
        page.keyboard.press("Escape")
    except Exception:
        pass


def _duration_seconds(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return round(float(value) / 1000.0, 3)
    except (TypeError, ValueError):
        return None


def _iso_from_unix(value: Any) -> str | None:
    if value is None:
        return None
    try:
        return datetime.fromtimestamp(float(value), tz=timezone.utc).isoformat()
    except (TypeError, ValueError, OSError):
        return None


def _extract_api_posts(data: Any, sink: list[dict[str, Any]]) -> None:
    if not isinstance(data, dict):
        return
    items = data.get("aweme_list")
    if not isinstance(items, list):
        return
    for item in items:
        if not isinstance(item, dict):
            continue
        aweme_id = str(item.get("aweme_id") or "").strip()
        if not aweme_id:
            continue
        author = item.get("author") if isinstance(item.get("author"), dict) else {}
        text = str(item.get("desc") or "").strip()
        sink.append(
            {
                "aweme_id": aweme_id,
                "title": text or f"Untitled {aweme_id}",
                "url": f"https://www.douyin.com/video/{aweme_id}",
                "duration_seconds": _duration_seconds(item.get("duration")),
                "created_at": _iso_from_unix(item.get("create_time")),
                "creator_name": str(author.get("nickname") or "").strip() or None,
                "creator_id": str(author.get("sec_uid") or "").strip() or None,
                "source": "public_post_response",
            }
        )


def _dom_video_candidates(page) -> list[dict[str, Any]]:
    rows = page.evaluate(
        """
        () => Array.from(document.querySelectorAll('a[href*="/video/"]')).map((a) => {
          const card = a.closest('[data-e2e*="post"], li, article');
          const image = a.querySelector('img');
          return {
            href: a.href,
            text: (a.innerText || a.getAttribute('aria-label') || '').trim(),
            alt: image ? (image.getAttribute('alt') || '') : '',
            card_text: card ? (card.innerText || '').trim().slice(0, 400) : ''
          };
        })
        """
    )
    results: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        href = str(row.get("href") or "")
        match = VIDEO_ID_RE.search(href)
        if not match:
            continue
        aweme_id = match.group(1)
        if aweme_id in seen:
            continue
        seen.add(aweme_id)
        title = str(row.get("text") or row.get("alt") or row.get("card_text") or "").strip()
        results.append(
            {
                "aweme_id": aweme_id,
                "title": title or f"Untitled {aweme_id}",
                "url": f"https://www.douyin.com/video/{aweme_id}",
                "source": "dom_unverified",
            }
        )
    return results


def capture_author(url: str, config: dict[str, Any]) -> Path:
    sync_playwright, PlaywrightTimeoutError = _import_playwright()
    output_root = ensure_dir(config["output_root"])
    destination = ensure_dir(output_root / config["paths"]["author_list_dir"])
    profile_dir = create_temp_profile()
    api_posts: list[dict[str, Any]] = []
    api_events: list[dict[str, Any]] = []

    def on_response(response) -> None:
        if "/aweme/v1/web/aweme/post" not in response.url:
            return
        event = {
            "status": response.status,
            "endpoint": urlparse(response.url).path,
            "items": 0,
        }
        if response.status == 200:
            try:
                payload = response.json()
                before = len(api_posts)
                _extract_api_posts(payload, api_posts)
                event["items"] = len(api_posts) - before
            except Exception as exc:
                event["error"] = type(exc).__name__
        api_events.append(event)

    try:
        with sync_playwright() as playwright:
            context = _launch_context(playwright, config, profile_dir)
            try:
                page = _open_page(context, url, config)
                page.on("response", on_response)
                # Reload only when the initial document finished before the listener
                # was attached and did not expose the post response.
                page.reload(wait_until="domcontentloaded")
                page.wait_for_timeout(int(require(config["browser"], "initial_wait_seconds", "browser")) * 1000)

                scrolls = int(require(config["browser"], "profile_scrolls", "browser"))
                pause_ms = int(
                    float(require(config["browser"], "profile_scroll_wait_seconds", "browser")) * 1000
                )
                for _ in range(max(0, scrolls)):
                    page.mouse.wheel(0, 2200)
                    page.wait_for_timeout(pause_ms)

                _dismiss_light_overlays(page)
                resolved_url = page.url
                page_title = page.title()
                author_names = page.evaluate(
                    """
                    () => Array.from(document.querySelectorAll('h1, [data-e2e*="user-name"], [data-e2e*="user-info"]'))
                      .map((el) => (el.innerText || '').trim())
                      .filter(Boolean)
                      .slice(0, 10)
                    """
                )
                write_text(destination / "author_page.html", page.content())
                page.screenshot(path=str(destination / "author_page.png"), full_page=False)
                dom_candidates = _dom_video_candidates(page)
            except PlaywrightTimeoutError as exc:
                raise ToolError(f"Timed out while opening the public author page: {exc}") from exc
            finally:
                context.close()
    finally:
        shutil.rmtree(profile_dir, ignore_errors=True)

    deduped: dict[str, dict[str, Any]] = {}
    for item in api_posts:
        deduped[item["aweme_id"]] = item
    official = list(deduped.values())
    title_name = re.sub(r"的抖音(?:\s*-\s*抖音)?\s*$", "", page_title or "").strip()
    label_name = None
    for value in author_names:
        first_line = str(value).splitlines()[0].strip()
        if first_line and "粉丝" not in first_line and "关注" not in first_line:
            label_name = first_line
            break
    creator_name = next(
        (item.get("creator_name") for item in official if item.get("creator_name")),
        title_name or label_name or None,
    )
    creator_id = next(
        (item.get("creator_id") for item in official if item.get("creator_id")),
        None,
    )

    payload = {
        "source_url": resolved_url,
        "page_title": page_title,
        "creator_name": creator_name,
        "creator_id": creator_id,
        "captured_at": datetime.now(tz=timezone.utc).isoformat(),
        "count": len(official),
        "videos": official,
        "dom_candidates_unverified": [item for item in dom_candidates if item["aweme_id"] not in deduped],
        "api_events": api_events,
    }
    write_json(destination / "author_videos.json", payload)
    log(f"author public-post items: {len(official)}")
    log(f"unverified DOM video links: {len(payload['dom_candidates_unverified'])}")
    log(f"author evidence: {destination}")
    if not official:
        log("No post list was exposed by the public page. Do not use unrelated footer links.")
    return destination / "author_videos.json"


def _media_metadata(path: Path) -> dict[str, Any]:
    try:
        import av
    except ImportError as exc:
        raise ToolError("PyAV is required to verify downloaded media.") from exc
    try:
        with av.open(str(path)) as container:
            duration = float(container.duration / av.time_base) if container.duration else None
            streams = []
            stream_durations = []
            for stream in container.streams:
                if stream.duration is not None and stream.time_base is not None:
                    stream_durations.append(float(stream.duration * stream.time_base))
                streams.append(
                    {
                        "type": stream.type,
                        "codec": stream.codec_context.name if stream.codec_context else None,
                        "width": getattr(stream, "width", None),
                        "height": getattr(stream, "height", None),
                    }
                )
            if not duration and stream_durations:
                duration = max(stream_durations)
            return {
                "duration_seconds": round(duration, 3) if duration else None,
                "streams": streams,
                "has_audio": any(stream["type"] == "audio" for stream in streams),
                "has_video": any(stream["type"] == "video" for stream in streams),
                "size_bytes": path.stat().st_size,
            }
    except Exception as exc:
        raise ToolError(f"Downloaded media cannot be decoded: {path}: {exc}") from exc


def _download_media(context, page_url: str, candidate: dict[str, Any], destination: Path) -> dict[str, Any]:
    headers = {
        "Referer": "https://www.douyin.com/",
        "Range": "bytes=0-",
        "Accept": "*/*",
    }
    response = context.request.get(
        candidate["url"],
        headers=headers,
        timeout=180_000,
        fail_on_status_code=False,
    )
    if response.status not in (200, 206):
        raise ToolError(f"CDN download failed with HTTP {response.status}")
    body = response.body()
    if not body:
        raise ToolError("CDN download returned an empty body.")
    content_range = response.headers.get("content-range", "")
    total_match = re.search(r"/(\d+)\s*$", content_range)
    if total_match and len(body) != int(total_match.group(1)):
        raise ToolError(
            f"CDN download is incomplete: got {len(body)} of {total_match.group(1)} bytes."
        )
    content_length = response.headers.get("content-length", "")
    if response.status == 200 and content_length.isdigit() and len(body) != int(content_length):
        raise ToolError(
            f"CDN download is incomplete: got {len(body)} of {content_length} bytes."
        )
    destination.write_bytes(body)
    info = _media_metadata(destination)
    info.update(
        {
            "http_status": response.status,
            "content_range": content_range,
            "requested_referer": page_url,
            "source_size_hint_bytes": int(candidate.get("size_hint") or 0),
        }
    )
    return info


def _api_stream_candidates(events: dict[str, dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    audio: list[dict[str, Any]] = []
    video: list[dict[str, Any]] = []
    for item in events.values():
        url = item["url"]
        lowered = url.lower()
        if "media-audio" in lowered or "media_audio" in lowered:
            audio.append(item)
        elif "media-video" in lowered or "media_video" in lowered:
            video.append(item)
    audio.sort(key=lambda item: int(item.get("size_hint") or 0), reverse=True)
    video.sort(key=lambda item: int(item.get("size_hint") or 0), reverse=True)
    return audio, video


def _unique_video_dir(root: Path, base_name: str) -> Path:
    candidate = root / base_name
    if not candidate.exists():
        return candidate
    counter = 2
    while True:
        candidate = root / f"{base_name}-{counter}"
        if not candidate.exists():
            return candidate
        counter += 1


def capture_video(url: str, config: dict[str, Any]) -> Path:
    sync_playwright, PlaywrightTimeoutError = _import_playwright()
    output_root = ensure_dir(config["output_root"])
    profile_dir = create_temp_profile()
    events: dict[str, dict[str, Any]] = {}

    def on_request(request) -> None:
        try:
            resource_type = request.resource_type
        except Exception:
            resource_type = ""
        lowered = request.url.lower()
        is_media = resource_type == "media" or any(
            marker in lowered
            for marker in ("media-audio", "media-video", "douyinvod.com", ".m3u8", ".mpd")
        )
        if not is_media:
            return
        events.setdefault(
            request.url,
            {
                "url": request.url,
                "resource_type": resource_type,
                "size_hint": 0,
                "status": None,
            },
        )

    def on_response(response) -> None:
        item = events.get(response.url)
        if item is None:
            return
        try:
            content_length = int(response.headers.get("content-length") or 0)
        except ValueError:
            content_length = 0
        item["status"] = response.status
        if content_length:
            item["size_hint"] = content_length

    try:
        with sync_playwright() as playwright:
            context = _launch_context(playwright, config, profile_dir)
            try:
                page = _open_page(context, url, config)
                page.on("request", on_request)
                page.on("response", on_response)
                page.reload(wait_until="domcontentloaded")
                page.wait_for_timeout(int(require(config["browser"], "initial_wait_seconds", "browser")) * 1000)

                # Public autoplay normally starts by itself. Triggering play only
                # makes the same public stream observable in a headless session.
                page.evaluate(
                    """
                    () => {
                      const videos = Array.from(document.querySelectorAll('video'));
                      const video = videos.find((v) => v.readyState > 0) || videos[0];
                      if (video) {
                        video.muted = false;
                        const value = video.play();
                        if (value && value.catch) value.catch(() => {});
                      }
                    }
                    """
                )

                max_wait = float(require(config["browser"], "media_wait_seconds", "browser"))
                waited = 0.0
                while waited < max_wait:
                    page.wait_for_timeout(1000)
                    waited += 1.0
                    audio, video = _api_stream_candidates(events)
                    if audio and video:
                        break

                _dismiss_light_overlays(page)
                title_data = page.evaluate(
                    """
                    () => {
                      const meta = (selector) => {
                        const el = document.querySelector(selector);
                        return el ? (el.getAttribute('content') || '') : '';
                      };
                      const h1 = document.querySelector('h1');
                      const video = document.querySelector('video');
                      let author = meta('meta[name="author"]');
                      let publishedAt = '';
                      let breadcrumbAuthor = '';
                      for (const script of document.querySelectorAll('script[type="application/ld+json"]')) {
                        try {
                          const parsed = JSON.parse(script.textContent || '');
                          const objects = Array.isArray(parsed) ? parsed : [parsed];
                          for (const object of objects) {
                            if (!object) continue;
                            if (object['@type'] === 'VideoObject') {
                              if (object.creator) {
                                const creatorName = typeof object.creator === 'string'
                                  ? object.creator
                                  : (object.creator.name || '');
                                if (!author) author = creatorName;
                              }
                              if (object.uploadDate) publishedAt = object.uploadDate;
                            }
                            if (object['@type'] === 'BreadcrumbList') {
                              const items = Array.isArray(object.itemListElement)
                                ? object.itemListElement
                                : [];
                              const userItem = items.find((item) => {
                                const target = item && item.item;
                                const targetUrl = typeof target === 'string'
                                  ? target
                                  : (target && target['@id']) || '';
                                return targetUrl.includes('/user/');
                              });
                              if (userItem && userItem.name) breadcrumbAuthor = userItem.name;
                            }
                          }
                        } catch (error) {
                        }
                      }
                      if (!author) author = breadcrumbAuthor;
                      return {
                        title: meta('meta[property="og:title"]') || meta('meta[name="twitter:title"]'),
                        description: meta('meta[property="og:description"]') || meta('meta[name="description"]'),
                        heading: h1 ? (h1.innerText || '').trim() : '',
                        author,
                        published_at: publishedAt,
                        current_time: video ? Number(video.currentTime || 0) : 0,
                        media_duration: video ? Number(video.duration || 0) : 0,
                      };
                    }
                    """
                )
                page_dom = page.content()
                page_screenshot = page.screenshot(full_page=False)
                resolved_url = page.url

                audio_candidates, video_candidates = _api_stream_candidates(events)
                if not audio_candidates and not video_candidates:
                    capture_summary = [
                        {
                            "resource_type": item.get("resource_type"),
                            "status": item.get("status"),
                            "size_hint": item.get("size_hint"),
                        }
                        for item in events.values()
                    ]
                    write_json(output_root / "last_video_capture.json", capture_summary)
                    raise ToolError(
                        "No public media stream was observed. Open the public URL manually; if it "
                        "requires login, stop. Do not import the user's cookies or bypass access "
                        "control."
                    )

                raw_title = (
                    str(title_data.get("title") or "").strip()
                    or str(title_data.get("heading") or "").strip()
                    or str(title_data.get("description") or "").strip()
                    or f"Douyin video {int(datetime.now().timestamp())}"
                )
                raw_title = re.sub(r"\s*-\s*抖音\s*$", "", raw_title).strip()
                match = VIDEO_ID_RE.search(resolved_url) or VIDEO_ID_RE.search(url)
                aweme_id = match.group(1) if match else str(int(datetime.now().timestamp()))
                base_name = f"{safe_component(raw_title, 'douyin-video')}-{aweme_id}"
                video_dir = _unique_video_dir(output_root, base_name)
                ensure_dir(video_dir)

                paths = config["paths"]
                media_dir = ensure_dir(video_dir / paths["media_dir"])
                evidence_dir = ensure_dir(video_dir / paths["evidence_dir"])
                write_text(evidence_dir / "page.html", page_dom)
                (evidence_dir / paths["page_screenshot"]).write_bytes(page_screenshot)

                audio_info = None
                video_info = None
                audio_path = None
                video_path = None

                if audio_candidates and video_candidates:
                    log("Downloading the public audio and video streams.")
                    audio_path = media_dir / "audio.mp4"
                    video_path = media_dir / "video.mp4"
                    audio_info = _download_media(
                        context, resolved_url, audio_candidates[0], audio_path
                    )
                    video_info = _download_media(
                        context, resolved_url, video_candidates[0], video_path
                    )
                elif video_candidates:
                    log("One video stream was exposed; checking whether it is muxed.")
                    video_path = media_dir / "video.mp4"
                    video_info = _download_media(
                        context, resolved_url, video_candidates[0], video_path
                    )
                    if video_info["has_audio"]:
                        audio_info = video_info
                        audio_path = video_path
                else:
                    log("Only an audio stream was exposed.")
                    audio_path = media_dir / "audio.mp4"
                    audio_info = _download_media(
                        context, resolved_url, audio_candidates[0], audio_path
                    )

                if audio_info is None:
                    raise ToolError(
                        "The captured media has no audio stream. Retry the public URL; do not "
                        "substitute a transcript based on the title."
                    )
                if not audio_info.get("duration_seconds"):
                    raise ToolError("Could not determine the duration of the captured audio.")

                duration = audio_info["duration_seconds"]
                if video_info and video_info.get("duration_seconds"):
                    duration = max(duration, video_info["duration_seconds"])
                    difference = abs(
                        float(video_info["duration_seconds"]) - float(audio_info["duration_seconds"])
                    )
                    if difference > max(2.0, float(audio_info["duration_seconds"]) * 0.05):
                        log(f"Warning: audio/video duration differs by {difference:.2f}s.")

                published_at = str(title_data.get("published_at") or "").strip()
                if not published_at:
                    date_match = re.search(
                        r"于(\d{4})(\d{2})(\d{2})发布",
                        str(title_data.get("description") or ""),
                    )
                    if date_match:
                        published_at = "-".join(date_match.groups())

                metadata = {
                    "aweme_id": aweme_id,
                    "title": raw_title,
                    "source_url": url,
                    "resolved_url": resolved_url,
                    "page_title": title_data.get("title"),
                    "heading": title_data.get("heading"),
                    "description": title_data.get("description"),
                    "author": str(title_data.get("author") or "").strip(),
                    "published_at": published_at,
                    "captured_at": datetime.now(tz=timezone.utc).isoformat(),
                    "duration_seconds": round(duration, 3),
                    "public_access": {
                        "isolated_browser_profile": True,
                        "user_cookies_imported": False,
                        "login_used": False,
                    },
                    "audio": {
                        "path": str(audio_path.resolve()),
                        "relative_path": str(audio_path.relative_to(video_dir)).replace("\\", "/"),
                        **audio_info,
                    },
                    "video": (
                        {
                            "path": str(video_path.resolve()),
                            "relative_path": str(video_path.relative_to(video_dir)).replace("\\", "/"),
                            **video_info,
                        }
                        if video_path and video_info
                        else None
                    ),
                    "files": {
                        "page_html": str((evidence_dir / "page.html").resolve()),
                        "page_screenshot": str(
                            (evidence_dir / paths["page_screenshot"]).resolve()
                        ),
                    },
                }
                write_json(video_dir / paths["metadata_file"], metadata)
                log(f"video folder: {video_dir}")
                log(f"metadata: {video_dir / paths['metadata_file']}")
                log(f"duration: {duration:.2f}s")
                if not video_path:
                    log("Warning: no video stream; visual evidence will not be available.")
                return video_dir
            except PlaywrightTimeoutError as exc:
                raise ToolError(f"Timed out while opening the public video: {exc}") from exc
            finally:
                context.close()
    finally:
        shutil.rmtree(profile_dir, ignore_errors=True)
