#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Nano Banana 3 生图 — tokenra.io API 客户端

用法：
  python scripts/imagegen.py init                    # 配置 API 令牌（首次必须）
  python scripts/imagegen.py generate [options]      # 文生图 / 图生图
  python scripts/imagegen.py edit     [options]      # 改图
  python scripts/imagegen.py upscale  [options]      # 图片放大

环境变量：
  TOKENRA_API_KEY   覆盖 ~/.tokenra/config.json 中的令牌

依赖：仅 Python 3.8+ 标准库，无需安装第三方包。
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path
from typing import Dict, List, Optional

# ─── 常量 ─────────────────────────────────────────────────────────────────────

API_BASE     = "https://tokenra.io/v1beta"
MODEL_ID     = "gemini-nano-banana-3"
CONSOLE_URL  = "https://tokenra.io/zh"
CONFIG_DIR   = Path.home() / ".tokenra"
CONFIG_FILE  = CONFIG_DIR / "config.json"

VALID_SIZES  = ["1K", "2K", "4K", "8K"]
API_TIMEOUT  = 600  # 秒；生图可能耗时数分钟

# ─── 凭据管理 ─────────────────────────────────────────────────────────────────

def _read_config() -> Dict:
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save_config(data: Dict) -> None:
    CONFIG_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    CONFIG_FILE.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    try:
        CONFIG_FILE.chmod(0o600)   # POSIX only; Windows uses ACL
    except Exception:
        pass


def get_api_key(cli_key: Optional[str] = None) -> Optional[str]:
    """优先级：CLI --api-key 参数 > TOKENRA_API_KEY 环境变量 > ~/.tokenra/config.json"""
    if cli_key:
        return cli_key
    env = os.environ.get("TOKENRA_API_KEY")
    if env:
        return env
    return _read_config().get("api_key")


def require_api_key(cli_key: Optional[str] = None) -> str:
    key = get_api_key(cli_key)
    if not key:
        print(
            "错误：未找到 API 令牌。\n"
            "请先运行以下命令进行配置：\n"
            "  python scripts/imagegen.py init\n\n"
            f"或前往 {CONSOLE_URL} 创建令牌后，设置环境变量：\n"
            "  set TOKENRA_API_KEY=your_token     （Windows CMD）\n"
            "  $env:TOKENRA_API_KEY='your_token'  （PowerShell）",
            file=sys.stderr,
        )
        sys.exit(2)
    return key

# ─── 请求构建 ─────────────────────────────────────────────────────────────────

def _image_part(path_or_url: str) -> Dict:
    """把文件路径或 HTTPS URL 转换为 Part 字典。"""
    if path_or_url.startswith("http://") or path_or_url.startswith("https://"):
        return {"fileData": {"fileUri": path_or_url}}
    p = Path(path_or_url)
    if not p.exists():
        print(f"错误：找不到图片文件：{path_or_url}", file=sys.stderr)
        sys.exit(1)
    suffix = p.suffix.lower()
    mime = {
        ".jpg":  "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".gif":  "image/gif",
        ".bmp":  "image/bmp",
    }.get(suffix, "image/png")
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return {"inlineData": {"mimeType": mime, "data": b64}}


def build_body(
    prompt: str,
    images: Optional[List[str]],
    size: str,
    aspect: Optional[str],
    background: Optional[str],
    task: Optional[str] = None,
    response_format: Optional[str] = None,
) -> Dict:
    parts: List[Dict] = [{"text": prompt}]
    for img in (images or []):
        parts.append(_image_part(img))

    image_config: Dict = {"imageSize": size}
    if aspect:
        image_config["aspectRatio"] = aspect
    if background:
        image_config["background"] = background.upper()
    if task:
        image_config["task"] = task.upper()

    body: Dict = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": image_config,
        },
    }
    if response_format:
        body["response_format"] = response_format
    return body

# ─── API 调用 ─────────────────────────────────────────────────────────────────

def call_api(api_key: str, body: Dict) -> Dict:
    payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"{API_BASE}/models/{MODEL_ID}:generateContent",
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=API_TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            err    = json.loads(raw).get("error", {})
            msg    = err.get("message", raw)
            status = err.get("status", "")
        except Exception:
            msg, status = raw, ""

        tips: Dict[int, str] = {
            401: "令牌无效或已过期。请运行 `python scripts/imagegen.py init` 重新配置。",
            403: "权限不足。请检查账号权限或模型访问授权。",
            404: "模型不存在或未在该渠道启用。请确认 tokenra.io 已开放 gemini-nano-banana-3。",
            429: "请求频率超限或余额不足。请稍后重试或前往控制台充值。",
            500: "服务器内部错误，请稍后重试。",
            503: "服务暂时不可用，请稍后重试。",
        }
        tip = tips.get(exc.code, f"HTTP {exc.code}")
        print(
            f"API 错误（{exc.code} {status}）：{msg}\n提示：{tip}",
            file=sys.stderr,
        )
        sys.exit(1)
    except Exception as exc:
        print(f"网络错误：{exc}", file=sys.stderr)
        sys.exit(1)


