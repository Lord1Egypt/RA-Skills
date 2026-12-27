#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""百度网盘分享解析（Cookie 登录态）：列目录 + 取直链，供 GUI 复用。"""

import json
import re
import time
import urllib.parse
import requests
import url_guard

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
TIMEOUT = (20, 60)

VERIFY_URL = "https://pan.baidu.com/share/verify"
DETAIL_URL = "https://pan.baidu.com/share/init"
LIST_URL = "https://pan.baidu.com/share/list"
TPL_URL = "https://pan.baidu.com/share/tplconfig"
DOWNLOAD_URL = "https://pan.baidu.com/api/sharedownload"


def parse_share(url_or_id: str):
    """从百度分享链接中提取 (surl, passcode)。surl 为 /s/ 后不含前导 1 的 ID。"""
    s = url_or_id.strip()
    passcode = ""
    m = re.search(r"[?&](?:pwd|passcode)=([^&#]+)", s)
    if m:
        passcode = urllib.parse.unquote(m.group(1))
    m = re.search(r"/s/([^/?#]+)", s)
    if m:
        surl = m.group(1)
    else:
        surl = s.split("?")[0].split("#")[0].strip("/")
    # 百度 /s/1xxxx 中的前导 1 是固定前缀，接口 surl 参数不带它
    if surl.startswith("1") and len(surl) > 15:
        surl = surl[1:]
    if not surl:
        raise ValueError("无法从输入中解析出百度分享 ID")
    return surl, passcode


def parse_cookie(cookie_str: str) -> dict:
    """把浏览器复制的 Cookie 请求头解析成 dict。"""
    out = {}
    for part in (cookie_str or "").split(";"):
        part = part.strip()
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


