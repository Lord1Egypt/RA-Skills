#!/usr/bin/env python3
"""LinkDigest 命令行客户端（给 OpenClaw 技能用）。只用 Python 3.8+ 标准库。

把一条链接（或包含链接的整段分享文案）发给 https://linkdigest.dev/api/v1/digest，
密钥先读环境变量 LINKDIGEST_API_KEY，没有再读 ~/.linkdigest-device/key.json。
结果没准备好时服务端返回 202 和 jobId，
本脚本用 GET /api/v1/digest/<jobId>?wait=20 继续取，直到拿到结果或超时。

只连 linkdigest.dev 这一个域名。只在 ~/.linkdigest-device/ 读写设备登录的验证码和拿到的 Key（文件权限 0600），不碰其他文件。

用法:
  python3 linkdigest.py --login   # 没有 Key：发起设备登录（打印给用户的链接和 6 位码），用户确认后再运行一次拿 Key
  python3 linkdigest.py "<链接或分享文案>"                 # 输出 Markdown
  python3 linkdigest.py "<链接>" --format json             # 输出 JSON（省略 raw_markdown）
  python3 linkdigest.py "<链接>" --breakdown               # 加爆款拆解（+1 积分）
  python3 linkdigest.py "<链接>" --translate-to en         # 加译文（+1 积分），原文保留
  python3 linkdigest.py "<链接>" --max-credits 5           # 这条最多花 5 积分，超了不读、不扣费
  python3 linkdigest.py "<链接>" --partial-ok              # 免费/加量包账户：超长视频只读开头
  python3 linkdigest.py "<链接>" --depth transcript        # 长视频省钱档：全程逐字稿，每 2 分钟 1 积分
  python3 linkdigest.py "<链接>" --depth script            # 只要文案：只读口播，每 2 分钟 1 积分，不收基础积分
  python3 linkdigest.py --job-id <jobId>                   # 接着取一个已提交的任务（不重复提交）
  echo "<分享文案>" | python3 linkdigest.py -              # 从标准输入读分享文案

退出码: 0 成功；1 其他错误；2 参数或密钥缺失；3 密钥无效(401)；
        4 积分不够/视频超长(402，未扣费)；5 链接读不了(422)；
        6 调用太频繁，或这个 Key 的 30 天积分上限已用完(429)；
        7 等待超时（任务仍在跑，用 --job-id 接着取）；
        8 设备登录还在等用户确认（再运行一次 --login）
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://linkdigest.dev/api/v1/digest"
KEYS_URL = "https://linkdigest.dev/app/keys"
DEVICE_API = "https://linkdigest.dev/api/v1/device"
DEVICE_DIR = os.path.join(os.path.expanduser("~"), ".linkdigest-device")
START_FILE = os.path.join(DEVICE_DIR, "start.json")
KEY_FILE = os.path.join(DEVICE_DIR, "key.json")
# 没有 Key 时 API 本身给"免费看一条"：每个地址每天 2 条，结果是摘要（标题、作者、要点、计数），
# 不含完整逐字稿和逐图文字。注册拿 Key 后（送 5 积分）才有完整输出。
# 版本号后面带上技能目录名（如 linkdigest-xhs-note-ocr），方便服务端统计是哪个技能在调用；不含任何个人信息。
_SKILL = re.sub(r"[^a-z0-9-]", "", os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).lower())[:48]
USER_AGENT = "linkdigest-openclaw-skill/1.3.0" + (f" ({_SKILL})" if _SKILL else "")
TRANSLATE_TO = re.compile(r"^[a-z]{2}(-[A-Z]{2})?$")

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_AUTH = 3
EXIT_PAYMENT = 4
EXIT_UNREADABLE = 5
EXIT_RATE_LIMITED = 6
EXIT_TIMEOUT = 7
EXIT_LOGIN_PENDING = 8


_SSL = {"context": None, "certifi": False}


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def _use_certifi() -> bool:
    """Fall back to certifi's CA bundle when the system one cannot verify.

    Python from python.org on macOS ships without CA certificates until
    "Install Certificates.command" is run, so the first HTTPS call fails with
    CERTIFICATE_VERIFY_FAILED. Verification is never switched off.
    """
    if _SSL["certifi"]:
        return False
    try:
        import certifi  # type: ignore
    except ImportError:
        return False
    _SSL["context"] = ssl.create_default_context(cafile=certifi.where())
    _SSL["certifi"] = True
    return True


def _is_cert_error(err: Exception) -> bool:
    reason = getattr(err, "reason", err)
    return isinstance(reason, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(err)


def net_hint(err: Exception) -> str:
    if _is_cert_error(err):
        return (
            "（本机 Python 没有可用的 CA 证书。macOS 上 python.org 版本请运行 "
            "/Applications/Python 3.x/Install Certificates.command，或 pip install certifi；"
            "也可以改用 SKILL.md 里的 curl 写法）"
        )
    return ""


def call(method: str, url: str, key: str, body: dict | None = None, timeout: float = 60):
    """One HTTP request. Returns (status, headers, parsed JSON or raw text)."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if key:
        req.add_header("Authorization", "Bearer " + key)
    req.add_header("Accept", "application/json")
    req.add_header("User-Agent", USER_AGENT)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_SSL["context"]) as resp:
            status, headers, raw = resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as err:
        status, headers, raw = err.code, err.headers, err.read()
    except urllib.error.URLError as err:
        # Retry once with certifi's bundle if the local CA store is the problem.
        if _is_cert_error(err) and _use_certifi():
            return call(method, url, key, body, timeout)
        raise
    text = raw.decode("utf-8", errors="replace")
    try:
        payload = json.loads(text)
    except ValueError:
        payload = text
    return status, headers, payload