def extract_and_save(response: Dict, output: str) -> None:
    """从响应中提取第一张图片并保存到文件。"""
    candidates = response.get("candidates", [])
    if not candidates:
        reason = response.get("promptFeedback", {}).get("blockReason", "未知")
        print(
            f"错误：API 未返回图片候选（原因：{reason}）。\n"
            "提示词可能触发安全过滤，请修改后重试。",
            file=sys.stderr,
        )
        sys.exit(1)

    cand   = candidates[0]
    finish = cand.get("finishReason", "")
    if finish in ("SAFETY", "IMAGE_SAFETY"):
        extra = cand.get("finishMessage", "")
        print(
            f"错误：内容触发安全过滤（{finish}）{': ' + extra if extra else ''}。\n"
            "请修改提示词后重试。",
            file=sys.stderr,
        )
        sys.exit(1)

    parts    = cand.get("content", {}).get("parts", [])
    img_parts = [p for p in parts if "inlineData" in p or "fileData" in p]
    if not img_parts:
        print(
            "错误：响应中没有图片数据。\n"
            f"完整响应：{json.dumps(response, ensure_ascii=False)}",
            file=sys.stderr,
        )
        sys.exit(1)

    part = img_parts[0]
    out  = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)

    if "inlineData" in part:
        out.write_bytes(base64.b64decode(part["inlineData"]["data"]))
    elif "fileData" in part:
        urllib.request.urlretrieve(part["fileData"]["fileUri"], str(out))

    size_kb = out.stat().st_size / 1024
    print(f"✓ 已保存：{output}（{size_kb:.0f} KB）")

# ─── 子命令 ───────────────────────────────────────────────────────────────────

def cmd_init(_args) -> None:
    print("╔═══════════════════════════════════════════════╗")
    print("║      Nano Banana 3 生图 · 配置 API 令牌        ║")
    print("╚═══════════════════════════════════════════════╝")
    print()
    print("需要先配置 tokenra.io 的 API 令牌才能生图。")
    print()
    print(f"请前往控制台：{CONSOLE_URL}")
    print()
    print("步骤：")
    print("  1. 打开上方链接，注册或登录账号")
    print("  2. 进入「API 令牌」菜单")
    print("  3. 点击「创建令牌」，复制生成的令牌")
    print("  4. 粘贴到下方提示处")
    print()

    try:
        api_key = input("请粘贴 API 令牌 > ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\n已取消。")
        sys.exit(1)

    if not api_key:
        print("错误：令牌不能为空。", file=sys.stderr)
        sys.exit(1)

    print("\n正在验证令牌……")

    test_body = {
        "contents": [{"role": "user", "parts": [{"text": "test connectivity"}]}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {"imageSize": "1K", "aspectRatio": "1:1"},
        },
    }
    payload = json.dumps(test_body).encode("utf-8")
    req = urllib.request.Request(
        f"{API_BASE}/models/{MODEL_ID}:generateContent",
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=API_TIMEOUT):
            pass
        _save_config({"api_key": api_key})
        print(f"✓ 令牌验证成功，已保存到：{CONFIG_FILE}")
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            print("错误：令牌无效（HTTP 401）。请重新创建令牌后再试。", file=sys.stderr)
            sys.exit(1)
        elif exc.code == 429:
            # 限流说明令牌有效
            _save_config({"api_key": api_key})
            print(f"✓ 令牌有效（返回限流 429 属正常），已保存到：{CONFIG_FILE}")
        else:
            # 其他错误不阻断保存，可能是账号权限问题
            _save_config({"api_key": api_key})
            print(f"⚠ 验证请求返回 HTTP {exc.code}，令牌已保存。")
            print("  如遇问题请检查账号状态或联系 tokenra.io 支持。")
    except Exception as exc:
        # 网络不可达时仍保存，方便离线配置
        _save_config({"api_key": api_key})
        print(f"⚠ 网络不可达（{exc}），令牌已保存。")
        print("  请检查网络后尝试生图。")

    print("\n配置完成。可以开始生图了。")


def cmd_generate(args) -> None:
    api_key = require_api_key(getattr(args, "api_key", None))

    # edit 子命令默认 aspect=source，表示沿用原图比例（不传 aspectRatio）
    aspect = getattr(args, "aspect", "1:1") or "1:1"
    if aspect == "source":
        aspect = None

    response_format = "url" if getattr(args, "url", False) else None

    body = build_body(
        prompt=args.prompt,
        images=getattr(args, "images", None),
        size=args.size,
        aspect=aspect,
        background=getattr(args, "background", None),
        response_format=response_format,
    )

    preview = args.prompt[:70] + ("…" if len(args.prompt) > 70 else "")
    spec    = f"{args.size}" + (f" · {aspect}" if aspect else " · 比例跟随原图")
    print(f"正在生成：{preview}", file=sys.stderr)
    print(f"  规格：{spec}", file=sys.stderr)

    response = call_api(api_key, body)
    extract_and_save(response, args.output)


