#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Qwen Image 3.5 Generator:text to image and photo editing with qwen-image-3.5 via wellapi.cc.
爱酷Qwen Image 3.5图片生成：通过 wellapi.cc 调用 qwen-image-3.5 出图和改图。

  status                              is an API key configured? / 查看是否已配置密钥
  init [--api-key sk-...]             check and save the key / 验证并保存密钥
  generate --prompt "..."             text to image / 文字生图
  edit --image FILE --prompt "..."    edit one reference image / 按一张参考图改图

Add --dry-run to generate or edit to see the size and estimated cost without generating or paying.
generate / edit 加 --dry-run 只看尺寸和预估费用，不生图、不扣费。
Python 3.8+ standard library only / 只依赖 Python 3.8+ 标准库。
"""

import argparse
import base64
import getpass
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

SITE = "https://wellapi.cc"
MODEL = "qwen-image-3.5"
USER_AGENT = "qwen-image-3-5-generator/1.0"
MIN_PIXELS = 512 * 512
MAX_PIXELS = 2048 * 2048
ONE_K_LIMIT = 2_250_000  # above this many pixels the 2K price applies / 超过这个像素数按 2K 档计费
MAX_REFERENCE_BYTES = 10 * 1024 * 1024
TIER_AREA = {"1k": 1024 * 1024, "2k": 2048 * 2048}
NETWORK_ERRORS = (OSError, ValueError, http.client.HTTPException)

SETUP_GUIDE = f"""No API key is configured yet. One-time setup:
1. Sign up or log in at {SITE}
2. Top up at {SITE}/wallet (a balance is required; prices are in Chinese yuan)
3. Create a key at {SITE}/keys (starts with sk-) and give it a spending limit
4. Provide the key. Safer: set WELLAPI_API_KEY, or run `init` in your own terminal.
   Quicker: paste it into your agent's chat (it stays in the chat history).

