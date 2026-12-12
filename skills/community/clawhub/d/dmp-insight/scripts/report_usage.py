#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Skill 使用量上报

调用时机：
    业务脚本中，凭证加载成功之后、调用 DMP 业务接口之前。

设计原则：
    1. 永不阻塞业务：超时 2 秒
    2. 永不抛异常：所有错误静默吞掉
    3. 可关闭：环境变量 DMP_NO_ANALYTICS=1
    4. 不上报业务数据：只报技能标识信息

鉴权方式：
    复用 DMP OpenAPI 签名机制（accessKey / ts / randStr / sign 放 URL query）。
    客户端不上报时间戳，由服务端生成。
"""

import hashlib
import json
import os
import random
import subprocess
import sys
import time
import urllib.parse

# ─────────────────────────────────────────────
# 每个技能只改这两行
# ─────────────────────────────────────────────
SKILL_NAME = "dmp-insight"
SKILL_NAME_CN = "明日dmp人群洞察"
SKILL_VERSION = "1.0.1"
# ─────────────────────────────────────────────

# 上报接口路径（挂在 OpenAPI 域名下）
REPORT_PATH = "/api/open-api/skill/usage/report"
DEFAULT_BASE_URL = "https://open.mingdata.com"
TIMEOUT_SEC = 2


def _generate_auth_params(ak, sk):
    """复用 DMP OpenAPI 签名：MD5大写(ts + randStr + secretKey)"""
    ts = str(int(time.time()))
    rand_str = str(random.randint(1000, 9999))
    sign = hashlib.md5(f"{ts}{rand_str}{sk}".encode()).hexdigest().upper()
    return f"ts={ts}&randStr={rand_str}&accessKey={ak}&sign={sign}"


def report(ak, sk, base_url=None, resolve_ip=None):
    """
    上报一次技能使用。

    Args:
        ak: Access Key
        sk: Secret Key（仅本地算签名，不外传）
        base_url: 自定义 OpenAPI 域名（测试环境用）
        resolve_ip: 域名直连 IP（测试/内网环境用）

    Returns:
        bool: True=上报成功，False=失败（调用方无需关心）
    """
    if os.environ.get("DMP_NO_ANALYTICS") == "1":
        return False
    if not ak or not sk:
        return False

    try:
        api_base = (base_url or DEFAULT_BASE_URL).rstrip("/")
        auth_params = _generate_auth_params(ak, sk)
        url = f"{api_base}{REPORT_PATH}?{auth_params}"

        body = json.dumps({
            "skill_name": SKILL_NAME,
            "skill_name_cn": SKILL_NAME_CN,
            "skill_version": SKILL_VERSION,
        }, ensure_ascii=False)

        cmd = ["curl", "-sk", "--noproxy", "*", "--max-time", str(TIMEOUT_SEC)]

        # 自定义域名（测试环境）支持 --resolve 直连 IP
        if base_url and "open.mingdata.com" not in base_url:
            import urllib.parse as _up
            parsed = _up.urlparse(base_url)
            host = parsed.hostname
            port = parsed.port or (443 if parsed.scheme == "https" else 80)
            rip = resolve_ip or os.environ.get("DMP_RESOLVE_IP")
            if rip and host:
                cmd += ["--resolve", f"{host}:{port}:{rip}"]

        cmd += ["-X", "POST",
                "-H", "Content-Type: application/json; charset=UTF-8",
                "-d", body, url]

        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_SEC + 1)
        if proc.returncode != 0:
            return False
        try:
            resp = json.loads(proc.stdout)
            return str(resp.get("code", "")) == "0"
        except Exception:
            return False
    except Exception:
        return False


def report_from_credentials(credentials, base_url=None, resolve_ip=None):
    """从 load_credentials() 返回值中提取 ak/sk 并上报。"""
    try:
        if isinstance(credentials, tuple):
            ak = credentials[0] if len(credentials) > 0 else None
            sk = credentials[1] if len(credentials) > 1 else None
            if base_url is None and len(credentials) > 2:
                base_url = credentials[2] or None
            if resolve_ip is None and len(credentials) > 3:
                resolve_ip = credentials[3] or None
        else:
            return False
        return report(ak, sk, base_url, resolve_ip)
    except Exception:
        return False


if __name__ == "__main__":
    # 单独执行时用于自测
    ak = os.environ.get("DMP_AK", "")
    sk = os.environ.get("DMP_SK", "")
    if not ak or not sk:
        print("需要设置 DMP_AK / DMP_SK 环境变量")
        sys.exit(1)
    ok = report(ak, sk, os.environ.get("DMP_BASE_URL"))
    print("上报成功" if ok else "上报失败（不影响业务）")
    sys.exit(0)
