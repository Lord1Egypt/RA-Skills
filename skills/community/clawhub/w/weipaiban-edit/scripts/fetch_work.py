#!/usr/bin/env python3
"""读取用户自己的微排版作品，写出元素清单。

    python3 fetch_work.py --url 'https://weipaiban.cn/vectors/作品ID'
    python3 fetch_work.py --work-id 作品ID --task-dir /tmp/weipaiban-edit-作品ID
    python3 fetch_work.py --self-test

GET {WEIPAIBAN_API_BASE}/api/v1/vectors/{id}/parser
鉴权：Authorization: Bearer <WEIPAIBAN_API_KEY>
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

from api_base import (
    build_ssl_context,
    invalid_api_key_message,
    missing_api_key_message,
    validate_api_base,
)
from elements import edit_url, parse_work_url, preview_element, self_test as elements_self_test, validate_work_id


def env(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name)
    return value if value not in (None, "") else default


def inventory(elements: list) -> list[dict]:
    rows = []
    for element in elements:
        if not isinstance(element, dict):
            continue
        rows.append(
            {
                "id": element.get("id"),
                "name": element.get("name") or "",
                "type": element.get("type") or "",
                "preview": preview_element(element),
            }
        )
    return rows


def build_meta(
    task_dir: Path,
    work_id: str,
    title: str,
    link: str,
    source_url: str,
    existing: dict | None,
) -> dict:
    previous = existing if isinstance(existing, dict) else {}
    mode = previous.get("mode") if previous.get("mode") in {"template", "edit"} else "edit"
    meta = {
        "workId": work_id,
        "title": title,
        "taskDir": str(task_dir),
        "editUrl": link,
        "sourceUrl": source_url,
        "mode": mode,
        "currentStep": "fetched",
    }
    for key in ("theme", "keyword", "templateId", "themeMatch"):
        if key in previous:
            meta[key] = previous[key]
    return meta


def write_task(task_dir: Path, meta: dict, elements: list) -> None:
    task_dir.mkdir(parents=True, exist_ok=True)
    (task_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (task_dir / "elements.json").write_text(
        json.dumps(elements, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def fetch_parser(api_base: str, api_key: str, work_id: str) -> dict:
    url = f"{api_base.rstrip('/')}/api/v1/vectors/{work_id}/parser"
    request = urllib.request.Request(url, method="GET")
    request.add_header("Authorization", f"Bearer {api_key}")
    request.add_header("Accept", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=30, context=build_ssl_context()) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            status = resp.status
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        print(f"请求失败：HTTP {error.code} {error.reason}\n{body}", file=sys.stderr)
        if error.code == 401:
            print(invalid_api_key_message(), file=sys.stderr)
        elif error.code == 403:
            print("提示：该用户未订阅且不是 developer。", file=sys.stderr)
        elif error.code == 404:
            print("提示：作品不存在，或不属于当前密钥用户。", file=sys.stderr)
        elif error.code == 429:
            print("提示：请求过于频繁，请稍后重试。", file=sys.stderr)
        return {}
    except urllib.error.URLError as error:
        print(f"请求失败：{error.reason}", file=sys.stderr)
        return {}
    if status != 200 or not isinstance(payload, dict):
        print("错误：parser 响应无法读取", file=sys.stderr)
        return {}
    data = payload.get("data")
    if not isinstance(data, dict) or not isinstance(data.get("elements"), list):
        print("错误：parser 响应缺少 data.elements", file=sys.stderr)
        return {}
    return data


def self_test() -> int:
    elements_self_test()
    rows = inventory(
        [
            {"id": "t1", "name": "标题", "type": "text", "text": "清明时节雨纷纷"},
            {"id": "r1", "name": "底色", "type": "rect", "fill": "#d9d9d9"},
            {"id": "h1", "name": "正文", "type": "richText", "richTextCode": "<p>清明时节雨纷纷</p>"},
        ]
    )
    assert rows[0]["preview"] == "清明时节雨纷纷"
    assert rows[1]["preview"] == "#d9d9d9"
    assert rows[2]["type"] == "richText"
    assert rows[2]["preview"] == "richTextCode: <p>清明时节雨纷纷</p>"
    kept = build_meta(
        Path("/tmp/weipaiban-edit-abc12345"),
        "abc12345",
        "中秋",
        "https://weipaiban.cn/vectors/abc12345",
        "https://weipaiban.cn/vectors/abc12345",
        {"mode": "template", "theme": "中秋", "templateId": "tpl1", "themeMatch": False},
    )
    assert kept["mode"] == "template"
    assert kept["templateId"] == "tpl1"
    assert kept["currentStep"] == "fetched"
    fresh = build_meta(
        Path("/tmp/weipaiban-edit-abc12345"),
        "abc12345",
        "标题",
        "https://weipaiban.cn/vectors/abc12345",
        "https://weipaiban.cn/editor/abc12345",
        None,
    )
    assert fresh["mode"] == "edit"
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="读取微排版作品元素")
    parser.add_argument("--url", help="作品编辑网址")
    parser.add_argument("--work-id", help="作品 ID；与 --url 二选一")
    parser.add_argument("--task-dir", help="任务目录，默认 /tmp/weipaiban-edit-{workId}")
    parser.add_argument("--api-base", help="覆盖 WEIPAIBAN_API_BASE")
    parser.add_argument("--self-test", action="store_true", help="不访问网络")
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    if bool(args.url) == bool(args.work_id):
        print("错误：请只提供 --url 或 --work-id", file=sys.stderr)
        return 2

    try:
        api_base = validate_api_base(
            args.api_base or env("WEIPAIBAN_API_BASE", "https://weipaiban.cn") or ""
        )
        work_id = (
            parse_work_url(args.url, api_base) if args.url else validate_work_id(args.work_id)
        )
    except ValueError as error:
        print(f"错误：{error}", file=sys.stderr)
        return 2

    api_key = env("WEIPAIBAN_API_KEY")
    if not api_key:
        print(missing_api_key_message(), file=sys.stderr)
        return 2

    data = fetch_parser(api_base, api_key, work_id)
    if not data:
        return 1

    task_dir = Path(args.task_dir or f"/tmp/weipaiban-edit-{work_id}")
    link = edit_url(api_base, work_id)
    elements = data["elements"]
    existing = None
    meta_path = task_dir / "meta.json"
    if meta_path.is_file():
        try:
            loaded = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            loaded = None
        if isinstance(loaded, dict):
            existing = loaded
    meta = build_meta(
        task_dir,
        work_id,
        data.get("title") or "",
        link,
        args.url or (existing or {}).get("sourceUrl") or link,
        existing,
    )
    try:
        write_task(task_dir, meta, elements)
    except OSError as error:
        print(f"错误：无法写入任务目录：{error}", file=sys.stderr)
        return 1

    print(
        json.dumps(
            {
                "ok": True,
                "workId": work_id,
                "title": meta["title"],
                "editUrl": link,
                "taskDir": str(task_dir),
                "count": len(inventory(elements)),
                "elements": inventory(elements),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