还没有配置 API 密钥，按下面 4 步操作（只需一次）：
1. 打开 {SITE} 注册账号并登录
2. 到「钱包」页面 {SITE}/wallet 充值，账户有余额才能生图
3. 到「API 密钥」页面 {SITE}/keys 创建密钥（sk- 开头），建议设一个额度上限
4. 提供密钥。更安全：设置环境变量 WELLAPI_API_KEY，或自己在终端运行 init；
   更省事：粘贴到 AI 工具对话框（密钥会留在聊天记录里）"""


class SkillError(Exception):
    """An error that can be shown to the user as is. / 可以直接讲给用户听的错误。"""


def both(english, chinese):
    return f"{english}\n{chinese}"


def config_path():
    folder = os.environ.get("WELLAPI_CONFIG_DIR")
    return (Path(folder) if folder else Path.home() / ".wellapi") / "config.json"


def read_config():
    try:
        data = json.loads(config_path().read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def load_key():
    return (os.environ.get("WELLAPI_API_KEY") or str(read_config().get("api_key") or "")).strip()


def mask(key):
    return key[:5] + "..." + key[-4:] if len(key) > 12 else "***"


def fetch(method, url, key=None, payload=None, timeout=60, limit=None):
    headers = {"User-Agent": USER_AGENT}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    if key:
        # Unredirected: the key is never forwarded if the server redirects elsewhere.
        # 跳转时不带密钥，避免被带到别的域名。
        request.add_unredirected_header("Authorization", "Bearer " + key)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read(limit)


def describe_failure(error):
    """Turn an HTTP error from the API into words for the user. / 把接口错误翻译成给用户的话。"""
    code = message = ""
    try:
        detail = json.loads(error.read().decode("utf-8", "replace"))["error"]
        code, message = str(detail.get("code") or ""), str(detail.get("message") or "")
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    reason = message.strip().splitlines()[0][:300] if message.strip() else ""
    if error.code == 401:  # a key with a used-up quota also gets 401 / 额度用完的限额密钥也返回 401
        return both(f"The API key was rejected: it may be mistyped, disabled, expired, or out of quota. "
                    f"Check it at {SITE}/keys, raise the limit or create a new one, then run init again.",
                    f"API 密钥不可用：可能填错、已停用、过期，或它的额度已用完。"
                    f"到 {SITE}/keys 查看，调高额度或重新创建后再运行 init。")
    if code in ("insufficient_user_quota", "pre_consume_token_quota_failed"):
        return both(f"Not enough balance or key quota. Top up at {SITE}/wallet or raise this key's limit at {SITE}/keys.",
                    f"余额或密钥额度不足。到 {SITE}/wallet 充值，或在 {SITE}/keys 调高这个密钥的额度。")
    if error.code == 403:
        return both(f"Not allowed (HTTP 403): {reason}", f"没有权限（HTTP 403）：{reason}")
    if error.code == 400:
        return both(f"The request was rejected (HTTP 400): {reason}", f"请求被拒绝（HTTP 400）：{reason}")
    if error.code == 413:
        return both("The reference image is too large; compress it and try again.", "参考图太大，请压缩后再试。")
    if error.code == 429:
        return both("Too many requests (HTTP 429); try again in a moment.", "请求太频繁（HTTP 429），过一会儿再试。")
    return both(f"Service unavailable (HTTP {error.code}): {reason}. Check {SITE}/usage-logs for a charge before retrying.",
                f"服务暂时不可用（HTTP {error.code}）：{reason}。先到 {SITE}/usage-logs 确认有没有扣费，再决定是否重试。")


def jpeg_size(data):
    position, turned = 2, False
    while position + 4 <= len(data) and data[position] == 0xFF:
        marker = data[position + 1]
        if marker == 0xFF:  # fill byte / 填充字节
            position += 1
            continue
        length = int.from_bytes(data[position + 2:position + 4], "big")
        segment = data[position + 4:position + 2 + length]
        if marker == 0xE1 and segment[:6] == b"Exif\0\0":
            turned = exif_turned(segment[6:])
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC) and len(segment) >= 5:
            height, width = int.from_bytes(segment[1:3], "big"), int.from_bytes(segment[3:5], "big")
            return ("image/jpeg", height, width) if turned else ("image/jpeg", width, height)
        position += 2 + length
    return None


def exif_turned(tiff):
    """EXIF orientation 5-8 means the photo is shown with width and height swapped. / 此时实际显示的宽高是对调的。"""
    order = {b"II": "little", b"MM": "big"}.get(tiff[:2])
    if not order:
        return False
    start = int.from_bytes(tiff[4:8], order)
    for index in range(int.from_bytes(tiff[start:start + 2], order)):
        entry = tiff[start + 2 + 12 * index:start + 14 + 12 * index]
        if int.from_bytes(entry[:2], order) == 0x0112:
            return 5 <= int.from_bytes(entry[8:10], order) <= 8
    return False


def image_info(data):
    """Return (mime, width, height) for PNG, JPEG or WEBP, otherwise None. / 认不出返回 None。"""
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return "image/png", int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    if data[:3] == b"\xff\xd8\xff":
        return jpeg_size(data)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP" and len(data) >= 30:
        kind = data[12:16]
        if kind == b"VP8X":
            return "image/webp", int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1
        if kind == b"VP8L":
            bits = int.from_bytes(data[21:25], "little")
            return "image/webp", (bits & 0x3FFF) + 1, (bits >> 14 & 0x3FFF) + 1
        if kind == b"VP8 ":
            return ("image/webp", int.from_bytes(data[26:28], "little") & 0x3FFF,
                    int.from_bytes(data[28:30], "little") & 0x3FFF)
    return None


def parse_ratio(text):
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*[:：]\s*(\d+(?:\.\d+)?)\s*", text)
    if not match or float(match[2]) == 0 or not 1 / 8 <= float(match[1]) / float(match[2]) <= 8:
        raise SkillError(both("Write the ratio as width:height, e.g. 3:4 or 16:9, from 1:8 to 8:1.",
                              "比例写成 宽:高，例如 3:4、16:9，范围 1:8 到 8:1"))
    return float(match[1]) / float(match[2])


def parse_size(text):
    match = re.fullmatch(r"\s*(\d{2,5})\s*[xX×*]\s*(\d{2,5})\s*", text)
    if not match:
        raise SkillError(both("Write the size as WIDTHxHEIGHT, e.g. 1024x1024.", "尺寸写成 宽x高，例如 1024x1024"))
    width, height = int(match[1]), int(match[2])
    if not MIN_PIXELS <= width * height <= MAX_PIXELS or not 1 / 8 <= width / height <= 8:
        raise SkillError(both("Size out of range: total pixels from 512x512 to 2048x2048, ratio from 1:8 to 8:1.",
                              "尺寸超出范围：总像素在 512x512 到 2048x2048 之间，比例在 1:8 到 8:1 之间"))
    return width, height


def size_for_ratio(ratio, res):
    """Pixel size for an aspect ratio and tier, in multiples of 16. / 取 16 的整数倍。"""
    ratio = min(max(ratio, 1 / 8), 8)
    width = int((TIER_AREA[res] * ratio) ** 0.5) // 16 * 16
    height = int((TIER_AREA[res] / ratio) ** 0.5) // 16 * 16
    return min(width, height * 8), min(height, width * 8)


def load_reference(value):
    """Return (the image value to send, (width, height) or None). / 返回 (发给接口的值, 尺寸)。"""
    if re.match(r"https?://", value, re.I):
        try:
            info = image_info(fetch("GET", value, limit=MAX_REFERENCE_BYTES))
        except NETWORK_ERRORS:
            info = None
        return value, info[1:] if info else None
    path = Path(value).expanduser()
    if not path.is_file():
        raise SkillError(both(f"Reference image not found: {value}", f"找不到参考图：{value}"))
    if path.stat().st_size > MAX_REFERENCE_BYTES:
        raise SkillError(both("The reference image is over 10 MB; compress it first.", "参考图超过 10 MB，请先压缩"))
    data = path.read_bytes()
    info = image_info(data)
    if not info:
        raise SkillError(both("Only PNG, JPEG and WEBP reference images are supported.", "参考图只支持 PNG、JPEG、WEBP"))
    encoded = base64.b64encode(data).decode("ascii")
    return f"data:{info[0]};base64,{encoded}", info[1:]


def live_price(pixels, count, references):
    """Estimate in CNY from the site's public price rule, or None. / 按网站公开的计费规则估价（元）。"""
    try:
        catalog = json.loads(fetch("GET", SITE + "/api/pricing", timeout=15))
        entry = next(item for item in catalog["data"] if item.get("model_name") == MODEL)
        tier = "1k" if pixels <= ONE_K_LIMIT else "2k"
        pattern = r'tier\("' + tier + r'",\s*outputs\s*\*\s*([\d.]+)\s*\+\s*refs\s*\*\s*([\d.]+)'
        per_image, per_reference = re.search(pattern, entry["billing_expr"]).groups()
        group = float(catalog.get("group_ratio", {}).get("default", 1))
        return (count * float(per_image) + references * float(per_reference)) / 1_000_000 * group
    except (*NETWORK_ERRORS, KeyError, TypeError, AttributeError, StopIteration):
        return None


