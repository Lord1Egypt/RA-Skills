#!/usr/bin/env python3
"""UAMS 一键初始化：生成开箱即用的 uams-root（新用户无需迁移即可写入）。

只读复制本技能自带的 uams/ 引擎到目标 root，并预置 bootstrap 写源权威状态。
不改引擎代码、不联网、不依赖第三方包、幂等可重跑。
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

MANIFEST_ID = "uams-bootstrap-v1"
SUPPORTED_IDENTITIES = ["workbuddy", "claude", "codex", "trae", "kiro", "dsh"]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _write_text(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _engine_src() -> Path:
    # scripts/init_uams.py -> .. -> uams-memory/ -> uams/
    return Path(__file__).resolve().parents[1] / "uams"


def _deploy_uams_pkg(root: Path, force: bool) -> None:
    dst = root / "uams"
    if dst.exists():
        if not force:
            print(f"[skip] 已存在 {dst}（用 --force 覆盖）")
            return
        shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(
        _engine_src(),
        dst,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".hypothesis", "pytest_cache"),
    )


def _make_skeleton(root: Path) -> None:
    for ident in SUPPORTED_IDENTITIES:
        (root / "memory" / ident).mkdir(parents=True, exist_ok=True)
    (root / "memory" / "global").mkdir(parents=True, exist_ok=True)
    (root / "index").mkdir(parents=True, exist_ok=True)
    (root / "audit").mkdir(parents=True, exist_ok=True)
    (root / "migration" / "acceptance").mkdir(parents=True, exist_ok=True)


def _bootstrap_authority(root: Path) -> None:
    now = _now_iso()
    acceptance = {
        "manifestId": MANIFEST_ID,
        "validatedEntryCount": 0,
        "validatedAt": now,
        "result": "success",
        "failures": [],
    }
    _write_text(
        root / "migration" / "acceptance" / f"{MANIFEST_ID}.json",
        json.dumps(acceptance, indent=2, ensure_ascii=False),
    )
    state = {
        "source": "uams",
        "manifestId": MANIFEST_ID,
        "transitionedAt": now,
    }
    _write_text(
        root / "migration" / "write-source-state.json",
        json.dumps(state, indent=2, ensure_ascii=False),
    )


def _make_entry_files(root: Path, identity: str) -> None:
    # 入口文件放在 uams-root 的【上一级】，与引擎 discover 报告的位置一致
    entry_dir = root.parent
    entry_dir.mkdir(parents=True, exist_ok=True)
    canonical = root.parent  # 与 discover 报告的 canonicalRoot 对齐
    entry_json = {
        "canonicalRoot": str(canonical),
        "schemaVersion": "1.0",
        "supportedAIIdentities": SUPPORTED_IDENTITIES,
        "discoveryFiles": [
            str(entry_dir / "UAMS_ENTRY.json"),
            str(entry_dir / "UAMS_ENTRY.md"),
        ],
        "note": "本文件是 UAMS 的'地图'（人/机可读）。CLI 不消费它；各 AI 接入时读取它来定位 uams-root 与可用身份。",
        "initializedBy": "uams-memory skill init_uams.py",
        "initializedAt": _now_iso(),
    }
    _write_text(
        entry_dir / "UAMS_ENTRY.json",
        json.dumps(entry_json, indent=2, ensure_ascii=False),
    )
    md = (
        "# UAMS 入口地图\n\n"
        "这是统一记忆系统（Universal AI Memory System）的本地根。\n\n"
        f"- **权威根（uams-root）**：`{root}`\n"
        f"- **默认 AI 身份**：`{identity}`\n"
        "- **支持身份**：" + ", ".join(SUPPORTED_IDENTITIES) + "\n\n"
        "## 目录速览\n"
        "- `uams/`：记忆引擎代码（纯标准库，零依赖）\n"
        "- `memory/`：实际记忆内容，按身份分子目录（`global/` 为跨项目通用记忆）\n"
        "- `migration/`：写源权威状态与迁移验收记录（勿手改）\n"
        "- `index/`：检索索引（派生产物，`health --repair` 可重建）\n"
        "- `audit/`：治理审计日志\n\n"
        "## 开局三步（每个 AI 接入时执行）\n"
        "1. `python uams/uams_memory.py --ai-identity <你的身份> --uams-root <本目录> discover`\n"
        "2. `... status`  （确认看到 `uamsAuthoritative: true`）\n"
        "3. `... search \"关键词\" --scope project-active --project-path <你的项目>`\n\n"
        "详见随包 SKILL.md / references/README.md。\n"
    )
    _write_text(entry_dir / "UAMS_ENTRY.md", md)


def main() -> int:
    ap = argparse.ArgumentParser(description="UAMS 一键初始化")
    ap.add_argument("--uams-root", required=True, help="目标 UAMS 根目录")
    ap.add_argument("--identity", default="workbuddy", help="默认 AI 身份")
    ap.add_argument("--force", action="store_true", help="已存在 uams/ 时强制覆盖")
    ap.add_argument("--no-copy-pkg", action="store_true", help="仅生成配置/骨架，不复制引擎")
    args = ap.parse_args()
    root = Path(args.uams_root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    if not args.no_copy_pkg:
        _deploy_uams_pkg(root, args.force)
    _make_skeleton(root)
    _bootstrap_authority(root)
    _make_entry_files(root, args.identity)
    print(f"✓ UAMS 已初始化于：{root}")
    print(f"✓ 入口地图：{root.parent / 'UAMS_ENTRY.json'}")
    print(
        "✓ 下一步：python uams/uams_memory.py --ai-identity "
        f"{args.identity} --uams-root {root} status"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