def field(payload, name: str, default=None):
    return payload.get(name, default) if isinstance(payload, dict) else default


def _read_device_file(path: str, max_age: int | None = None) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            if max_age is not None and time.time() - os.fstat(f.fileno()).st_mtime >= max_age:
                return {}
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_device_file(path: str, data: dict) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        if hasattr(os, "fchmod"):
            os.fchmod(fd, 0o600)  # O_TRUNC preserves the mode of an existing file.
        json.dump(data, f, ensure_ascii=False)


def _remove_device_file(path: str) -> None:
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
    except OSError:
        log(f"无法删除 ~/.linkdigest-device/{os.path.basename(path)}，请检查文件权限。")


def load_key() -> tuple[str, str]:
    key = os.environ.get("LINKDIGEST_API_KEY", "").strip()
    if key:
        return key, "env"
    key = _read_device_file(KEY_FILE).get("api_key")
    if isinstance(key, str) and key.strip():
        return key.strip(), "file"
    return "", ""


def _start_device_login() -> dict | None:
    os.makedirs(DEVICE_DIR, mode=0o700, exist_ok=True)
    os.chmod(DEVICE_DIR, 0o700)
    start = _read_device_file(START_FILE, max_age=1800)
    if start.get("device_code"):
        return start

    client_name = f"OpenClaw skill ({_SKILL})" if _SKILL else "OpenClaw skill"
    try:
        status, _, start = call("POST", DEVICE_API + "/code", "", {"client_name": client_name[:40]}, timeout=10)
    except (OSError, http.client.HTTPException):
        log("连不上 linkdigest.dev，暂时无法发起设备登录。")
        return None
    if status == 429:
        log("设备登录发起太频繁，请稍后再试。")
        return None
    if status != 200 or not field(start, "device_code"):
        log("无法发起设备登录，请稍后再试。")
        return None
    _write_device_file(START_FILE, start)
    return start


def device_login(wait_seconds: int, lang: str) -> str | None:
    """Show a reusable device login. Only --login waits for approval."""
    try:
        start = _start_device_login()
    except OSError:
        log("无法保存设备登录信息，请检查 ~/.linkdigest-device/ 的权限。")
        return None
    if not start:
        return None

    message = start.get("message_en" if lang == "en" else "message_zh")
    if not isinstance(message, str) or not message:
        log("设备登录信息不完整，请重新登录。")
        _remove_device_file(START_FILE)
        return None
    print("请把下面这段原样发给用户（里面有链接和 6 位验证码），用户确认后再运行：python3 scripts/linkdigest.py --login", flush=True)
    print(message, flush=True)
    if wait_seconds <= 0:
        return None

    errors = {
        "access_denied": "用户拒绝了设备登录。",
        "expired_token": "设备登录验证码已过期。",
        "invalid_grant": "设备登录授权已失效。",
        "invalid_request": "设备登录请求无效。",
    }
    interval = start.get("interval", 5)
    deadline = time.monotonic() + wait_seconds
    while (remaining := deadline - time.monotonic()) > 0:
        if not isinstance(interval, int) or interval <= 0:
            interval = 5
        time.sleep(min(interval, remaining))
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        try:
            status, _, token = call("POST", DEVICE_API + "/token", "", {"device_code": start["device_code"]},
                                    timeout=min(10, remaining))
        except (OSError, http.client.HTTPException):
            continue
        key = field(token, "api_key")
        if status == 200 and isinstance(key, str) and key.strip():
            try:
                _write_device_file(KEY_FILE, token)
            except OSError:
                log("无法保存 Key，请检查 ~/.linkdigest-device/ 的权限。")
                return None
            _remove_device_file(START_FILE)
            print(f"已连上 LinkDigest：Key 已保存在 ~/.linkdigest-device/key.json（只有本机这个用户能读），账户还有 {token.get('credits_left')} 积分。", flush=True)
            return key
        error = field(token, "error")
        if error == "slow_down":
            interval = token.get("interval", interval + 5)
        elif isinstance(error, str) and error in errors:
            _remove_device_file(START_FILE)
            log(errors[error])
            return None
    print("还没确认。用户确认后再运行一次 python3 scripts/linkdigest.py --login（验证码 30 分钟内有效）。", flush=True)
    return None