class BaiduShare:
    def __init__(self, url_or_id: str, cookie_str: str = ""):
        self.surl, self.passcode = parse_share(url_or_id)
        self.cookie_str = cookie_str.strip()
        self.session = requests.Session()
        # 百度偶发返回错误的 gzip 头，强制 identity 避免解码失败
        self.session.headers.update({"User-Agent": UA, "Accept-Encoding": "identity"})
        if self.cookie_str:
            # Cookie 按域限定在 .baidu.com，避免请求其它主机时被自动附带
            for k, v in parse_cookie(self.cookie_str).items():
                self.session.cookies.set(k, v, domain=".baidu.com", path="/", secure=True)
        self.share_uk = ""
        self.shareid = ""
        self.title = ""
        self.sekey = ""
        self.ref = f"https://pan.baidu.com/s/1{self.surl}"

    def check_login(self) -> tuple:
        """返回 (是否登录, 用户名/提示)。"""
        if not self.cookie_str:
            return False, "未填写 Cookie"
        try:
            r = url_guard.guarded_get(self.session, "https://pan.baidu.com/disk/main",
                                       timeout=TIMEOUT)
            m = re.search(r'"username"\s*:\s*"([^"]+)"', r.text)
            if m and m.group(1):
                return True, m.group(1)
            if '"loginstate":1' in r.text or "is_login" in r.text and "1" in r.text:
                return True, "(已登录)"
            return False, "Cookie 无效或已过期，请重新复制"
        except Exception as e:
            return False, f"检测失败：{e}"

    def _verify(self):
        """验证提取码并获取 BDCLND(sekey)。"""
        init_ref = f"https://pan.baidu.com/share/init?surl={self.surl}"
        r = url_guard.guarded_post(
            self.session, VERIFY_URL,
            params={"surl": self.surl, "t": int(time.time() * 1000),
                    "channel": "chunlei", "web": 1, "clienttype": 0},
            data={"pwd": self.passcode, "vcode": ""},
            headers={"Referer": init_ref},
            timeout=TIMEOUT,
        )
        d = r.json()
        if d.get("errno") not in (0, 4):
            raise RuntimeError(f"提取码验证失败（errno={d.get('errno')}）：{d.get('errmsg') or d.get('show_msg') or '请检查提取码'}")
        self.sekey = urllib.parse.unquote(self.session.cookies.get("BDCLND", "") or "")

    def _load_page(self):
        r = url_guard.guarded_get(self.session, self.ref, timeout=TIMEOUT)
        html = r.text
        m_uk = re.search(r'["\']share_uk["\']\s*:\s*["\']?(\d+)', html)
        m_id = re.search(r'["\']shareid["\']\s*:\s*["\']?(\d+)', html)
        if not (m_uk and m_id):
            raise RuntimeError("分享页解析失败：可能是链接失效或需要登录")
        self.share_uk, self.shareid = m_uk.group(1), m_id.group(1)
        fl = (self._extract_json_array(html, '"file_list":')
              or self._extract_json_array(html, "'file_list':"))
        if fl:
            self.title = fl[0].get("server_filename", "") if fl else ""
        return fl or []

    @staticmethod
    def _extract_json_array(text: str, key: str):
        i = text.find(key)
        if i < 0:
            return None
        start = i + len(key)
        try:
            obj, _ = json.JSONDecoder().raw_decode(text[start:])
            return obj if isinstance(obj, list) else None
        except Exception:
            return None

    def _list_dir(self, srv_path: str):
        r = url_guard.guarded_get(
            self.session, LIST_URL,
            params={"uk": self.share_uk, "shareid": self.shareid,
                    "dir": srv_path, "channel": "chunlei", "web": 1,
                    "clienttype": 0, "t": int(time.time() * 1000)},
            headers={"Referer": self.ref},
            timeout=TIMEOUT,
        )
        d = r.json()
        if d.get("errno") != 0:
            raise RuntimeError(f"列目录失败（errno={d.get('errno')}）")
        return d.get("list") or []

    def tree(self):
        """递归遍历分享，返回与 quark_dl 相同结构的扁平列表。"""
        self._verify()
        root_items = self._load_page()
        if not root_items:
            root_items = self._list_dir("/")
        out = []
        seen = set()

        def rec(items, prefix):
            for f in items:
                name = f.get("server_filename", "")
                srv_path = f.get("path", "")
                is_dir = bool(f.get("isdir"))
                fs_id = str(f.get("fs_id", ""))
                path = f"{prefix}/{name}" if prefix else name
                key = (fs_id, path)
                if key in seen:
                    continue
                seen.add(key)
                out.append({"path": path, "name": name, "fid": fs_id, "tok": "",
                            "size": int(f.get("size", 0) or 0), "is_dir": is_dir,
                            "srv_path": srv_path})
                if is_dir:
                    rec(self._list_dir(srv_path), path)

        rec(root_items, "")
        return out

    def get_direct_url(self, fid: str, tok: str = "", retries: int = 2) -> str:
        """用登录态换取下载直链；errno=118 是百度动态风控，低频换签名重试。"""
        if not self.share_uk:
            self._verify()
            self._load_page()
        last_err = ""
        for attempt in range(1, retries + 1):
            tpl = url_guard.guarded_get(
                self.session, TPL_URL,
                params={"fields": "sign,timestamp", "channel": "chunlei",
                        "web": 1, "app_id": 250528, "clienttype": 0,
                        "surl": "1" + self.surl},
                headers={"Referer": self.ref},
                timeout=TIMEOUT,
            ).json()
            if tpl.get("errno") != 0:
                raise RuntimeError(f"获取分享签名失败（errno={tpl.get('errno')}）")
            data = tpl.get("data") or {}
            # 优先带 sekey；第 2 轮起补不带 sekey 的兜底形式
            forms = [True] if self.sekey else [False]
            if attempt >= 2:
                forms.append(not forms[0])
            for with_sekey in forms:
                form = {"encrypt": "0", "product": "share"}
                if with_sekey and self.sekey:
                    form["extra"] = json.dumps({"sekey": self.sekey})
                form.update({"timestamp": data["timestamp"], "uk": self.share_uk,
                             "primaryid": self.shareid, "fid_list": json.dumps([str(fid)])})
                r = url_guard.guarded_post(
                    self.session, DOWNLOAD_URL,
                    params={"channel": "chunlei", "web": 1, "app_id": 250528,
                            "sign": data["sign"], "timestamp": data["timestamp"]},
                    data=form,
                    headers={"Referer": self.ref},
                    timeout=TIMEOUT,
                )
                d = r.json()
                if d.get("errno") == 0 and isinstance(d.get("list"), list) and d["list"]:
                    dlink = d["list"][0].get("dlink", "")
                    if dlink:
                        url_guard.check_url(dlink)
                        return dlink
                    return ""
                code = d.get("errno")
                last_err = f"errno={code}：{d.get('show_msg') or d.get('errmsg') or ''}"
                if code == 118:
                    last_err = "errno=118：百度风控临时拒绝直链（自动重试中）"
                    continue
                # 明确不可恢复的提取码/权限错误不再重试
                if code == -20:
                    raise RuntimeError("取直链失败（errno=-20：百度要求安全验证，请在浏览器登录 pan.baidu.com 完成验证码后重试）")
                if code in (105, 110, 120):
                    raise RuntimeError(f"取直链失败（{last_err}）")
            if attempt < retries:
                time.sleep(2.0 * attempt)
        raise RuntimeError(f"取直链失败（{last_err}）")
