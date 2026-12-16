#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WorkBuddy 签到技能共享模块（v1.3.0 新增）

把 v1.2.0 分散在 4 个脚本里的重复逻辑收敛到一处，消除"路径不同步"类故障：
  - 三处配置路径唯一真相（CONFIG_PATHS），各脚本不再各自定义
  - 配置读写：原子写入 + 字段合并 + 0600 + 旧 refresh_token 自动转存备份
  - 双令牌轮换（v1.3.0 核心）：X-Domain 兜底 + 旧 refresh_token 备份重试
  - 脱敏 / JWT 解析 / 递归字段提取 / 过期时间归一化

四个脚本（checkin / sms-login / setup / doctor）统一 import 本模块（同目录）。
"""

import base64
import json
import os
import stat
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_DIR = HERE.parent
TIMEOUT = 20
CN_TZ = timezone(timedelta(hours=8))

API_HOST = "https://copilot.tencent.com"
WEB_HOST = "https://www.workbuddy.cn"
REFRESH_API = API_HOST + "/v2/plugin/auth/token/refresh"
STATUS_API = API_HOST + "/v2/billing/meter/checkin-activity-status"
CHECKIN_API = API_HOST + "/v2/billing/meter/daily-checkin"
SEND_SMS_API = WEB_HOST + "/v2/plugin/login/send-sms"
TOKEN_API = WEB_HOST + "/v2/plugin/login/token"

# Buddy 旅行（派猫猫）接口（v1.4.0 自 reward-helper/travel.py 吸收，契约一致）
TRAVEL_STATUS_API = WEB_HOST + "/activity/growth/buddy/travel/status"
TRAVEL_DEPART_API = WEB_HOST + "/activity/growth/buddy/travel/depart"
TRAVEL_CLAIM_API = WEB_HOST + "/activity/growth/buddy/travel/claim"
TRAVEL_UA = "WorkBuddy/5.3.14"   # 旅行接口要求的 UA
TRAVEL_LOCATION_ID = 1           # 固定咖啡馆

# 凭证三处路径（v1.2.0 约定不变；此处为唯一真相源）
CONFIG_PATHS = [
    Path("/root/.codebuddy/checkin/checkin_config.json"),
    SKILL_DIR / "config.json",
    HERE / "config.json",
]

DEFAULT_DOMAIN = "www.codebuddy.cn"
ALT_DOMAIN = "copilot.tencent.com"   # X-Domain 兜底值
REFRESH_AHEAD_DAYS = 3               # auto 策略：过期前 N 天主动轮换
ROTATE_STALE_DAYS = 3                # doctor：轮换超过 N 天未发生 → 告警

TOKEN_KEYS = ("accessToken", "access_token", "token", "idToken", "id_token")
RT_KEYS = ("refreshToken", "refresh_token")
EXP_KEYS = ("expiresAt", "expires_at", "expireTime", "expire_time", "exp")
UID_KEYS = ("uid", "userId", "user_id", "accountId", "account_id", "sub")
DOMAIN_KEYS = ("domain",)
ENT_KEYS = ("enterpriseId", "enterprise_id", "tenantId", "tenant_id")
PLACEHOLDER_MARKS = ("PASTE_", "YOUR_TOKEN", "YOUR_UID", "CHANGEME")


def now_cn():
    return datetime.now(CN_TZ)


def now_iso():
    return now_cn().isoformat()


def log(msg):
    print("[%s] %s" % (now_cn().strftime("%Y-%m-%d %H:%M:%S"), msg), flush=True)


def mask(v, n=8):
    v = v or ""
    return (v[:n] + "****") if len(v) > n else "****"


def is_real(v):
    v = (v or "").strip()
    return bool(v) and not any(p in v.upper() for p in PLACEHOLDER_MARKS)


def deep_find(obj, keys):
    """在任意嵌套 JSON 里递归找第一个命中的字符串字段。"""
    lk = [k.lower() for k in keys]
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, str) and v.strip() and k.lower() in lk:
                return v.strip()
        for v in obj.values():
            r = deep_find(v, keys)
            if r:
                return r
    elif isinstance(obj, list):
        for x in obj:
            r = deep_find(x, keys)
            if r:
                return r
    return None


def deep_find_int(obj, keys):
    lk = [k.lower() for k in keys]
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool) and k.lower() in lk:
                return int(v)
        for v in obj.values():
            r = deep_find_int(v, keys)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for x in obj:
            r = deep_find_int(x, keys)
            if r is not None:
                return r
    return None


def jwt_sub(token):
    """从 JWT payload 取 sub（uid），失败返回 None。"""
    try:
        parts = (token or "").split(".")
        if len(parts) < 2:
            return None
        pad = "=" * (-len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode(parts[1] + pad).decode("utf-8"))
        return payload.get("sub") or payload.get("uid")
    except Exception:
        return None


def norm_expires(exp):
    """秒/毫秒时间戳归一化为毫秒；秒级自动 x1000。"""
    if not exp:
        return 0
    try:
        exp = int(exp)
    except Exception:
        return 0
    return exp * 1000 if 0 < exp < 1e12 else exp


def describe_exp(exp_ms):
    exp_ms = norm_expires(exp_ms)
    if not exp_ms:
        return "未知"
    dt = datetime.fromtimestamp(exp_ms / 1000)
    return "%s（剩 %d 天）" % (dt.strftime("%Y-%m-%d %H:%M"), (dt - datetime.now()).days)


def http_post(url, payload=None, headers=None):
    data = json.dumps(payload or {}).encode("utf-8")
    h = {"Content-Type": "application/json", "Accept": "application/json",
         "User-Agent": "wb-checkin/1.3"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=data, headers=h, method="POST")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def http_get(url, headers=None):
    """GET 请求（v1.4.0 新增，旅行状态查询用）。"""
    h = {"Accept": "application/json", "User-Agent": "wb-checkin/1.3"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h, method="GET")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_travel_headers(cfg, access_token):
    """旅行接口专用 headers：Bearer + X-User-Id + 指定 UA（v1.4.0）。"""
    h = {
        "Accept": "application/json",
        "Authorization": "Bearer %s" % access_token,
        "User-Agent": TRAVEL_UA,
    }
    if is_real(cfg.get("uid")):
        h["X-User-Id"] = cfg["uid"]
    return h


def load_cfg(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def write_configs(cfg, paths=None):
    """原子写入全部配置路径：合并旧字段、旧 refresh_token 转存备份、0600。

    返回成功写入的路径列表；任一失败不影响其他路径。
    """
    paths = paths or CONFIG_PATHS
    written = []
    for p in paths:
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            old = load_cfg(p)
            merged = dict(old)
            for k, v in cfg.items():
                if v:
                    merged[k] = v
            # 轮换发生时把旧 refresh_token 转存为 refresh_token_prev（兜底重试用）
            new_rt = cfg.get("refresh_token")
            old_rt = old.get("refresh_token")
            if new_rt and old_rt and new_rt != old_rt:
                merged["refresh_token_prev"] = old_rt
            tmp = p.with_name(p.name + ".tmp")
            tmp.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, p)
            try:
                os.chmod(p, stat.S_IRUSR | stat.S_IWUSR)
            except Exception:
                pass
            written.append(str(p))
        except Exception as e:
            print("[警告] 写入失败 %s: %s" % (p, e), file=sys.stderr)
    return written


def read_runtime_config(config_path=None):
    """环境变量优先；否则按 CONFIG_PATHS 顺序取第一个含有效凭证的文件。

    "有效凭证" = 有效 access_token 或 有效 refresh_token（后者支持纯 RT 恢复）。
    """
    cfg = {
        "access_token": os.environ.get("WB_ACCESS_TOKEN", "").strip(),
        "uid": os.environ.get("WB_UID", "").strip(),
        "domain": os.environ.get("WB_DOMAIN", "").strip(),
        "enterprise_id": os.environ.get("WB_ENTERPRISE_ID", "").strip(),
        "expires_at": norm_expires(os.environ.get("WB_EXPIRES_AT", "0") or 0),
        "refresh_token": os.environ.get("WB_REFRESH_TOKEN", "").strip(),
        "refresh_token_prev": "",
        "rotated_at": "",
    }
    env_ready = bool(is_real(cfg["access_token"]) and is_real(cfg["uid"]))
    if not env_ready:
        paths = [Path(config_path)] if config_path else list(CONFIG_PATHS)
        chosen = None
        for p in paths:
            if not p.exists():
                continue
            fc = load_cfg(p)
            if is_real(fc.get("access_token")) or is_real(fc.get("refresh_token")):
                chosen = (p, fc)
                break
        if chosen:
            p, fc = chosen
            for k in ("access_token", "uid", "domain", "enterprise_id",
                      "refresh_token", "refresh_token_prev", "rotated_at"):
                if not cfg.get(k) and fc.get(k):
                    cfg[k] = fc[k]
            cfg["expires_at"] = cfg["expires_at"] or norm_expires(fc.get("expires_at", 0))
            cfg["_source"] = str(p)
        else:
            cfg["_source"] = ""
    else:
        cfg["_source"] = "environment"
    cfg["domain"] = cfg.get("domain") or DEFAULT_DOMAIN
    return cfg


def token_needs_refresh(cfg, ahead_days=REFRESH_AHEAD_DAYS):
    """auto 策略判断：无过期信息 / 已过期 / 临近过期 → 需要主动轮换。"""
    exp = norm_expires(cfg.get("expires_at", 0))
    if not exp:
        return True
    return (datetime.fromtimestamp(exp / 1000) - datetime.now()).days < ahead_days


def rotate_tokens(cfg, logger=log):
    """双令牌轮换：refresh_token → 新 access_token + 新 refresh_token。

    稳健性设计：
      - X-Domain 兜底：先试配置域，失败再试备用域
      - 旧令牌备份：当前 refresh_token 失败时，用 refresh_token_prev 再试
    始终返回 (new_cfg 或 None, 原因)。成功时 new_cfg 含 rotated_at。
    """
    rts = []
    for rt in (cfg.get("refresh_token", ""), cfg.get("refresh_token_prev", "")):
        if is_real(rt) and rt not in rts:
            rts.append(rt)
    if not rts:
        return None, "无可用 refresh_token"
    domains = []
    for d in (cfg.get("domain") or DEFAULT_DOMAIN, ALT_DOMAIN):
        if d not in domains:
            domains.append(d)

    last = "未知错误"
    for idx, rt in enumerate(rts):
        for domain in domains:
            try:
                r = http_post(REFRESH_API, {}, headers={
                    "X-Refresh-Token": rt,
                    "X-Auth-Refresh-Source": "plugin",
                    "X-Domain": domain,
                })
            except urllib.error.HTTPError as e:
                body = ""
                try:
                    body = e.read().decode("utf-8", "ignore")[:120]
                except Exception:
                    pass
                last = "HTTP %s %s (domain=%s, rt#%d)" % (e.code, body, domain, idx + 1)
                if e.code in (401, 403):
                    continue
                return None, last
            except Exception as e:
                return None, "网络异常: %s" % e
            if r.get("code") not in (0, 200):
                last = "code=%s msg=%s (domain=%s, rt#%d)" % (
                    r.get("code"), r.get("msg"), domain, idx + 1)
                continue
            blob = r.get("data") if isinstance(r.get("data"), dict) else r
            at = deep_find(blob, TOKEN_KEYS)
            rt2 = deep_find(blob, RT_KEYS) or rt
            if not at:
                last = "响应缺少 accessToken (domain=%s, rt#%d)" % (domain, idx + 1)
                continue
            new_cfg = dict(cfg)
            new_cfg["access_token"] = at
            new_cfg["refresh_token"] = rt2
            exp = norm_expires(deep_find_int(blob, EXP_KEYS))
            if exp:
                new_cfg["expires_at"] = exp
            uid = deep_find(blob, UID_KEYS)
            if uid and not is_real(cfg.get("uid")):
                new_cfg["uid"] = uid
            new_cfg["rotated_at"] = now_iso()
            logger("双令牌轮换成功（domain=%s，新令牌有效期 %s）" % (domain, describe_exp(exp)))
            return new_cfg, ""
    return None, last


def build_headers(cfg, access_token):
    h = {
        "Accept": "application/json",
        "Authorization": "Bearer %s" % access_token,
        "Content-Type": "application/json",
        "X-Domain": cfg.get("domain") or DEFAULT_DOMAIN,
        "User-Agent": "wb-checkin/1.3",
    }
    if is_real(cfg.get("uid")):
        h["X-User-Id"] = cfg["uid"]
    if cfg.get("enterprise_id"):
        h["X-Enterprise-Id"] = cfg["enterprise_id"]
        h["X-Tenant-Id"] = cfg["enterprise_id"]
    return h