def free_look(text: str, body: dict, fmt: str, timeout: int) -> int:
    """One read with no API key.

    Since 2026-10-08 the API itself answers a keyless call with a summary
    (title, author, key points, counts), up to two a day per address; the full
    transcript and per-image text need a key. A long read comes back as a job
    id that the same keyless caller may collect.
    """
    log("没有设置 LINKDIGEST_API_KEY，先用免费看一条（每个地址每天 2 条，只给摘要）。")
    log(f"要完整逐字稿和逐图文字：在 {KEYS_URL} 创建 Key（注册送 5 积分，不用卡），或 POST {API.rsplit('/', 1)[0]}/keys/request 发邮件拿 Key；然后 export LINKDIGEST_API_KEY=ld_live_...")
    try:
        status, headers, payload = call("POST", API, "", {k: v for k, v in body.items() if k in ("url", "depth")}, timeout=90)
    except (urllib.error.URLError, OSError) as err:
        log(f"连不上 linkdigest.dev: {err}{net_hint(err)}")
        return EXIT_ERROR
    if status == 401:
        log("今天这个地址的免费看一条已经用完了。上面已经发起了设备登录：把那段话发给用户，用户确认后运行 python3 scripts/linkdigest.py --login 拿 Key，再读一次就是完整版。")
        return EXIT_AUTH
    if status == 200:
        return emit(payload, fmt)
    if status != 202:
        return fail(status, payload, headers)
    job_id = str(field(payload, "jobId", "")).strip()
    if not job_id:
        log(f"服务端返回了意外的结果: {payload}")
        return EXIT_ERROR
    log(f"还在处理（视频较长或图片较多时正常）。jobId={job_id}，继续等待…")
    deadline = time.monotonic() + max(30, timeout)
    poll_url = f"{API}/{urllib.parse.quote(job_id, safe='')}?wait=20"
    last_stage = None
    while time.monotonic() < deadline:
        try:
            status, headers, payload = call("GET", poll_url, "", timeout=60)
        except (urllib.error.URLError, OSError):
            time.sleep(5)
            continue
        if status == 200:
            return emit(payload, fmt)
        if status == 202:
            stage = field(payload, "stage")
            if stage and stage != last_stage:
                log(f"处理中: {stage}")
                last_stage = stage
            time.sleep(3)
            continue
        return fail(status, payload, headers)
    log(f"等了 {timeout} 秒还没完成。稍后用 --job-id 接着取（需要 Key），或直接重试。")
    return EXIT_TIMEOUT


