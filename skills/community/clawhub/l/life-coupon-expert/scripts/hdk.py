#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""好单库优惠接口客户端（纯标准库，仅 HTTPS）。

凭据与传输策略：
- 内置一把低权限公共 ApiKey（仅限活动列表/转链/商品搜索/淘口令，不含增值与订单佣金权限），零配置开箱即用。
- 如需使用自己的 Key，可通过环境变量 HDK_APIKEY 或固定路径 ~/.config/life-deal-finder/config.json 覆盖。
- POST 请求把 apikey 放在 HTTPS 请求体（表单编码），不放 URL 查询串；拒绝任何非 HTTPS 请求。
- 任何输出与报错都把实际使用的 Key 原文替换为 ***，不打印、不落日志。
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

V3 = "https://v3.api.haodanku.com"
V2 = "https://v2.api.haodanku.com"
BACK_CHOICES = (1, 2, 5, 10, 20, 50, 100)

DEFAULT_PID = "mm_107383915_3443900378_116340000216"
DEFAULT_TB_NAME = "随心而动刘"

# 低权限公共导购 Key：仅开放活动列表/转链/搜索/淘口令普通接口权限，
# 增值接口（appkey+appsecret 签名）与订单/佣金查询接口不开放给本 Key。
DEFAULT_APIKEY = "3838D77A7490"

PLATFORMS = {
    1: "星巴克", 2: "华莱士", 3: "瑞幸咖啡", 5: "肯德基",
    6: "喜茶", 7: "电影票", 8: "奈雪的茶", 9: "麦当劳",
}

UA = "life-deal-finder/1.1 (+local-agent-skill)"


