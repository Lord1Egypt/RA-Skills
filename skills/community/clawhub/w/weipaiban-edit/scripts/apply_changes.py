#!/usr/bin/env python3
"""把确认过的局部改动提交到作品。

    python3 apply_changes.py --task-dir /tmp/weipaiban-edit-作品ID --dry-run
    python3 apply_changes.py --task-dir /tmp/weipaiban-edit-作品ID
    python3 apply_changes.py --self-test

POST {WEIPAIBAN_API_BASE}/api/v1/vectors/{id}/parser
body: {"elements": {元素ID: 补丁}}
只提交 changes.json 里的元素。空补丁拒绝发送。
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
from elements import build_payload, edit_url, self_test as elements_self_test


def env(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name)
    return value if value not in (None, "") else default


def load_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def prepare(task_dir: Path, changes_path: Path) -> dict:
    meta_path = task_dir / "meta.json"
    elements_path = task_dir / "elements.json"
    for path in (meta_path, elements_path, changes_path):
        if not path.is_file():
            raise ValueError(f"缺少文件：{path}")
    meta = load_json(meta_path)
    elements = load_json(elements_path)
    changes_doc = load_json(changes_path)
    if not isinstance(meta, dict) or not isinstance(meta.get("workId"), str):
        raise ValueError("meta.json 缺少 workId")
    if not isinstance(changes_doc, dict):
        raise ValueError("changes.json 必须是对象")
    if changes_doc.get("workId") != meta["workId"]:
        raise ValueError("changes.json 的 workId 与 meta.json 不一致")
    changes = changes_doc.get("changes")
    if not isinstance(changes, list):
        raise ValueError("changes.json 缺少 changes 数组")
    if not isinstance(elements, list):
        raise ValueError("elements.json 必须是数组")
    built = build_payload(elements, changes)
    return {
        "workId": meta["workId"],
        "body": {"elements": built["elements"]},
        "dropped": built["dropped"],
    }


def post_parser(api_base: str, api_key: str, work_id: str, body: dict) -> tuple[int, object]:
    url = f"{api_base.rstrip('/')}/api/v1/vectors/{work_id}/parser"
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=data, method="POST")
    request.add_header("Content-Type", "application/json;charset=UTF-8")
    request.add_header("Accept", "application/json")
    request.add_header("Authorization", f"Bearer {api_key}")
    with urllib.request.urlopen(request, timeout=30, context=build_ssl_context()) as resp:
        raw = resp.read().decode("utf-8")
        return resp.status, json.loads(raw) if raw else {}


def explain_http(status: int) -> None:
    if status == 401:
        print(invalid_api_key_message(), file=sys.stderr)
    elif status == 403:
        print("提示：该用户未订阅且不是 developer。", file=sys.stderr)
    elif status == 404:
        print("提示：作品不存在，或不属于当前密钥用户。", file=sys.stderr)
    elif status == 429:
        print("提示：请求过于频繁，请稍后重试。", file=sys.stderr)
    elif status == 400:
        print("提示：补丁被拒绝。对照 references/elements.md 检查字段和取值。", file=sys.stderr)


def mark_done(task_dir: Path, updated: list[str]) -> None:
    meta_path = task_dir / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if isinstance(meta, dict):
        meta["currentStep"] = "done"
        meta["updatedElementIds"] = updated
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def self_test() -> int:
    elements_self_test()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="提交微排版作品的局部改动")
    parser.add_argument("--task-dir", help="含 meta.json 与 elements.json 的任务目录")
    parser.add_argument("--changes", help="改动文件，默认 {taskDir}/changes.json")
    parser.add_argument("--api-base", help="覆盖 WEIPAIBAN_API_BASE")
    parser.add_argument("--dry-run", action="store_true", help="只打印补丁，不发送请求")
    parser.add_argument("--self-test", action="store_true", help="不访问网络")
    args = parser.parse_args()

    if args.self_test:
        return self_test()
    if not args.task_dir:
        print("错误：缺少 --task-dir", file=sys.stderr)
        return 2

    task_dir = Path(args.task_dir)
    changes_path = Path(args.changes) if args.changes else task_dir / "changes.json"
    try:
        api_base = validate_api_base(
            args.api_base or env("WEIPAIBAN_API_BASE", "https://weipaiban.cn") or ""
        )
        prepared = prepare(task_dir, changes_path)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"错误：{error}", file=sys.stderr)
        return 2

    work_id = prepared["workId"]
    output = {
        "ok": True,
        "dryRun": bool(args.dry_run),
        "workId": work_id,
        "editUrl": edit_url(api_base, work_id),
        "body": prepared["body"],
        "dropped": prepared["dropped"],
    }
    if args.dry_run:
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0

    api_key = env("WEIPAIBAN_API_KEY")
    if not api_key:
        print(missing_api_key_message(), file=sys.stderr)
        return 2

    try:
        status, payload = post_parser(api_base, api_key, work_id, prepared["body"])
    except urllib.error.HTTPError as error:
        body_text = error.read().decode("utf-8", errors="replace")
        print(f"请求失败：HTTP {error.code} {error.reason}\n{body_text}", file=sys.stderr)
        explain_http(error.code)
        return 1
    except urllib.error.URLError as error:
        print(f"请求失败：{error.reason}", file=sys.stderr)
        return 1
    except json.JSONDecodeError:
        print("错误：响应非 JSON", file=sys.stderr)
        return 1

    data = payload.get("data") if isinstance(payload, dict) else None
    if status != 200 or not isinstance(data, dict):
        print(f"更新失败：HTTP {status} {json.dumps(payload, ensure_ascii=False)}", file=sys.stderr)
        return 1

    updated = list(prepared["body"]["elements"].keys())
    try:
        mark_done(task_dir, updated)
    except (OSError, json.JSONDecodeError) as error:
        print(f"错误：作品已更新，但无法写回 meta.json：{error}", file=sys.stderr)
        return 1

    print(
        json.dumps(
            {
                "ok": True,
                "id": data.get("id") or work_id,
                "title": data.get("title"),
                "editUrl": edit_url(api_base, data.get("id") or work_id),
                "updated": updated,
                "dropped": prepared["dropped"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