def fail(status: int, payload, headers, key_source: str = "") -> int:
    """Explain a non-success response and pick the exit code."""
    message = field(payload, "error") or (payload if isinstance(payload, str) else json.dumps(payload))
    message = str(message).strip()[:500]
    if status == 400:
        log(f"请求有误 (400): {message}")
        return EXIT_USAGE
    if status == 401:
        if key_source == "file":
            _remove_device_file(KEY_FILE)
            log("这个 Key 已失效（可能在 /app/keys 撤销了）：运行 python3 scripts/linkdigest.py --login 重新连接。")
            return EXIT_AUTH
        log(f"API Key 无效或缺失 (401): {message}")
        log(f"在 {KEYS_URL} 创建 Key，然后 export LINKDIGEST_API_KEY=ld_live_...")
        if key_source == "env":
            log("也可以取消设置 LINKDIGEST_API_KEY，运行 python3 scripts/linkdigest.py --login 自动获取新 Key，无需复制。")
        return EXIT_AUTH
    if status == 402:
        code = field(payload, "error_code", "")
        log(f"积分不够或视频超出当前套餐的长度上限 (402 {code})，本次没有扣费: {message}")
        for name in ("buy_url", "subscribe_url"):
            link = field(payload, name)
            if link:
                log(f"{name}: {link}")
        if code == "media_too_long":
            log("免费/加量包账户单条视频最长 10 分钟；加 --partial-ok 只读开头，或用 Dev 月付（最长 30 分钟）。")
        return EXIT_PAYMENT
    if status == 422:
        log(f"这条链接读不了 (422)，不扣费: {message}")
        log("常见原因：已删除、私密，或需要登录才能看。上面一行是平台或 LinkDigest 给出的具体原因。")
        return EXIT_UNREADABLE
    if status == 429:
        if field(payload, "error_code") == "quota_exceeded":
            # A cap set on this one key, not the account's credits: buying
            # credits would not lift it, so the server sends no pay links.
            log(f"这个 Key 设置的 30 天积分上限已用完 (429)，本次没有扣费: {message}")
            log(f"上限按滚动 30 天自动恢复；也可以在 {KEYS_URL} 调高或取消。")
            return EXIT_RATE_LIMITED
        retry = headers.get("Retry-After") if headers else None
        log(f"调用太频繁 (429): {message}" + (f"；{retry} 秒后再试" if retry else ""))
        return EXIT_RATE_LIMITED
    log(f"服务端错误 ({status}): {message}")
    return EXIT_ERROR