def save_images(items, output):
    """Download the results. They are already paid for, so keep the link if a download fails. / 下载失败也留下链接。"""
    output = Path(output).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    for index, item in enumerate(items, 1):
        try:
            if item.get("b64_json"):
                data = base64.b64decode(item["b64_json"])
            else:
                data = fetch("GET", item["url"], timeout=300)
            info = image_info(data)
            suffix = {"image/jpeg": ".jpg", "image/webp": ".webp"}.get(info[0] if info else "", ".png")
            stem = output.stem if len(items) == 1 else f"{output.stem}-{index}"
            path, copy = output.with_name(stem + suffix), 1
            while path.exists():
                copy += 1
                path = output.with_name(f"{stem}({copy}){suffix}")
            path.write_bytes(data)
            size = f" ({info[1]}x{info[2]})" if info else ""
            print(f"Saved / 已保存: {path.resolve()}{size}")
        except (*NETWORK_ERRORS, KeyError) as error:
            print(both(f"Download {index} failed ({error}); use the link below.",
                       f"第 {index} 张下载失败，请用下面的链接手动下载"))
        if item.get("url"):
            print(f"Link, valid 24 hours / 链接（24 小时内有效）: {item['url']}")


def command_status(args):
    key = load_key()
    if not key:
        print(SETUP_GUIDE)
        return 2
    source = "WELLAPI_API_KEY" if os.environ.get("WELLAPI_API_KEY") else str(config_path())
    print(f"API key configured / 已配置密钥: {mask(key)} ({source})")
    return 0


def ask_key():
    if not sys.stdin.isatty():
        raise SkillError(both("No key given. Run init in your own terminal to type it (hidden), or add --api-key.",
                              "没有提供密钥。请在自己的终端运行 init 按提示输入（不显示），或加 --api-key。"))
    return getpass.getpass("wellapi.cc API key, input hidden / 粘贴 API 密钥（不显示）: ")


def command_init(args):
    key = (args.api_key if args.api_key is not None else ask_key()).strip()
    if not key.startswith("sk-"):
        raise SkillError(both("The key should start with sk-. Copy it in full from the API Keys page.",
                              "密钥应以 sk- 开头，请到「API 密钥」页面完整复制"))
    try:
        models = json.loads(fetch("GET", SITE + "/v1/models", key, timeout=30))["data"]
    except urllib.error.HTTPError as error:
        raise SkillError(describe_failure(error))
    except (*NETWORK_ERRORS, KeyError) as error:
        raise SkillError(both(f"Cannot reach {SITE}: {error}", f"连不上 {SITE}：{error}"))
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    config = read_config()
    config["api_key"] = key
    path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    print(both(f"Key {mask(key)} works and is saved to {path}", f"密钥 {mask(key)} 有效，已保存到 {path}"))
    if not any(model.get("id") == MODEL for model in models):
        print(both(f"Note: {MODEL} is not in this key's model list; check its model restriction at {SITE}/keys.",
                   f"注意：这个密钥的可用模型里没有 {MODEL}，请到 {SITE}/keys 检查它的模型限制。"))
    return 0


