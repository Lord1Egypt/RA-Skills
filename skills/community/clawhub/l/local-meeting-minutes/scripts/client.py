#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
client.py — 短生命周期客户端入口

本文件是 run.ps1 的调用目标，负责：
1. 确保 server.py 正在运行（自动启动）
2. 通过 HTTP API 提交音频处理请求
3. 轮询结果并格式化输出
4. 处理模型下载超时（退出码 3）

内部复用 cli.py 的核心逻辑，保持与现有测试和 Agent 集成的兼容性。
"""

from __future__ import annotations
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

# 脚本所在目录
SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent

# 默认服务地址
DEFAULT_HOST = os.environ.get("MINUTES_HOST", "127.0.0.1")
DEFAULT_PORT = int(os.environ.get("MINUTES_PORT", "8765"))
DEFAULT_BASE = f"http://{DEFAULT_HOST}:{DEFAULT_PORT}"


def _ensure_server_running() -> bool:
    """确保 server.py 正在运行，如未运行则后台启动"""
    import httpx

    # 先探测是否已运行
    try:
        r = httpx.get(f"{DEFAULT_BASE}/health", timeout=2.0)
        if r.status_code == 200:
            return True
    except Exception:
        pass

    # 后台启动 server.py
    print("[INFO] 正在启动本地服务（首次启动需加载模型，约 7-10 秒）...")
    python = sys.executable
    server_script = str(SCRIPTS_DIR / "server.py")
    # 用 CREATE_NEW_PROCESS_GROUP 后台启动，不阻塞当前会话
    kwargs = {}
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | 0x00000008  # DETACHED_PROCESS
    else:
        kwargs["start_new_session"] = True

    subprocess.Popen(
        [python, server_script],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        cwd=str(ROOT),
        **kwargs,
    )

    # 等待就绪（最多 60 秒，考虑模型下载）
    for i in range(60):
        time.sleep(1)
        try:
            r = httpx.get(f"{DEFAULT_BASE}/health", timeout=2.0)
            if r.status_code == 200:
                print("[INFO] 服务已就绪")
                return True
        except Exception:
            pass
        if i % 5 == 4:
            print(f"[INFO] 等待服务就绪... ({i + 1}s)")

    print("[ERROR] 服务启动超时（60s）")
    return False


def _submit_and_wait(file_path: str, fmt: str, style: str, language: str,
                     diarize: bool, redact: bool, timeout: int = 600) -> dict:
    """提交音频处理请求并等待结果"""
    import httpx

    abs_path = str(Path(file_path).resolve())
    if not Path(abs_path).exists():
        print(f"[ERROR] 文件不存在: {abs_path}")
        sys.exit(2)

    payload = {
        "file_path": abs_path,
        "output_format": fmt,
        "summary_style": style,
        "language_hint": language,
        "enable_diarization": diarize,
        "enable_redaction": redact,
    }

    print(f"[INFO] 提交音频: {abs_path}")
    print(f"[INFO] 参数: format={fmt}, style={style}, language={language}, diarize={diarize}, redact={redact}")

    try:
        r = httpx.post(f"{DEFAULT_BASE}/v1/minutes", json=payload, timeout=30.0)
        r.raise_for_status()
    except Exception as e:
        print(f"[ERROR] 提交失败: {e}")
        sys.exit(4)

    task = r.json()
    task_id = task.get("task_id")
    if not task_id:
        print(f"[ERROR] 未返回 task_id: {task}")
        sys.exit(4)

    print(f"[INFO] 任务已提交: {task_id}")

    # 轮询结果
    start = time.time()
    while time.time() - start < timeout:
        time.sleep(2)
        try:
            r = httpx.get(f"{DEFAULT_BASE}/v1/minutes/{task_id}", timeout=10.0)
            r.raise_for_status()
        except Exception as e:
            print(f"[WARN] 轮询失败: {e}")
            continue

        result = r.json()
        status = result.get("status", "")

        if status == "done":
            elapsed = time.time() - start
            print(f"[OK] 处理完成（耗时 {elapsed:.1f}s）")
            return result
        elif status == "failed":
            print(f"[ERROR] 处理失败: {result.get('error', 'unknown')}")
            sys.exit(4)
        elif status == "downloading":
            print(f"[INFO] 正在下载模型... {result.get('progress', '')}")
        elif status == "processing":
            pct = result.get("progress", "")
            if pct:
                print(f"[INFO] 处理中... {pct}")
        else:
            print(f"[INFO] 状态: {status}")

    print(f"[ERROR] 处理超时（{timeout}s）")
    print("[HINT] 如模型下载超时，请运行: scripts\\run.ps1 --continue")
    sys.exit(3)


def _format_output(result: dict, fmt: str) -> str:
    """格式化输出"""
    output = result.get("output", {})
    if fmt == "json":
        import json
        return json.dumps(output, ensure_ascii=False, indent=2)
    elif fmt == "text":
        minutes = output.get("minutes", {})
        lines = []
        lines.append(f"会议主题: {minutes.get('topic', '未识别')}")
        lines.append(f"时长: {minutes.get('duration', '未知')}")
        lines.append("")
        lines.append("【议题】")
        for t in minutes.get("topics", []):
            lines.append(f"  - {t.get('title', '')} ({t.get('time_range', '')})")
        lines.append("")
        lines.append("【决议项】")
        for d in minutes.get("decisions", []):
            lines.append(f"  - {d.get('decision', '')}")
            lines.append(f"    溯源: {d.get('source_span', 'pending_confirm')}")
            lines.append(f"    说话人: {d.get('speaker', '?')}  置信度: {d.get('confidence', 0):.2f}")
        lines.append("")
        lines.append("【待办事项】")
        for a in minutes.get("action_items", []):
            lines.append(f"  - {a.get('task', '')}  负责人: {a.get('owner', '?')}  截止: {a.get('due', '?')}")
        lines.append("")
        lines.append("【摘要】")
        lines.append(f"  {minutes.get('summary', '')}")
        return "\n".join(lines)
    else:  # markdown
        return output.get("markdown", str(output))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="本地会议纪要智能提取客户端",
        usage="run.ps1 <音频文件> [选项]",
    )
    parser.add_argument("file_path", nargs="?", help="音频/视频文件路径")
    parser.add_argument("--format", default="markdown", choices=["markdown", "json", "text"],
                        help="输出格式（默认: markdown）")
    parser.add_argument("--style", default="concise", choices=["concise", "detailed", "bullet"],
                        help="摘要风格（默认: concise）")
    parser.add_argument("--language", default="auto", choices=["zh", "en", "auto"],
                        help="语言提示（默认: auto）")
    parser.add_argument("--no-diarize", action="store_true", help="禁用说话人分离")
    parser.add_argument("--no-redact", action="store_true", help="禁用敏感信息脱敏")
    parser.add_argument("--continue", dest="resume", action="store_true",
                        help="续传上次中断的任务（用于模型下载超时后）")
    parser.add_argument("--timeout", type=int, default=600, help="超时秒数（默认: 600）")
    args = parser.parse_args()

    # --continue 模式：重新触发服务，让 server 继续下载
    if args.resume:
        print("[INFO] --continue 模式：重新连接服务以续传模型下载...")
        if _ensure_server_running():
            print("[OK] 服务已就绪，请重新运行以提交音频")
            return 0
        else:
            print("[ERROR] 服务启动失败")
            return 3

    if not args.file_path:
        parser.print_help()
        return 1

    # 确保服务运行
    if not _ensure_server_running():
        return 4

    # 提交并等待
    result = _submit_and_wait(
        file_path=args.file_path,
        fmt=args.format,
        style=args.style,
        language=args.language,
        diarize=not args.no_diarize,
        redact=not args.no_redact,
        timeout=args.timeout,
    )

    # 格式化输出
    output = _format_output(result, args.format)
    print()
    print("=" * 60)
    print(output)
    print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
