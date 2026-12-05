#!/usr/bin/env python3
"""搜索微排版模板并克隆成用户自己的作品。

    python3 templates.py --self-test
    python3 templates.py --search --keyword 清明 --tag 节日
    python3 templates.py --clone --template-id 模板ID --title "中秋图文" \\
        --theme 中秋 --keyword 中秋

主题与模板一致时加 --theme-match：只克隆，不拉元素。
鉴权与源站见 api_base.py。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from api_base import (
    build_ssl_context,
    invalid_api_key_message,
    missing_api_key_message,
    validate_api_base,
)
from elements import edit_url, validate_work_id

ROAD_LIMIT = 5
MERGE_LIMIT = 10
THEME_SUFFIXES = ("节", "日", "季")


def env(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name)
    return value if value not in (None, "") else default


def theme_core(value: str) -> str:
    text = value.strip().lower()
    changed = True
    while changed and len(text) > 1:
        changed = False
        for suffix in THEME_SUFFIXES:
            if text.endswith(suffix):
                text = text[: -len(suffix)]
                changed = True
                break
    return text


def overlaps(left: str, right: str) -> bool:
    """两边都至少两个字，且一方包含另一方。避免「春」命中「新春」。"""
    if len(left) < 2 or len(right) < 2:
        return False
    return left in right or right in left


def theme_matches(keyword: str, title: str, tags: list | None, is_default: bool) -> bool:
    """关键词与模板标题或标签互相包含时视为同一主题。默认模板永远不算。"""
    if is_default:
        return False
    raw_key = keyword.strip().lower()
    key = theme_core(keyword)
    if not raw_key or not key:
        return False
    blobs = [title or ""]
    cores = [theme_core(title or "")]
    for tag in tags or []:
        if isinstance(tag, str):
            blobs.append(tag)
            cores.append(theme_core(tag))
    for blob in blobs:
        if overlaps(raw_key, blob.lower()):
            return True
    for core in cores:
        if overlaps(key, core):
            return True
    return False


def normalize_template(raw: object) -> dict | None:
    if not isinstance(raw, dict) or not raw.get("id"):
        return None
    tags = raw.get("tags") if isinstance(raw.get("tags"), list) else []
    return {
        "id": str(raw["id"]),
        "title": raw.get("title") or "",
        "tags": [tag for tag in tags if isinstance(tag, str)],
        "thumbnail": raw.get("thumbnail") or "",
    }


def merge_templates(groups: list[list[dict]], limit: int = MERGE_LIMIT) -> list[dict]:
    """每路先取前 5 条，再按 id 去重，最多保留 limit 条。"""
    merged: list[dict] = []
    seen: set[str] = set()
    for group in groups:
        for raw in group[:ROAD_LIMIT]:
            item = normalize_template(raw)
            if not item or item["id"] in seen:
                continue
            seen.add(item["id"])
            merged.append(item)
            if len(merged) >= limit:
                return merged
    return merged


class ApiFailure(RuntimeError):
    pass


def request_json(url: str, api_key: str, method: str = "GET", body: dict | None = None) -> dict:
    data = None
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=data, method=method)
    if body is not None:
        request.add_header("Content-Type", "application/json;charset=UTF-8")
    request.add_header("Authorization", f"Bearer {api_key}")
    request.add_header("Accept", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=30, context=build_ssl_context()) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            status = resp.status
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        print(f"请求失败：HTTP {error.code} {error.reason}\n{detail}", file=sys.stderr)
        if error.code == 401:
            print(invalid_api_key_message(), file=sys.stderr)
        elif error.code == 403:
            print("提示：该用户未订阅且不是 developer。", file=sys.stderr)
        elif error.code == 404:
            print("提示：模板不存在。", file=sys.stderr)
        elif error.code == 429:
            print("提示：请求过于频繁，请稍后重试。", file=sys.stderr)
        raise ApiFailure from error
    except urllib.error.URLError as error:
        print(f"请求失败：{error.reason}", file=sys.stderr)
        raise ApiFailure from error
    if status not in (200, 201) or not isinstance(payload, dict):
        print("错误：模板接口响应无法读取", file=sys.stderr)
        raise ApiFailure
    data_obj = payload.get("data")
    if not isinstance(data_obj, dict):
        print("错误：模板接口响应缺少 data", file=sys.stderr)
        raise ApiFailure
    return data_obj


def fetch_search(api_base: str, api_key: str, keyword: str) -> list[dict]:
    query = urllib.parse.urlencode({"search": keyword, "per_page": str(ROAD_LIMIT)})
    url = f"{api_base.rstrip('/')}/api/v1/templates?{query}"
    items = request_json(url, api_key).get("items")
    return items if isinstance(items, list) else []


def fetch_tags(api_base: str, api_key: str, tags: list[str]) -> list[dict]:
    pairs = [("per_page", str(ROAD_LIMIT))]
    pairs.extend(("tags", tag) for tag in tags)
    query = urllib.parse.urlencode(pairs)
    url = f"{api_base.rstrip('/')}/api/v1/templates?{query}"
    items = request_json(url, api_key).get("items")
    return items if isinstance(items, list) else []


def fetch_default(api_base: str, api_key: str) -> dict | None:
    url = f"{api_base.rstrip('/')}/api/v1/templates/default"
    return normalize_template(request_json(url, api_key))


def search(api_base: str, api_key: str, keyword: str, tags: list[str]) -> dict:
    groups = [fetch_search(api_base, api_key, keyword)]
    if tags:
        groups.append(fetch_tags(api_base, api_key, tags))
    merged = merge_templates(groups)
    if merged:
        return {"source": "search", "items": merged}
    default = fetch_default(api_base, api_key)
    if not default:
        return {"source": "default", "items": []}
    return {"source": "default", "items": [default]}


def clone_template(api_base: str, api_key: str, template_id: str, title: str) -> dict:
    url = f"{api_base.rstrip('/')}/api/v1/templates/{urllib.parse.quote(template_id, safe='')}/clone"
    return request_json(url, api_key, method="POST", body={"title": title})


def write_clone_meta(task_dir: Path, meta: dict) -> None:
    task_dir.mkdir(parents=True, exist_ok=True)
    (task_dir / "images").mkdir(exist_ok=True)
    (task_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def with_preview(api_base: str, items: list[dict]) -> list[dict]:
    origin = api_base.rstrip("/")
    copied = []
    for item in items:
        row = dict(item)
        row["previewUrl"] = f"{origin}/templates/{item['id']}"
        copied.append(row)
    return copied


def self_test() -> int:
    road_a = [{"id": str(i), "title": f"A{i}", "tags": ["节日"]} for i in range(1, 7)]
    road_b = [{"id": str(i), "title": f"B{i}", "tags": ["推荐"]} for i in range(5, 11)]
    merged = merge_templates([road_a, road_b])
    assert [item["id"] for item in merged] == ["1", "2", "3", "4", "5", "6", "7", "8", "9"]

    capped = merge_templates(
        [
            [{"id": f"a{i}", "title": "x"} for i in range(5)],
            [{"id": f"b{i}", "title": "y"} for i in range(5)],
            [{"id": "extra", "title": "z"}],
        ]
    )
    assert len(capped) == 10
    assert capped[-1]["id"] == "b4"

    assert theme_matches("清明", "清明节图文", ["节日"], False) is True
    assert theme_matches("中秋", "春节红金", ["节日"], False) is False
    assert theme_matches("清明", "清明节图文", ["节日"], True) is False
    assert theme_matches("  ", "清明", ["节日"], False) is False
    assert theme_matches("春节", "新春图文", [], False) is False
    print("ok")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="搜索或克隆微排版模板")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--search", action="store_true", help="按关键词和标签搜索模板")
    parser.add_argument("--clone", action="store_true", help="把模板克隆成作品")
    parser.add_argument("--keyword", help="主题关键词")
    parser.add_argument("--tag", action="append", default=[], help="类别标签，可重复")
    parser.add_argument("--template-id", help="要克隆的模板 ID")
    parser.add_argument("--title", help="新作品标题")
    parser.add_argument("--theme", help="用户主题，写入 meta.json")
    parser.add_argument("--theme-match", action="store_true", help="主题与模板一致，只克隆不改内容")
    parser.add_argument("--task-dir", help="克隆后的任务目录")
    parser.add_argument("--api-base", help="覆盖 WEIPAIBAN_API_BASE")
    args = parser.parse_args()

    if args.self_test:
        return self_test()
    if args.search == args.clone:
        print("错误：请只使用 --search 或 --clone", file=sys.stderr)
        return 2

    try:
        api_base = validate_api_base(
            args.api_base or env("WEIPAIBAN_API_BASE", "https://weipaiban.cn") or ""
        )
    except ValueError as error:
        print(f"错误：{error}", file=sys.stderr)
        return 2

    api_key = env("WEIPAIBAN_API_KEY")
    if not api_key:
        print(missing_api_key_message(), file=sys.stderr)
        return 2

    if args.search:
        keyword = (args.keyword or "").strip()
        if not keyword:
            print("错误：搜索前需要主题关键词", file=sys.stderr)
            return 2
        try:
            found = search(api_base, api_key, keyword, [tag.strip() for tag in args.tag if tag.strip()])
        except ApiFailure:
            return 1
        found["items"] = with_preview(api_base, found["items"])
        found["keyword"] = keyword
        print(json.dumps({"ok": True, **found}, ensure_ascii=False, indent=2))
        return 0

    template_id = (args.template_id or "").strip()
    title = (args.title or "").strip()
    theme = (args.theme or "").strip()
    keyword = (args.keyword or "").strip()
    if not template_id or not title or not theme or not keyword:
        print("错误：克隆需要 --template-id、--title、--theme 和 --keyword", file=sys.stderr)
        return 2

    try:
        cloned = clone_template(api_base, api_key, template_id, title)
    except ApiFailure:
        return 1
    if not cloned.get("id"):
        print("错误：克隆响应缺少作品 ID", file=sys.stderr)
        return 1
    try:
        work_id = validate_work_id(str(cloned["id"]))
    except ValueError as error:
        print(f"错误：{error}", file=sys.stderr)
        return 1

    task_dir = Path(args.task_dir or f"/tmp/weipaiban-edit-{work_id}")
    link = edit_url(api_base, work_id)
    meta = {
        "workId": work_id,
        "title": cloned.get("title") or title,
        "taskDir": str(task_dir),
        "editUrl": link,
        "sourceUrl": link,
        "mode": "template",
        "theme": theme,
        "keyword": keyword,
        "templateId": template_id,
        "themeMatch": bool(args.theme_match),
        "currentStep": "done" if args.theme_match else "cloned",
    }
    try:
        write_clone_meta(task_dir, meta)
    except OSError as error:
        print(f"错误：作品已克隆，但无法写入任务目录：{error}", file=sys.stderr)
        return 1

    print(
        json.dumps(
            {
                "ok": True,
                "workId": work_id,
                "title": meta["title"],
                "editUrl": link,
                "taskDir": str(task_dir),
                "themeMatch": meta["themeMatch"],
                "currentStep": meta["currentStep"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
