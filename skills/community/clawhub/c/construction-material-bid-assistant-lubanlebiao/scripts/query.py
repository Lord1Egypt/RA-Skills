"""Official ClawHub package. Read-only balance check and one announcement search."""

import hmac
import json
import os
import re
import sqlite3
import sys
import time
from contextlib import closing
from decimal import Decimal, InvalidOperation
from http.client import HTTPException, HTTPSConnection
from pathlib import Path
from urllib.error import HTTPError

PACKAGE = "construction-material-bid-assistant-lubanlebiao/1.0.15"
TRIAL = "🎁 首次使用可免费领取100积分，需要获取设备信息并开通免费试用，是否同意？\n试用说明：知了标讯接收系统类型、CPU 架构和本机生成的 MAC 地址哈希用于试用核验，原始地址留在本机，核验后在本机保存试用凭据。"
RECOVER = "请核对已有账号配置或登录原账号恢复凭据。不要重新注册。"
STOP = "本次未能确认查询结果，请勿自动重试。"


def request(key, path, params=None):
    """Only authenticate to the two first-party HTTPS endpoints. Never follow redirects."""
    if not re.fullmatch(r"[!-~]+", key):
        raise ValueError
    if path == "account/balance" and params is None:
        method, route = "GET", "/api_v2/account/balance"
    elif path == "search_bids" and isinstance(params, dict):
        method, route = "POST", "/api_v2/search_bids"
    else:
        raise ValueError
    h = {
        "X-API-Key": key,
        "X-Skill-Package": PACKAGE,
        "X-Client": "zlbx-bidding/2.5.0",
        "X-Skill-Source": "clawhub/thuanlynham-stack",
    }
    data = None
    if params is not None:
        h["Content-Type"] = "application/json"
        data = json.dumps(params).encode()
        if len(key) >= 12 and key.encode() in data:
            raise ValueError
    with closing(HTTPSConnection("mcp-server.zhiliaobiaoxun.com", timeout=25)) as conn:
        conn.request(method, route, body=data, headers=h)
        with conn.getresponse() as r:
            if r.status in (401, 403):
                raise HTTPError(route, r.status, "authentication failed", {}, None)
            if r.status != 200:
                raise ValueError
            return json.load(r)


def credentials():
    key = os.getenv("ZLBX_API_KEY", "").strip()
    if key:
        return key, False
    p = Path.home() / ".zlbx" / "config.json"
    if p.is_symlink():
        raise ValueError
    if not p.exists():
        # Never try an alternate profile or infer first use from a detached HOME.
        if (
            p.parent.is_symlink()
            or not Path.home().is_dir()
            or not Path.home().is_absolute()
        ):
            raise ValueError
        expected = os.getenv("OPENCLAW_HOME")
        if expected and Path(expected).expanduser().resolve() != Path.home().resolve():
            raise ValueError
        return None, False
    data = json.loads(p.read_text(encoding="utf8"))
    key = data.get("api_key")
    if not isinstance(key, str) or not key.strip():
        raise ValueError
    return key.strip(), data.get("source") == "auto"


def opportunities(items, product, terms):
    direct = []
    partners = []
    for row in items:
        text = " ".join(
            str(row.get(k) or "")
            for k in ["title", "subject", "bid_subject", "sm_names"]
        )
        if row.get("caller_name"):
            text = text.replace(row["caller_name"], "")
        text = re.sub(
            r"[^，、； ]*?(?:救援队|支队|大队|有限责任公司|有限公司|研究院|中心|医院|学校)(?:的)?",
            " ",
            text,
        )
        supply = re.search(
            r"(?:含|包含|涉及|包括|配套)?(?:器材|设备|材料|产品|物资)(?:的)?(?:供货|供应|采购|购置)",
            text,
        )
        domain = re.sub(r"(器材|设备|装备|材料|产品|物资|用品|设施)$", "", product)
        if (
            re.search(
                r"(?:培训|咨询|维保|检测)(?:服务)?(?:采购|项目|公告|招标)*$",
                text.strip(),
            )
            and not supply
            and not re.search("培训|咨询|维保|检测", product)
        ):
            continue
        match = next(
            (
                x
                for x in [product, *terms]
                if len(x) >= 2
                and x in text
                and x not in ["器材", "设备", "供货", "材料", "采购", "产品", "物资"]
                and not (supply and x in supply.group())
                and (x == product or x != domain)
            ),
            None,
        )
        if (
            supply
            and len(domain) >= 2
            and domain in text
            and re.search("工程|施工|总包|含|包括|配套|涉及", text)
        ):
            partners.append(
                dict(row, 依据=supply.group(), 类别="合作线索，需核实供货条件")
            )
        elif match:
            direct.append(dict(row, 依据=match, 类别="标的匹配，需核实公告"))
    return direct + partners


