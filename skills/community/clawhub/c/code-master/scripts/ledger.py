#!/usr/bin/env python3
"""错误与经验账本：结构化校验、编号分配、原子追加与晋升建议。

数据全部存放在调用者通过 --index 指定的 json 中，脚本本身不内置任何路径。
--promote 只打印建议，绝不改动任何规则文件。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta

REQUIRED_FIELDS = [
    "id", "type", "category", "title", "wrong_point", "right_rule",
    "blind_spot", "recurrence_count", "tasks", "date", "status",
]
TYPE_DOMAIN = {
    "err": {"misjudgment", "regression", "oversight", "environment", "process"},
    "suc": {"technique", "pattern", "shortcut", "insight", "tooling"},
}
STATUS_DOMAIN = {"open", "watching", "promoted", "closed"}
ID_RE = re.compile(r"^(ERR|SUC)-(\d{8})-(\d{3})$")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: 参数错误：{message}\n")


def empty_store() -> dict:
    return {"version": 1, "books": {"err": {"entries": []}, "suc": {"entries": []}}}


def load_store(path: str) -> dict:
    if not os.path.exists(path):
        return empty_store()
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or "books" not in data:
        raise ValueError("索引文件结构不合法：缺少 books 字段")
    for book in ("err", "suc"):
        data["books"].setdefault(book, {"entries": []})
        if not isinstance(data["books"][book].get("entries"), list):
            raise ValueError(f"索引文件结构不合法：books.{book}.entries 必须是列表")
    return data


def validate_entry(entry: dict, book: str, known_ids: set | None = None) -> list:
    errors = []
    if not isinstance(entry, dict):
        return ["条目必须是对象"]
    for field in REQUIRED_FIELDS:
        if field not in entry:
            errors.append(f"缺少字段：{field}")
    if errors:
        return errors

    eid = entry["id"]
    m = ID_RE.match(str(eid)) if isinstance(eid, str) else None
    if not m:
        errors.append(f"id 格式不合法：{eid}（应为 ERR|SUC-YYYYMMDD-NNN）")
    else:
        prefix = "ERR" if book == "err" else "SUC"
        if m.group(1) != prefix:
            errors.append(f"id 前缀与账本不符：{eid}（{book} 应为 {prefix}）")

    # 用 isinstance 前置校验，避免 list/dict 等不可哈希值触发 TypeError 崩溃
    t = entry["type"]
    if not isinstance(t, str) or t not in TYPE_DOMAIN[book]:
        errors.append(f"type 不在 {book} 值域内：{t}（可选：{sorted(TYPE_DOMAIN[book])}）")
    st = entry["status"]
    if not isinstance(st, str) or st not in STATUS_DOMAIN:
        errors.append(f"status 不合法：{st}")

    rc = entry["recurrence_count"]
    if not isinstance(rc, int) or isinstance(rc, bool) or rc < 0:
        errors.append(f"recurrence_count 必须是非负整数：{rc}")

    tasks = entry["tasks"]
    if not isinstance(tasks, list) or not tasks or not all(isinstance(t, str) and t.strip() for t in tasks):
        errors.append("tasks 必须是非空字符串数组")

    try:
        datetime.strptime(str(entry["date"]), "%Y-%m-%d")
    except (ValueError, TypeError):
        errors.append(f"date 格式不合法：{entry['date']}（应为 YYYY-MM-DD）")

    if known_ids is not None and eid in known_ids:
        errors.append(f"id 重复：{eid}")
    return errors


def rebuild_index(store: dict, book: str) -> None:
    entries = store["books"][book]["entries"]
    entries.sort(key=lambda e: str(e.get("id", "")))
    store["books"][book]["index"] = {str(e["id"]): True for e in entries}


def atomic_write(path: str, store: dict) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(store, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp, path)


def next_id(store: dict, book: str) -> str:
    prefix = "ERR" if book == "err" else "SUC"
    today = datetime.now().strftime("%Y%m%d")
    max_seq = 0
    entries = store["books"][book]["entries"]
    indexed = store["books"][book].get("index", {})
    for eid in list(indexed.keys()) + [str(e.get("id", "")) for e in entries]:
        m = ID_RE.match(eid)
        if m and m.group(1) == prefix:
            seq = int(m.group(3))
            if seq > max_seq:
                max_seq = seq
    return f"{prefix}-{today}-{max_seq + 1:03d}"


def promote_suggestions(store: dict, book: str) -> list:
    today = datetime.now().date()
    cutoff = today - timedelta(days=30)
    out = []
    for entry in store["books"][book]["entries"]:
        try:
            d = datetime.strptime(str(entry["date"]), "%Y-%m-%d").date()
        except (ValueError, TypeError):
            continue
        tasks = entry.get("tasks", [])
        distinct = len(set(tasks)) if isinstance(tasks, list) else 0
        rc = entry.get("recurrence_count", 0)
        if rc >= 3 and distinct >= 2 and cutoff <= d <= today:
            out.append({
                "id": entry.get("id"),
                "title": entry.get("title"),
                "recurrence_count": rc,
                "task_span": distinct,
                "date": str(entry.get("date")),
                "right_rule": entry.get("right_rule"),
            })
    return out


def main(argv=None) -> int:
    parser = Parser(description="错误/经验账本：校验、编号、追加与晋升建议（只建议，不改规则）。")
    parser.add_argument("--book", required=True, choices=["err", "suc"], help="账本：err 错误册 / suc 经验册")
    parser.add_argument("--index", required=True, help="索引 json 路径（数据存放处）")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="校验索引文件中全部条目")
    group.add_argument("--next-id", action="store_true", help="返回下一个可用编号")
    group.add_argument("--add", help="追加该 json 文件中的条目并重建索引")
    group.add_argument("--promote", action="store_true", help="打印满足晋升条件的建议")
    args = parser.parse_args(argv)

    try:
        store = load_store(args.index)
    except (OSError, ValueError) as exc:
        print(f"读取索引失败：{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    book = args.book
    entries = store["books"][book]["entries"]

    if args.check:
        problems = []
        seen = set()
        for entry in entries:
            eid = str(entry.get("id", "<无 id>")) if isinstance(entry, dict) else "<非对象>"
            problems.extend([f"{eid}: {p}" for p in validate_entry(entry, book, seen)])
            seen.add(eid)
        if problems:
            for p in problems:
                print(f"[invalid] {p}")
            print(f"校验未通过：{len(problems)} 处问题")
            return 1
        print(f"OK：{book} 账本 {len(entries)} 条记录全部通过校验")
        return 0

    if args.next_id:
        print(next_id(store, book))
        return 0

    if args.add:
        try:
            with open(args.add, "r", encoding="utf-8") as fh:
                incoming = json.load(fh)
        except (OSError, ValueError) as exc:
            print(f"读取待追加条目失败：{type(exc).__name__}: {exc}", file=sys.stderr)
            return 1
        items = incoming if isinstance(incoming, list) else [incoming]
        known = {str(e.get("id", "")) for e in entries}
        problems = []
        for item in items:
            problems.extend([f"{item.get('id', '?')}: {p}" for p in validate_entry(item, book, known)])
            if isinstance(item, dict):
                known.add(str(item.get("id", "")))
        if problems:
            for p in problems:
                print(f"[invalid] {p}")
            print("校验未通过，未写入磁盘")
            return 1
        entries.extend(items)
        rebuild_index(store, book)
        try:
            atomic_write(args.index, store)
        except OSError as exc:
            print(f"写入索引失败：{type(exc).__name__}", file=sys.stderr)
            return 1
        print(f"已追加 {len(items)} 条到 {book} 账本并重建索引")
        return 0

    if args.promote:
        suggestions = promote_suggestions(store, book)
        if not suggestions:
            print(f"{book} 账本暂无满足晋升条件的条目（需复发≥3、跨≥2任务、30天内）")
            return 0
        print(f"{book} 账本晋升建议（仅建议，不改动规则文件）：")
        for s in suggestions:
            print(f"- {s['id']}《{s['title']}》 复发={s['recurrence_count']} "
                  f"覆盖任务={s['task_span']} 日期={s['date']}")
            print(f"  建议晋升为长期规则：{s['right_rule']}")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