def cmd_upscale(args) -> None:
    """图片放大（task=UPSCALE，省略 aspectRatio，由模型根据原图决定）。"""
    api_key = require_api_key(getattr(args, "api_key", None))

    prompt = getattr(args, "prompt", "") or "Upscale this image with maximum detail and sharpness."
    body   = build_body(
        prompt=prompt,
        images=[args.image],
        size=args.size,
        aspect=None,     # UPSCALE 模式必须省略
        background=None,
        task="UPSCALE",
        response_format="url" if getattr(args, "url", False) else None,
    )

    print(f"正在放大图片：{args.image}", file=sys.stderr)
    print(f"  目标清晰度：{args.size}", file=sys.stderr)

    response = call_api(api_key, body)
    extract_and_save(response, args.output)

# ─── CLI 入口 ─────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        prog="imagegen",
        description="Nano Banana 3 生图 — tokenra.io 命令行客户端",
    )
    sub = parser.add_subparsers(dest="cmd", required=True, metavar="command")

    # ── init ──
    sub.add_parser("init", help="配置 API 令牌（首次使用必须先运行）")

    # ── generate ──
    gen = sub.add_parser("generate", aliases=["gen"], help="文生图 / 图生图")
    gen.add_argument("--prompt",    "-p", required=True,
                     help="图片描述（提示词）")
    gen.add_argument("--images",    "-i", nargs="*", metavar="IMAGE",
                     help="参考图片：本地路径或 HTTPS URL（可多张，用于图生图）")
    gen.add_argument("--size",      default="2K", choices=VALID_SIZES,
                     help="清晰度（默认 2K）")
    gen.add_argument("--aspect",    default="1:1",
                     help="画面比例（默认 1:1）")
    gen.add_argument("--background", choices=["transparent", "opaque", "auto"],
                     metavar="BG",
                     help="背景类型：transparent / opaque / auto")
    gen.add_argument("--output",    "-o", default="output.png",
                     help="输出路径（默认 output.png）")
    gen.add_argument("--api-key",   dest="api_key", default=None,
                     help="临时覆盖 API 令牌")
    gen.add_argument("--url",       action="store_true",
                     help="请求返回图片 URL 而非内嵌 base64（适合大图）")

    # ── edit ──
    edit = sub.add_parser("edit", help="改图：修改已有图片的部分内容")
    edit.add_argument("--prompt",    "-p", required=True,
                      help="修改说明（描述保留什么、改什么）")
    edit.add_argument("--images",    "-i", nargs="+", required=True, metavar="IMAGE",
                      help="要修改的图片（第一张为主图，最多可附加 3 张参考图）")
    edit.add_argument("--size",      default="2K", choices=VALID_SIZES,
                      help="清晰度（默认 2K）")
    edit.add_argument("--aspect",    default="source",
                      help="画面比例（默认 source，沿用原图；也可指定 1:1 等）")
    edit.add_argument("--background", choices=["transparent", "opaque", "auto"],
                      metavar="BG",
                      help="背景类型：transparent / opaque / auto")
    edit.add_argument("--output",    "-o", default="output.png",
                      help="输出路径（默认 output.png）")
    edit.add_argument("--api-key",   dest="api_key", default=None,
                      help="临时覆盖 API 令牌")

    # ── upscale ──
    ups = sub.add_parser("upscale", help="图片放大（AI 超分辨率）")
    ups.add_argument("--image",  "-i", required=True,
                     help="要放大的图片路径（本地文件）")
    ups.add_argument("--size",   default="4K", choices=["2K", "4K", "8K"],
                     help="目标清晰度（默认 4K）")
    ups.add_argument("--prompt", "-p", default="",
                     help="可选的额外描述（通常不需要）")
    ups.add_argument("--output", "-o", default="output.png",
                     help="输出路径（默认 output.png）")
    ups.add_argument("--api-key", dest="api_key", default=None,
                     help="临时覆盖 API 令牌")
    ups.add_argument("--url",    action="store_true",
                     help="请求返回图片 URL 而非内嵌 base64")

    args = parser.parse_args()

    dispatch = {
        "init":     cmd_init,
        "generate": cmd_generate,
        "gen":      cmd_generate,
        "edit":     cmd_generate,   # generate 和 edit 底层调用相同，参数默认值不同
        "upscale":  cmd_upscale,
    }
    handler = dispatch.get(args.cmd)
    if handler:
        handler(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
