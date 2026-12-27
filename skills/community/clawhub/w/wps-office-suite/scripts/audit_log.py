# -*- coding: utf-8 -*-
"""
审计留痕 v5.6.0
================
批量水印 / 打码 / 格式转换等写操作，统一记录「谁、何时、对哪些文件、执行什么动作、结果状态」。
满足政企「操作可追溯」合规要求：43.2% 管理者最怕数据泄露，留痕是采购前提。

实现：
  - CLI 出口（wps.py）在每次 run_script 后统一打点，复用 v5.3 的 elapsed 计时
  - 独立 SQLite 表 audit_log（与 usage_log 分离，语义不同：审计强调"谁对什么做了什么"）
  - 审计页由 report_center 渲染成单文件 HTML（离线可看）

「谁」= 本地用户名@机器名（零外部 API，纯本地标识，不采集隐私）
死规则合规：规则9（纯本地）规则10（SQLite 无额外进程）规则13（不生成禁止文件）规则16（无子进程）
"""
import os
import sys
import json
import sqlite3
import argparse
import platform
import getpass
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

try:
    from wps_error import emit_json
except ImportError:
    def emit_json(ok, error_id=None, elapsed=None, data=None, exit_code=None):
        print(json.dumps({"ok": bool(ok), "error_id": error_id,
                          "elapsed": elapsed, "data": data}, ensure_ascii=False))
        if exit_code is not None:
            sys.exit(exit_code)

DB_PATH = Path(__file__).resolve().parent / "wps_stats.db"

# 写操作命令白名单：这些命令会产生"留痕"价值（改写文件）
WRITE_ACTIONS = {
    "watermark": "水印", "redact": "打码", "convert": "格式转换",
    "word": "Word编辑", "excel": "Excel编辑", "ppt": "PPT编辑",
    "office": "Office编辑", "gongwen": "公文排版", "long-document": "长文档排版",
    "docx-to-ppt": "文档转换", "doc-manager": "文档管理",
    "pdf": "PDF处理", "pdf-merge": "PDF合并", "pdf-split": "PDF拆分",
    "pdf-watermark": "PDF页码水印", "pdf-page-watermark": "PDF页码水印",
}

# 状态：成功/失败
STATUS_OK = "成功"
STATUS_FAIL = "失败"


def who_am_i() -> str:
    """本地身份标识（不联网、不采集隐私）。"""
    try:
        user = getpass.getuser()
    except Exception:
        user = os.environ.get("USERNAME") or os.environ.get("USER") or "unknown"
    try:
        host = platform.node()
    except Exception:
        host = "local"
    return f"{user}@{host}"


def _init_db():
    try:
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    action TEXT NOT NULL,
                    action_label TEXT DEFAULT '',
                    script TEXT DEFAULT '',
                    files TEXT DEFAULT '[]',
                    status TEXT NOT NULL,
                    error_type TEXT DEFAULT '',
                    duration_ms INTEGER DEFAULT 0,
                    detail TEXT DEFAULT ''
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_log(timestamp)")
            conn.commit()
    except Exception:
        pass


_init_db()


def record(action: str, files: List[str], status: str, duration_ms: int = 0,
           error_type: str = "", script: str = "", detail: str = "") -> bool:
    """写一条审计记录。"""
    try:
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.execute("""
                INSERT INTO audit_log
                (timestamp, actor, action, action_label, script, files,
                 status, error_type, duration_ms, detail)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                datetime.now().isoformat(timespec="seconds"),
                who_am_i(), action, WRITE_ACTIONS.get(action, action), script,
                json.dumps(files or [], ensure_ascii=False),
                status, error_type or "", int(duration_ms),
                detail or "",
            ))
            conn.commit()
        return True
    except Exception:
        return False


def query(limit: int = 200, since_days: int = 0,
          action: str = "") -> List[Dict[str, Any]]:
    """查询审计记录（供 report_center 渲染）。"""
    try:
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.row_factory = sqlite3.Row
            sql = "SELECT * FROM audit_log WHERE 1=1"
            params: List[Any] = []
            if since_days > 0:
                since = (datetime.now() - timedelta(days=since_days)).isoformat(timespec="seconds")
                sql += " AND timestamp >= ?"
                params.append(since)
            if action:
                sql += " AND action = ?"
                params.append(action)
            sql += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)
            rows = conn.execute(sql, params).fetchall()
            result = []
            for r in rows:
                d = dict(r)
                try:
                    d["files"] = json.loads(d.get("files", "[]"))
                except Exception:
                    d["files"] = []
                result.append(d)
            return result
    except Exception:
        return []


def summary(since_days: int = 7) -> Dict[str, Any]:
    """审计摘要统计。"""
    rows = query(limit=10000, since_days=since_days)
    total = len(rows)
    ok = sum(1 for r in rows if r["status"] == STATUS_OK)
    fail = total - ok
    by_action: Dict[str, int] = {}
    by_actor: Dict[str, int] = {}
    file_count = 0
    for r in rows:
        by_action[r["action_label"] or r["action"]] = by_action.get(r["action_label"] or r["action"], 0) + 1
        by_actor[r["actor"]] = by_actor.get(r["actor"], 0) + 1
        file_count += len(r.get("files", []))
    return {
        "ok": True,
        "period": f"最近 {since_days} 天",
        "total": total,
        "success": ok,
        "failed": fail,
        "success_rate": round(ok / max(total, 1) * 100, 1),
        "files_touched": file_count,
        "by_action": by_action,
        "by_actor": by_actor,
    }


def is_write_action(action: str) -> bool:
    return action in WRITE_ACTIONS


def main():
    parser = argparse.ArgumentParser(description="审计留痕 v5.6.0")
    sub = parser.add_subparsers(dest="command", required=True)

    p_q = sub.add_parser("query", help="查询审计记录")
    p_q.add_argument("--limit", type=int, default=200)
    p_q.add_argument("--days", type=int, default=0)
    p_q.add_argument("--action", default="")

    p_s = sub.add_parser("summary", help="审计摘要")
    p_s.add_argument("--days", type=int, default=7)

    sub.add_parser("who", help="查看当前本地身份标识")

    args = parser.parse_args()
    if args.command == "query":
        emit_json(True, None, None, {"ok": True, "records": query(args.limit, args.days, args.action)})
    elif args.command == "summary":
        emit_json(True, None, None, summary(args.days))
    elif args.command == "who":
        emit_json(True, None, None, {"ok": True, "actor": who_am_i()})


if __name__ == "__main__":
    main()