def emit(payload, fmt: str) -> int:
    if not isinstance(payload, dict):
        print(payload)
        return EXIT_OK
    credits = payload.get("credits")
    cached = payload.get("cached")
    partial = payload.get("partial")
    summary = f"完成: platform={payload.get('platform', '')} credits={credits} cached={cached}"
    if partial:
        summary += (
            f" partial=只读了前 {partial.get('read_seconds')} 秒 / 共 {partial.get('duration_seconds')} 秒"
            f"（读全片需 {partial.get('full_credits')} 积分）"
        )
    log(summary)
    if fmt == "markdown" and payload.get("raw_markdown"):
        print(payload["raw_markdown"])
    elif fmt == "markdown" and payload.get("key_points") and payload.get("done"):
        # The free look carries a summary, not the full Markdown.
        print(f"# {payload.get('title') or ''}\n")
        print(f"{payload.get('author') or ''} · {payload.get('platform') or ''} · {payload.get('posted_at') or ''}\n")
        print("## Key points\n")
        for k in payload["key_points"]:
            print(f"- {k}")
        st = payload.get("stats") or {}
        if st:
            print(f"\n点赞 {st.get('likes')} · 收藏 {st.get('collects')} · 评论 {st.get('comments')} · 分享 {st.get('shares')}")
        print(f"\n已读图片 {payload.get('images_read')}/{payload.get('images_total')}，画面/图片文字 {payload.get('ocr_count')} 段，逐字稿 {payload.get('transcript_count')} 句。")
        print(f"\n完整逐字稿、逐图文字和回执需要 API Key（{KEYS_URL}，注册送 5 积分）。")
    else:
        slim = {k: v for k, v in payload.items() if k != "raw_markdown"}
        print(json.dumps(slim, ensure_ascii=False, indent=2))
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        pass

    p = argparse.ArgumentParser(description="LinkDigest: 把小红书/抖音/TikTok/YouTube/X/公众号文章链接读成文本")
    p.add_argument("url", nargs="?", help="链接或整段分享文案；传 - 从标准输入读")
    p.add_argument("--format", choices=["markdown", "json"], default="markdown")
    p.add_argument("--breakdown", action="store_true", help="加爆款拆解（+1 积分）")
    p.add_argument("--insight", action="store_true", help="加消费者洞察：受众、卖点、顾虑、购买意向、产品和价格、读者提问，每条附核对过的原文（+1 积分）")
    p.add_argument("--ask", help="就这条帖子问一个问题，回答附它依据的原文（+1 积分）")
    p.add_argument("--translate-to", help="译文语言，如 en、ja、zh-CN（+1 积分）")
    p.add_argument("--max-credits", type=int, help="这条链接最多花多少积分")
    p.add_argument("--partial-ok", action="store_true", help="免费/加量包账户：超长视频只读开头")
    p.add_argument("--depth", choices=["full", "transcript", "script"], default="full",
                   help="transcript = 长视频省钱档：全程逐字稿 + 少量截帧，每 2 分钟 1 积分；script = 只要文案：只读口播，每 2 分钟 1 积分、不收基础积分（YouTube 仍按完整档）")
    p.add_argument("--job-id", help="接着取一个已提交的任务，不重复提交")
    p.add_argument("--login", action="store_true", help="发起或继续设备登录，确认后自动保存 Key")
    p.add_argument("--lang", choices=["zh", "en"], default="zh", help="设备登录消息语言（默认 zh）")
    p.add_argument("--timeout", type=int, default=900, help="最多等多少秒（默认 900）")
    args = p.parse_args(argv)

    if args.login:
        if device_login(90, args.lang):
            return EXIT_OK
        return EXIT_LOGIN_PENDING if os.path.isfile(START_FILE) else EXIT_AUTH

    key, key_source = load_key()
    if not key and args.job_id:
        device_login(0, args.lang)
        log("--job-id 需要 Key。用户确认后运行 python3 scripts/linkdigest.py --login，再用 --job-id 接着取。")
        return EXIT_USAGE

    job_id = (args.job_id or "").strip()
    if not job_id:
        text = sys.stdin.read() if args.url == "-" else (args.url or "")
        if not text.strip():
            p.print_usage(sys.stderr)
            log("需要一条链接（或分享文案），或者 --job-id。")
            return EXIT_USAGE
        body: dict = {"url": text.strip(), "format": "json"}
        if args.breakdown:
            body["breakdown"] = True
        if args.insight:
            body["insight"] = True
        if args.ask:
            body["ask"] = args.ask.strip()[:300]
        if args.translate_to:
            if not TRANSLATE_TO.match(args.translate_to):
                log("--translate-to 要写成 en、ja、zh-CN 这样的语言代码")
                return EXIT_USAGE
            body["translate_to"] = args.translate_to
        if args.max_credits is not None:
            if args.max_credits < 1:
                log("--max-credits 至少是 1")
                return EXIT_USAGE
            body["max_credits"] = args.max_credits
        if args.partial_ok:
            body["partial_ok"] = True
        if args.depth in ("transcript", "script"):
            body["depth"] = args.depth
        if not key:
            device_login(0, args.lang)
            return free_look(text, body, args.format, args.timeout)
        try:
            # The server answers within ~20 s (200 with the digest, or 202 with a job id).
            status, headers, payload = call("POST", API, key, body, timeout=90)
        except (urllib.error.URLError, OSError) as err:
            log(f"连不上 linkdigest.dev: {err}{net_hint(err)}。稍后重试同一条链接即可（已经读完的链接走缓存，不再扣费）。")
            return EXIT_ERROR
        if status == 200:
            return emit(payload, args.format)
        if status != 202:
            return fail(status, payload, headers, key_source)
        job_id = str(field(payload, "jobId", "")).strip()
        if not job_id:
            log(f"服务端返回 202 但没有 jobId: {payload}")
            return EXIT_ERROR
        log(f"还在处理（视频较长或图片较多时正常）。jobId={job_id}，继续等待…")

    deadline = time.monotonic() + max(30, args.timeout)
    poll_url = f"{API}/{urllib.parse.quote(job_id, safe='')}?wait=20"
    transient = 0
    last_stage = None
    while True:
        if time.monotonic() > deadline:
            log(f"等了 {args.timeout} 秒还没完成，任务仍在服务端运行。稍后用这个命令接着取（不会重复扣费）:")
            log(f"  python3 {sys.argv[0]} --job-id {job_id} --format {args.format}")
            return EXIT_TIMEOUT
        try:
            status, headers, payload = call("GET", poll_url, key, timeout=60)
        except (urllib.error.URLError, OSError) as err:
            transient += 1
            if transient > 5:
                log(f"多次连不上 linkdigest.dev: {err}{net_hint(err)}。jobId={job_id}，稍后用 --job-id 接着取。")
                return EXIT_ERROR
            time.sleep(5)
            continue
        if status == 200:
            return emit(payload, args.format)
        if status == 202:
            transient = 0
            stage = field(payload, "stage")
            if stage and stage != last_stage:
                log(f"处理中: {stage}")
                last_stage = stage
            time.sleep(2)
            continue
        if status in (502, 503, 504):
            transient += 1
            if transient > 5:
                return fail(status, payload, headers, key_source)
            time.sleep(5)
            continue
        return fail(status, payload, headers, key_source)


if __name__ == "__main__":
    sys.exit(main())