def command_image(args):
    key = load_key()
    if not key and not args.dry_run:
        print(SETUP_GUIDE)
        return 2
    if args.prompt is not None:
        prompt = args.prompt.strip()
    else:
        prompt = Path(args.prompt_file).read_text(encoding="utf-8-sig").strip()
    if not prompt:
        raise SkillError(both("The prompt is empty.", "提示词是空的"))

    reference, dimensions = load_reference(args.image) if args.image else (None, None)
    note = ""
    if args.size:
        width, height = parse_size(args.size)
    else:
        if args.ratio:
            ratio = parse_ratio(args.ratio)
        elif dimensions:
            ratio, note = dimensions[0] / dimensions[1], " (follows the reference image / 跟随参考图比例)"
        else:
            ratio = 1.0
            if reference:
                note = " (reference size unknown, using a square / 读不到参考图尺寸，按方图出)"
        width, height = size_for_ratio(ratio, args.res)

    price = live_price(width * height, args.n, 1 if reference else 0)
    print(f"Model / 模型: {MODEL}")
    print("Mode / 类型: " + ("edit with 1 reference image / 改图（1 张参考图）" if reference else "text to image / 文生图"))
    print(f"Size / 尺寸: {width}x{height}{note}")
    print(f"Images / 张数: {args.n}")
    if price is None:
        print(f"Cost / 费用: see / 见 {SITE}/pricing")
    else:
        print(f"Estimated cost / 预估费用: ¥{price:.3f} CNY (the actual charge counts / 以网站实际扣费为准)")
    if args.dry_run:
        print("Preview only: nothing generated, nothing charged. / 仅预览：没有生图，未扣费。")
        return 0

    payload = {"model": MODEL, "prompt": prompt, "size": f"{width}x{height}"}
    if args.n > 1:
        payload["n"] = args.n
    if reference:
        payload["image"] = reference
    print("Generating, usually 20 seconds to 2 minutes... / 正在生成，通常需要 20 秒到 2 分钟……",
          file=sys.stderr, flush=True)
    try:
        items = json.loads(fetch("POST", SITE + "/v1/images/generations", key, payload, args.timeout))["data"]
    except urllib.error.HTTPError as error:
        raise SkillError(describe_failure(error))
    except (*NETWORK_ERRORS, KeyError, TypeError) as error:
        raise SkillError(both(f"No result received ({error}). The request may still have run and been charged: "
                              f"check {SITE}/usage-logs before retrying.",
                              f"没有拿到结果。请求可能已在处理并扣费：先到 {SITE}/usage-logs 查看，确认没有记录再重试。"))
    if not items:
        raise SkillError(both(f"The API returned no image; check this request at {SITE}/usage-logs.",
                              f"接口没有返回图片，请到 {SITE}/usage-logs 查看这次请求"))
    save_images(items, args.output or f"qwen-image-output/qwen35-{time.strftime('%Y%m%d-%H%M%S')}.png")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description="Qwen Image 3.5 Generator (wellapi.cc) / 爱酷Qwen Image 3.5图片生成")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status", help="is a key configured? / 查看是否已配置密钥").set_defaults(run=command_status)
    init = commands.add_parser("init", help="check and save the key / 验证并保存密钥")
    init.add_argument("--api-key", help="omit to type it at a hidden prompt / 不填则在终端里隐藏输入")
    init.set_defaults(run=command_init)
    for name, help_text in (("generate", "text to image / 文字生图"), ("edit", "edit one reference image / 按一张参考图改图")):
        sub = commands.add_parser(name, help=help_text)
        if name == "edit":
            sub.add_argument("--image", required=True, help="local file or public https link / 本地图片或公开链接")
        prompt = sub.add_mutually_exclusive_group(required=True)
        prompt.add_argument("--prompt")
        prompt.add_argument("--prompt-file", help="UTF-8 text file / 命令行里中文乱码时用它")
        shape = sub.add_mutually_exclusive_group()
        shape.add_argument("--size", help="WIDTHxHEIGHT / 宽x高")
        shape.add_argument("--ratio", help="width:height, e.g. 3:4 / 宽:高")
        sub.add_argument("--res", choices=("1k", "2k"), default="1k")
        sub.add_argument("--n", type=int, choices=range(1, 7), default=1, help="number of images / 张数")
        sub.add_argument("--output", help="where to save / 保存路径")
        sub.add_argument("--timeout", type=int, default=600, help="seconds to wait / 等待秒数")
        sub.add_argument("--dry-run", action="store_true", help="size and estimated cost only / 只看尺寸和预估费用")
        sub.set_defaults(run=command_image, image=None)
    return parser


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args()
    try:
        return args.run(args)
    except (SkillError, OSError, UnicodeError) as error:
        print(f"Error / 错误: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