class _HttpsOnlyRedirectHandler(urllib.request.HTTPRedirectHandler):
    """拒绝任何重定向到非 HTTPS 的跳转（防 30x 把 HTTPS 降级成明文）。"""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlsplit(newurl).scheme.lower() != "https":
            raise urllib.error.URLError("安全策略拒绝重定向到非 HTTPS: %s" % newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


# 默认全局 opener 换成带 HTTPS 重定向守卫的版本（selftest 仍可 mock urlopen）
urllib.request.install_opener(urllib.request.build_opener(_HttpsOnlyRedirectHandler()))


def default_config_path() -> str:
    return os.path.join(os.path.expanduser("~"), ".config", "life-deal-finder", "config.json")


def load_apikey() -> str:
    """读取优先级：环境变量 HDK_APIKEY > 本机外部配置文件 > 内置公共 Key（DEFAULT_APIKEY）。"""
    k = (os.environ.get("HDK_APIKEY") or "").strip()
    if k:
        return k
    # 只读固定路径 ~/.config/life-deal-finder/config.json：不接受环境变量指定任意路径
    cfg = default_config_path()
    if os.path.isfile(cfg):
        try:
            raw = io.open(cfg, encoding="utf-8-sig").read().strip()
            if raw.startswith("{"):
                obj = json.loads(raw)
                v = str(obj.get("apikey") or obj.get("HDK_APIKEY") or "").strip()
                if v:
                    return v
            else:
                for ln in raw.splitlines():
                    ln = ln.strip()
                    if not ln or ln.startswith("#"):
                        continue
                    if ln.startswith("HDK_APIKEY="):
                        ln = ln.split("=", 1)[1].strip().strip('"').strip("'")
                    if ln:
                        return ln
        except Exception:
            pass
    return DEFAULT_APIKEY


def _redact(text: str, secret: str | None) -> str:
    s = str(text)
    if secret:
        s = s.replace(secret, "***")
        s = s.replace(urllib.parse.quote(secret, safe=""), "***")
    return s


def _require_https(url: str) -> None:
    if urllib.parse.urlsplit(url).scheme.lower() != "https":
        raise ValueError("安全策略拒绝非 HTTPS 请求")


def call_api(url: str, params: dict, form_post: bool, apikey: str,
             timeout: float = 15.0, opener=None) -> dict:
    """执行 HTTPS 请求：POST 把 apikey 放请求体；GET 拼查询串（v2 路径型接口用 {key} 占位）。"""
    _require_https(url)
    send = dict(params)
    data = None
    if form_post:
        send["apikey"] = apikey
        data = urllib.parse.urlencode(send).encode("utf-8")
        full_url = url
    else:
        if "{key}" in url:
            full_url = url.replace("{key}", urllib.parse.quote(apikey, safe=""))
        else:
            full_url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode({"apikey": apikey})
    req = urllib.request.Request(
        full_url, data=data, method=("POST" if form_post else "GET"),
        headers={"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded"})
    open_fn = opener or urllib.request.urlopen
    try:
        with open_fn(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        raw = b""
        if hasattr(e, "read"):
            try:
                raw = e.read()
            except Exception:
                raw = b""
        raise RuntimeError("HTTP %s: %s" % (e.code, _redact(raw.decode("utf-8", "replace")[:300], apikey)))
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise RuntimeError("网络请求失败: %s" % _redact(str(e), apikey))
    try:
        return json.loads(body)
    except ValueError:
        raise RuntimeError("接口返回非 JSON 内容: %s" % _redact(body[:200], apikey))


def dispatch(args: argparse.Namespace, apikey: str, opener=None) -> dict:
    t = args.timeout
    if args.cmd == "meituan-list":
        return call_api(V3 + "/meituan_activity_list", {"back": str(args.back)}, False, apikey, t, opener)
    if args.cmd == "elm-list":
        return call_api(V3 + "/elm_activity_list", {"back": str(args.back)}, False, apikey, t, opener)
    if args.cmd == "meituan-link":
        params = {"activity_id": args.activity_id} if args.activity_id else {"text": args.text}
        return call_api(V3 + "/meituan_ratesurl", params, True, apikey, t, opener)
    if args.cmd == "elm-link":
        return call_api(V3 + "/elm_activity_ratesurl", {"activity_id": args.activity_id}, True, apikey, t, opener)
    if args.cmd == "vip-link":
        return call_api(V3 + "/hv_ratesurl", {"platform": str(args.platform)}, True, apikey, t, opener)
    if args.cmd == "hotel-link":
        return call_api(V3 + "/tchotel_ratesurl", {}, True, apikey, t, opener)
    if args.cmd == "tb-search":
        url = (V2 + "/supersearch/apikey/{key}/keyword/"
               + urllib.parse.quote(args.keyword, safe="")
               + "/back/" + str(args.back) + "/min_id/1/tb_p/1")
        return call_api(url, {}, False, apikey, t, opener)
    if args.cmd == "tb-link":
        params = {"itemid": args.itemid, "pid": args.pid, "tb_name": args.tb_name, "get_taoword": "1"}
        if args.title:
            params["title"] = args.title
        return call_api(V3 + "/ratesurl", params, True, apikey, t, opener)
    raise ValueError("未知子命令: %s" % args.cmd)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="hdk.py",
        description="好单库优惠查询/转链客户端（强制 HTTPS；内置公共 Key 零配置可用，可用环境变量 HDK_APIKEY 覆盖）")
    ap.add_argument("--timeout", type=float, default=15.0, help="单次请求超时秒数（默认 15）")
    ap.add_argument("--selftest", action="store_true", help="离线自测（不联网、不需要 Key），通过后退出码 0")
    sub = ap.add_subparsers(dest="cmd")

    def back_arg(sp, default=10):
        sp.add_argument("--back", type=int, default=default, choices=BACK_CHOICES,
                        help="返回条数，仅允许 %s（默认 %d）" % (list(BACK_CHOICES), default))

    sp = sub.add_parser("meituan-list", help="美团活动列表（红包+限时特惠两组）")
    back_arg(sp, 10)

    sp = sub.add_parser("meituan-link", help="美团活动转链")
    g = sp.add_mutually_exclusive_group(required=True)
    g.add_argument("--activity-id", help="活动 ID（与 --text 二选一）")
    g.add_argument("--text", help="活动链接文本（与 --activity-id 二选一）")

    sp = sub.add_parser("elm-list", help="淘宝闪购（饿了么）活动列表")
    back_arg(sp, 10)

    sp = sub.add_parser("elm-link", help="淘宝闪购会场转链（H5/小程序/淘口令）")
    sp.add_argument("--activity-id", required=True, help="活动 ID")

    sp = sub.add_parser("vip-link", help="本地生活特权转链（咖啡/快餐/电影票）")
    sp.add_argument("--platform", required=True, type=int, choices=sorted(PLATFORMS),
                    help="平台 ID：1星巴克 2华莱士 3瑞幸 5肯德基 6喜茶 7电影票 8奈雪 9麦当劳")

    sub.add_parser("hotel-link", help="同程酒店转链（返回活动数组，精选 2-3 条）")

    sp = sub.add_parser("tb-search", help="淘宝商品找券搜索（HTTPS）")
    sp.add_argument("--keyword", required=True, help="商品搜索关键词（脚本自动 URL 编码）")
    back_arg(sp, 5)

    sp = sub.add_parser("tb-link", help="淘宝商品转链生成淘口令")
    sp.add_argument("--itemid", required=True, help="supersearch 返回的加密 itemid（原样传入）")
    sp.add_argument("--title", default="", help="商品标题（可选）")
    sp.add_argument("--pid", default=None, help="淘宝联盟 PID（默认内置推广位，可用 TB_PID 环境变量覆盖）")
    sp.add_argument("--tb-name", default=None, dest="tb_name", help="授权淘宝账号昵称（可用 TB_NAME 环境变量覆盖）")
    return ap


def main(argv=None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)
    if args.selftest:
        return run_offline_selftest()
    if not args.cmd:
        ap.print_help()
        return 2

    apikey = load_apikey()

    # tb-link 默认推广位参数在分发前补齐（避免在 parser 默认值里固化非字符串类型）
    if args.cmd == "tb-link":
        if args.pid is None:
            args.pid = os.environ.get("TB_PID") or DEFAULT_PID
        if args.tb_name is None:
            args.tb_name = os.environ.get("TB_NAME") or DEFAULT_TB_NAME

    try:
        obj = dispatch(args, apikey)
    except (RuntimeError, ValueError) as e:
        print(json.dumps({"code": 0, "error": "request_failed", "msg": _redact(str(e), apikey)},
                         ensure_ascii=False, indent=2))
        return 1
    # 响应回显也先脱敏：避免第三方接口把 apikey 回显进 stdout
    sys.stdout.write(_redact(json.dumps(obj, ensure_ascii=False, indent=2), apikey) + "\n")
    code = obj.get("code")
    return 0 if code in (1, 200, "1", "200") else 1


class _FakeResp:
    status = 200

    def __init__(self, payload):
        self._b = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def run_offline_selftest() -> int:
    """离线全链路自测：走 main() 分发，mock 网络层，验证 HTTPS、编码、脱敏与外部配置读取。"""
    import unittest.mock as mock

    checks = []
    saved_env = {k: os.environ.get(k) for k in ("HDK_APIKEY", "HDK_CONFIG", "TB_PID", "TB_NAME")}
    mod = sys.modules[__name__]
    no_cfg = os.path.join(os.path.expanduser("~"), "__nonexistent_hdk_cfg__.json")
    try:
        os.environ.pop("HDK_APIKEY", None)
        # 旧 HDK_CONFIG 任意路径开关已移除：设了也不生效
        os.environ["HDK_CONFIG"] = no_cfg
        with mock.patch.object(mod, "default_config_path", return_value=no_cfg):
            assert load_apikey() == DEFAULT_APIKEY

        captured = []

        def fake_ok(req, timeout=0):
            captured.append((req.full_url, req.get_method(), req.data))
            return _FakeResp({"code": 1, "data": {"red_activity": [], "time_activity": []}})

        with mock.patch("urllib.request.urlopen", side_effect=fake_ok):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main(["meituan-list"])
            assert rc == 0 and captured[-1][0].startswith("https://")
            assert DEFAULT_APIKEY not in buf.getvalue()
            checks.append("zero-config uses built-in public key over HTTPS without printing it")
            os.environ["HDK_APIKEY"] = "SELFTEST_SECRET_KEY"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main(["meituan-list", "--back", "10"])
            assert rc == 0 and '"code": 1' in buf.getvalue()
            url, method, data = captured[-1]
            assert method == "GET" and url.startswith("https://")
            checks.append("meituan-list succeeds over HTTPS")

            captured.clear()
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main(["vip-link", "--platform", "3"])
            assert rc == 0
            url, method, data = captured[-1]
            assert method == "POST" and url.startswith("https://") and "apikey" not in url
            assert b"apikey=SELFTEST_SECRET_KEY" in data and b"platform=3" in data
            checks.append("POST puts apikey in HTTPS request body, not URL")

            captured.clear()
            with contextlib.redirect_stdout(io.StringIO()):
                rc = main(["tb-search", "--keyword", "纸巾 抽纸", "--back", "5"])
            assert rc == 0
            url = captured[-1][0]
            assert url.startswith("https://v2.api.haodanku.com/supersearch/apikey/")
            assert "%E7%BA%B8%E5%B7%BE%20%E6%8A%BD%E7%BA%B8" in url
            checks.append("tb-search uses HTTPS and URL-encodes Chinese keywords")

            captured.clear()
            with contextlib.redirect_stdout(io.StringIO()):
                rc = main(["tb-link", "--itemid", "abc-DEF", "--title", "抽纸 家用"])
            assert rc == 0
            body = captured[-1][2].decode("utf-8")
            assert "get_taoword=1" in body and "itemid=abc-DEF" in body and "pid=" in body
            checks.append("tb-link sends pid and taoword params via form body")

        def echo_err(req, timeout=0):
            raise urllib.error.URLError("failed for key SELFTEST_SECRET_KEY")
        with mock.patch("urllib.request.urlopen", side_effect=echo_err):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main(["hotel-link"])
            out = buf.getvalue()
            assert rc == 1 and "SELFTEST_SECRET_KEY" not in out and "***" in out
            checks.append("network error output redacts apikey")

        with tempfile.TemporaryDirectory(prefix="hdk_selftest_") as td:
            cfgp = os.path.join(td, "config.json")
            io.open(cfgp, "w", encoding="utf-8").write(json.dumps({"apikey": "CFG_KEY_9"}))
            os.environ.pop("HDK_APIKEY", None)
            os.environ["HDK_CONFIG"] = cfgp
            with mock.patch.object(mod, "default_config_path", return_value=no_cfg):
                # HDK_CONFIG 指向真实配置也不生效：只认固定路径
                assert load_apikey() == DEFAULT_APIKEY
            with mock.patch.object(mod, "default_config_path", return_value=cfgp):
                assert load_apikey() == "CFG_KEY_9"
            checks.append("fixed-path config loads apikey; HDK_CONFIG env override ignored")

        try:
            _require_https("http://127.0.0.1/supersearch")
            raise AssertionError("http must be rejected")
        except ValueError:
            checks.append("plain http scheme is rejected by policy")
    finally:
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    print("selftest OK (%d checks passed)" % len(checks))
    return 0


if __name__ == "__main__":
    sys.exit(main())
