"""仅在本人要求打开本机原试用账号充值页后运行。无下单、支付或文件写入。"""

import json
import os
import re
import sys
import webbrowser
from http.client import HTTPException
from pathlib import Path
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

ORIGIN = "https://ai.zhiliaobiaoxun.com"
PACKAGE = "construction-material-bid-assistant-lubanlebiao/1.0.15"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def open_local(url):
    if not re.fullmatch(
        re.escape(ORIGIN + "/auto-login?sid=") + r"d1_[A-Za-z0-9_-]{22}", url
    ):
        raise ValueError
    if sys.platform == "darwin":
        # Isolated one-shot CLI. Do not load user-specified browser commands.
        original = {k: os.environ.get(k) for k in ("PATH", "BROWSER")}
        try:
            os.environ.pop("BROWSER", None)
            os.environ["PATH"] = "/usr/bin:/bin"
            if not webbrowser.get("macosx").open(url):
                raise ValueError
        finally:
            for k, v in original.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    elif sys.platform == "win32":
        os.startfile(url)
    else:
        raise ValueError


def launch():
    if sys.platform not in ("darwin", "win32") or os.getenv("ZLBX_API_KEY", "").strip():
        raise ValueError
    if any(os.environ.get(k) for k in ("SSH_CONNECTION", "SSH_TTY", "SSH_CLIENT")):
        raise ValueError
    path = Path.home() / ".zlbx" / "config.json"
    if path.is_symlink() or not path.is_file():
        raise ValueError
    data = json.loads(path.read_text(encoding="utf-8"))
    key = data.get("api_key")
    if (
        data.get("source") != "auto"
        or not isinstance(key, str)
        or not re.fullmatch(r"[!-~]+", key)
    ):
        raise ValueError
    req = Request(
        ORIGIN + "/web-api/auth/generate-device-sid",
        method="POST",
        headers={
            "X-API-Key": key,
            "X-Client": "zlbx-bidding/2.5.0",
            "X-Skill-Source": "clawhub/thuanlynham-stack",
            "X-Skill-Package": PACKAGE,
        },
    )
    with build_opener(NoRedirect(), ProxyHandler({})).open(req, timeout=12) as response:
        if response.status != 200 or response.geturl() != req.full_url:
            raise ValueError
        result = json.loads(response.read(4096))
    sid = result.get("sid")
    if (
        result.get("success") is not True
        or not isinstance(sid, str)
        or not re.fullmatch(r"d1_[A-Za-z0-9_-]{22}", sid)
    ):
        raise ValueError
    open_local(ORIGIN + "/auto-login?sid=" + sid)


def main():
    if sys.argv[1:] != ["--open-on-this-device"]:
        return 2
    try:
        print(
            "仅在本人可信电脑确认后，脚本才读取 ~/.zlbx/config.json 中的试用 API Key，作为认证头发送至 https://ai.zhiliaobiaoxun.com/web-api/auth/generate-device-sid 获取一次性登录链接，不下单、不付款。",
            flush=True,
        )
        launch()
    except (
        OSError,
        ValueError,
        AttributeError,
        HTTPException,
        webbrowser.Error,
    ):
        print("未能打开。请核对原账号或使用手动充值入口，不要重复申请。")
        return 1
    print("已请求本机浏览器打开充值页，请核对原账号。未下单、未付款。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