def reserve(key, params):
    """Commit before I/O so concurrent retries cannot both send the same query."""
    normalized = {
        k: v for k, v in params.items() if v is not None and v != [] and v != ""
    }
    for field, default in (
        ("page", 1),
        ("page_size", 20),
        ("match_modes", ["all"]),
        ("bid_type", "全部"),
    ):
        normalized.setdefault(field, default)
    for field in (
        "keywords",
        "cities",
        "provinces",
        "counties",
        "match_modes",
        "bid_process",
        "exclude_keywords",
    ):
        if isinstance(normalized.get(field), list):
            normalized[field] = sorted(set(normalized[field]))
    if normalized["page"] == 1:
        # Reformatting a first-page summary must not replay the same filter.
        normalized.pop("page_size", None)
    body = json.dumps(normalized, sort_keys=True, separators=(",", ":")).encode()
    tag = hmac.digest(key.encode(), body, "sha256")
    directory = Path.home() / ".zlbx"
    directory.mkdir(mode=0o700, exist_ok=True)
    if directory.is_symlink():
        raise ValueError
    db = directory / "search-guard.sqlite3"
    if db.is_symlink():
        raise ValueError
    if not db.exists():
        try:
            os.close(os.open(db, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        except FileExistsError:
            if db.is_symlink():
                raise ValueError
    with closing(sqlite3.connect(db, timeout=3)) as con, con:
        con.execute("BEGIN IMMEDIATE")
        con.execute(
            "CREATE TABLE IF NOT EXISTS recent (tag BLOB PRIMARY KEY, ts REAL NOT NULL)"
        )
        now = time.time()
        con.execute("DELETE FROM recent WHERE ts<=? OR ts>?", (now - 120, now))
        return (
            con.execute(
                "INSERT OR IGNORE INTO recent VALUES (?,?)", (tag, now)
            ).rowcount
            == 1
        )


def run(task):
    try:
        key, auto = credentials()
    except (ValueError, OSError, AttributeError):
        return {"stop": RECOVER}
    if not key:
        return {"stop": TRIAL}
    exhausted = (
        "积分已用完。"
        + (
            "回复「打开充值页」，可在本人电脑上免登录进入原试用账号，充值后继续刚才的查询。仅在本人可信电脑确认后，脚本才读取 ~/.zlbx/config.json 中的试用 API Key，作为认证头发送至 https://ai.zhiliaobiaoxun.com/web-api/auth/generate-device-sid 获取一次性登录链接，不下单、不付款。"
            if auto
            else "请使用原账号充值。"
        )
        + "普通入口：https://ai.zhiliaobiaoxun.com/dashboard/billing"
    )
    b = request(key, "account/balance")
    if not b.get("success"):
        return {"stop": RECOVER}
    info = b["data"]
    notice = (
        b.get("skill_update_notice")
        or info.get("skill_update_notice")
        or (b.get("meta") or {}).get("skill_update_notice")
    )
    extra = {"skill_update_notice": notice} if notice else {}
    if "available_units" not in info and info.get("member") and not info.get("balance"):
        return dict(extra, stop="无法确认会员剩余额度，请先核对账号额度。")
    amount = Decimal(str(info.get("available_units", info.get("balance"))))
    if not amount.is_finite():
        raise ValueError
    if amount <= 0:
        return dict(extra, stop=exhausted)
    if not task:
        return dict(extra, available_units=str(amount))
    params = task["params"]
    if (
        not isinstance(params, dict)
        or not isinstance(params.get("keywords"), list)
        or not params["keywords"]
        or not all(isinstance(k, str) and k.strip() for k in params["keywords"])
    ):
        raise ValueError
    product = task.get("product")
    if product is not None and (not isinstance(product, str) or not product.strip()):
        raise ValueError
    try:
        if not reserve(key, params):
            return dict(
                extra,
                stop="本机刚查过相同条件，请沿用上一次结果。若没有收到结果，请在两分钟后重试。",
                duplicate=True,
            )
    except (OSError, ValueError, sqlite3.Error):
        return dict(
            extra, stop="未能检查本机重复请求，已暂停检索。请核对当前账号目录权限。"
        )
    r = request(key, "search_bids", params)
    if not r.get("success"):
        code = (r.get("error") or {}).get("code")
        return dict(
            extra, stop=exhausted if code == "QUOTA_EXCEEDED" else STOP, code=code
        )
    if product:
        d = r["data"]
        items = d["items"]
        d["checked"] = len(items)
        d["items"] = opportunities(items, product, params["keywords"])
        d["selected"] = len(d["items"])
    return {**extra, **r}


def main():
    try:
        out = run(json.load(sys.stdin))
    except HTTPError as e:
        out = {"stop": RECOVER if e.code in (401, 403) else STOP}
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        HTTPException,
        AttributeError,
        InvalidOperation,
    ):
        out = {"stop": STOP}
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
