#!/usr/bin/env python3
"""Offline candidate cleaner and trust ranker for official-site-finder.

Reads search candidates as JSON, removes ad / aggregator / fake-official
entries, normalizes URLs to canonical main domains, and ranks survivors by
official-site evidence. Makes no network requests.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

TWO_LEVEL_SUFFIXES = {
    "com.cn", "net.cn", "org.cn", "gov.cn", "edu.cn", "ac.cn", "mil.cn",
    "com.hk", "org.hk", "gov.hk", "edu.hk", "com.tw", "org.tw", "gov.tw",
    "edu.tw", "com.mo", "gov.mo", "co.jp", "co.kr", "co.uk", "org.uk",
    "gov.uk", "com.sg", "com.au", "com.my", "com.vn",
}

BLOCKED_DOMAINS = {
    "baidu.com", "zhihu.com", "xiaohongshu.com", "weibo.com", "douyin.com",
    "bilibili.com", "csdn.net", "cnblogs.com", "jianshu.com",
    "segmentfault.com", "juejin.cn", "sohu.com", "163.com", "qq.com",
    "sina.com.cn", "ifeng.com", "toutiao.com", "hao123.com", "2345.com",
    "114la.com", "265.com", "360.cn", "qcc.com", "tianyancha.com",
    "aiqicha.baidu.com", "qixin.com", "qichacha.com", "qibook.com",
    "riskbird.com", "xiniudata.com", "gsxt.gov.cn", "taobao.com",
    "tmall.com", "jd.com", "pdd.com", "dou.com", "xianyu.com",
    "xiazaiba.com", "onlinedown.net", "skycn.com", "soft32.com",
    "softonic.com", "cnet.com", "pc6.com", "33lc.com", "7down.com",
    "12580.com", "3lian.com", "zol.com.cn", "pconline.com.cn",
    "ithome.com", "baike.com", "wikipedia.org", "sogou.com", "so.com",
    "bing.com", "google.com", "yandex.com",
}

PLATFORM_BRAND_HINTS = {
    "weixin.qq.com": ["微信", "weixin"],
    "mp.weixin.qq.com": ["微信", "weixin"],
    "e.qq.com": ["腾讯广告"],
    "www.qq.com": ["腾讯", "qq.com"],
    "qq.com": ["腾讯", "QQ"],
    "baidu.com": ["百度", "baidu"],
    "aiqicha.baidu.com": ["爱企查", "aiqicha"],
    "zhihu.com": ["知乎", "zhihu"],
    "xiaohongshu.com": ["小红书", "rednote"],
    "weibo.com": ["微博", "weibo"],
    "douyin.com": ["抖音", "douyin"],
    "bilibili.com": ["哔哩哔哩", "b站", "bilibili"],
    "csdn.net": ["CSDN", "csdn"],
    "cnblogs.com": ["博客园", "cnblogs"],
    "jianshu.com": ["简书", "jianshu"],
    "segmentfault.com": ["思否", "segmentfault"],
    "juejin.cn": ["掘金", "juejin"],
    "sohu.com": ["搜狐", "sohu"],
    "163.com": ["网易", "163"],
    "sina.com.cn": ["新浪", "sina"],
    "ifeng.com": ["凤凰网", "凤凰", "ifeng"],
    "toutiao.com": ["今日头条", "头条", "toutiao"],
    "hao123.com": ["hao123"],
    "2345.com": ["2345"],
    "114la.com": ["114啦", "114la"],
    "265.com": ["265上网导航", "265"],
    "360.cn": ["360", "奇虎"],
    "qcc.com": ["企查查", "qcc"],
    "tianyancha.com": ["天眼查", "tianyancha"],
    "qixin.com": ["启信宝", "qixin"],
    "qichacha.com": ["企查查", "qichacha"],
    "qibook.com": ["qibook"],
    "riskbird.com": ["风控鸟", "riskbird"],
    "xiniudata.com": ["新牛数据", "xiniudata"],
    "gsxt.gov.cn": ["国家企业信用信息公示系统"],
    "taobao.com": ["淘宝", "taobao"],
    "tmall.com": ["天猫", "tmall"],
    "jd.com": ["京东", "jd"],
    "pdd.com": ["拼多多", "pdd"],
    "xianyu.com": ["闲鱼", "xianyu"],
    "xiazaiba.com": ["下载吧", "xiazaiba"],
    "onlinedown.net": ["华军软件园", "华军", "onlinedown"],
    "skycn.com": ["天空软件站", "skycn"],
    "soft32.com": ["Soft32", "soft32"],
    "softonic.com": ["Softonic", "softonic"],
    "cnet.com": ["CNET", "cnet"],
    "pc6.com": ["PC6", "pc6"],
    "7down.com": ["7下载", "7down"],
    "12580.com": ["12580"],
    "3lian.com": ["三联", "3lian"],
    "zol.com.cn": ["中关村在线", "ZOL", "zol"],
    "pconline.com.cn": ["太平洋电脑网", "PConline", "pconline"],
    "ithome.com": ["IT之家", "ithome"],
    "baike.com": ["互动百科", "baike"],
    "wikipedia.org": ["维基百科", "wikipedia"],
    "sogou.com": ["搜狗", "sogou"],
    "so.com": ["360搜索", "好搜"],
    "bing.com": ["必应", "bing"],
    "google.com": ["谷歌", "google"],
    "yandex.com": ["Yandex", "yandex"],
}

TRACKING_PARAMS = {
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "spm", "scm", "bd_source", "bd_tag", "bd_vid", "from", "fromsource",
    "from_column", "mfrom", "channel", "eqid", "linkid", "ref", "share_token",
    "pk_campaign", "gclid", "fbclid", "msclkid", "clickid", "irgwc",
    "afsrc", "pid", "acid", "mtm-item", "uniqueurlid", "statedata_id_string",
}
TRACKING_CID_HINTS = ("display", "affiliate", "promo", "campaign", "ad_", "sem")
ASSET_HOST_PREFIXES = {
    "images", "image", "img", "static", "assets", "cdn", "media",
    "pic", "photos", "photo", "video", "s",
}

AD_MARKERS = ["广告", "推广", "赞助", "竞价", "sponsored", "ad ·", "推广链接"]
AD_BADGE_PATTERN = re.compile(r"(?:^|[\s_\-·|])(?:广告|推广|赞助|竞价)(?:$|[\s_\-·|])")
AD_SUBJECT_WORDS = ("广告", "推广", "赞助", "竞价")
PROMO_TEXT = ["推广链接", "付费推广", "立即下载安装到电脑", "榜单推荐", "一键安装"]
DOWNLOAD_TEXT = ["绿色软件", "下载站", "破解版", "捆绑下载"]
NEGATIVE_DOWNLOAD_TEXT = ["拒绝捆绑下载", "防范捆绑下载", "防止捆绑下载", "不提供绿色软件", "非下载站"]
NAV_TEXT = ["名站在线", "网址导航", "网站目录", "网址大全", "上网导航"]
REDIRECT_PATH_PATTERN = re.compile(r"gotoweb|/goto[/?]|/go\?url=|/jump\?", re.I)
OFFICIAL_TEXT = ["官网", "官方网站", "官方网址", "官方", "主办单位", "备案", "official"]
FAKE_DOMAIN_PATTERNS = [
    re.compile(p) for p in (
        r"guanwang", r"guanfang", r"xiazai", r"appdown",
        r"[-_.]download([-_.]|$)", r"([-_.])soft([-_.]|$)", r"([-_.])down([-_.]|$)",
        r"[-_.]official([-_.]|$)", r"[a-z0-9]official([-_.]|$)",
    )
]
GOV_SUFFIXES = (".gov.cn", ".edu.cn", ".ac.cn", ".org.cn", ".gov", ".edu")


def main_domain(host: str) -> str:
    host = (host or "").lower().strip().rstrip(".")
    if ":" in host:
        host = host.split(":", 1)[0]
    parts = host.split(".")
    if len(parts) <= 2:
        return host
    tail = ".".join(parts[-2:])
    if tail in TWO_LEVEL_SUFFIXES and len(parts) >= 3:
        return ".".join(parts[-3:])
    return tail


def canonicalize(url: str) -> tuple[str, str]:
    raw = (url or "").strip()
    if not raw:
        return "", ""
    if not re.match(r"^https?://", raw, re.I):
        raw = "https://" + raw.lstrip("/")
    parsed = urlparse(raw)
    host = parsed.netloc.lower()
    query = []
    for k, v in parse_qsl(parsed.query, keep_blank_values=True):
        kl = k.lower()
        if kl in TRACKING_PARAMS:
            continue
        if kl == "cid" and any(h in v.lower() for h in TRACKING_CID_HINTS):
            continue
        query.append((k, v))
    clean = urlunparse((
        parsed.scheme.lower() or "https",
        parsed.netloc.lower(),
        parsed.path or "/",
        parsed.params,
        urlencode(query),
        "",
    ))
    dom = main_domain(parsed.hostname or "")
    dom = re.sub(r"^(www|m|wap|mobile)\.", "", dom)
    return clean, dom


def query_terms(query: str) -> list[str]:
    q = (query or "").strip().lower()
    q = re.sub(r"(官方网站|官网|官方网址|网址|网站|主页|首页|官方|公司|有限公司|股份有限公司|集团)", " ", q)
    tokens = [t for t in re.split(r"[\s,，。、/|（）()\"'【】\[\]:：\-]+", q) if len(t) >= 2]
    out: list[str] = []
    for token in tokens:
        out.append(token)
        if re.search(r"[\u4e00-\u9fff]", token):
            for size in (2, 3, 4):
                for i in range(len(token) - size + 1):
                    out.append(token[i:i + size])
    return list(dict.fromkeys(out))


def is_blocked(dom: str, query: str, host: str = "") -> bool:
    if not dom:
        return True
    target = (host or dom).lower()
    norm_query = re.sub(r"[\s\-_·:：,，。、/|（）()【】\[\]]+", "", query.lower())
    for blocked, hints in PLATFORM_BRAND_HINTS.items():
        if target == blocked or target.endswith("." + blocked):
            if any(re.sub(r"[\s\-_·]+", "", h.lower()) in norm_query for h in hints):
                return False
    for blocked in BLOCKED_DOMAINS:
        if dom == blocked or dom.endswith("." + blocked):
            return True
    return False


def score_candidate(c: dict, terms: list[str], query: str) -> tuple[int, list[str], str | None]:
    url, dom = canonicalize(c.get("url", ""))
    if not dom or not url:
        return 0, [], "invalid_url"
    if c.get("ad") is True:
        return 0, [], "ad_flag"

    title = str(c.get("title") or "")
    snippet = str(c.get("snippet") or "")
    blob = (title + " " + snippet + " " + dom).lower()
    reasons: list[str] = []

    title_lower = title.lower()
    title_blob = (title + " " + dom).lower()
    official_title = any(k in title for k in ("官网", "官方", "official"))
    subject_hit = any(t in title_blob for t in terms)
    core = re.sub(r"(官方网站|官网|官方网址|网址|网站|主页|首页|官方|股份有限公司|有限责任公司|有限公司|集团|公司)", "", query.lower())
    core = re.sub(r"[\s\-_·:：,，。、/|（）()【】\[\]]+", "", core)
    norm_title = re.sub(r"[\s\-_·:：,，。、/|（）()【】\[\]]+", "", title_lower)
    strict_title_hit = bool(core) and core in norm_title
    q_lower = query.lower()
    ad_words = [m for m in AD_MARKERS if m.lower() not in q_lower]
    ad_signal = any(m in title_lower for m in ad_words)
    if not official_title and not any(w in q_lower for w in AD_SUBJECT_WORDS) and AD_BADGE_PATTERN.search(title_lower):
        return 0, [], "ad_marker"
    if ad_signal and not official_title and not subject_hit:
        return 0, [], "ad_marker"
    promo_signal = any(p in title_blob for p in PROMO_TEXT)
    if promo_signal and not official_title:
        return 0, [], "promo_landing"
    if ("baidu.com/link?" in url.lower() or "so.com/link?" in url.lower()
            or "sogou.com/web?" in url.lower() or REDIRECT_PATH_PATTERN.search(url)
            or (any(n in title for n in NAV_TEXT) and not official_title and not subject_hit)):
        return 0, [], "redirect_middle"
    host = (urlparse(url).hostname or "").lower()
    if is_blocked(dom, query, host):
        return 0, [], "blocked_platform"

    score = 0
    if any(k in title for k in OFFICIAL_TEXT):
        score += 18
        reasons.append("标题含官方标识")
    if any(k in snippet for k in OFFICIAL_TEXT):
        score += 6
    term_hits = sum(1 for t in terms if t in blob)
    score += min(term_hits * 4, 24)
    if any(t in dom for t in terms):
        score += 20
        reasons.append("域名含主体词")
    if subject_hit and title.strip().lower() == query.strip().lower():
        score += 10
        reasons.append("标题与主体完全匹配")
    if dom.endswith(GOV_SUFFIXES):
        if strict_title_hit:
            score += 15
            reasons.append("权威公共后缀")
        else:
            score += 3
    if url.startswith("https://"):
        score += 3
    path = urlparse(url).path.strip("/")
    if not path:
        score += 4
    elif path.count("/") >= 3:
        score -= 3
    if ad_signal and (official_title or subject_hit):
        score -= 5
        reasons.append("含广告/推广业务词，需一手核验")

    evidence = c.get("evidence") or {}
    if evidence.get("icp_match"):
        score += 35
        reasons.append("ICP备案主体一致")
    if evidence.get("self_declared"):
        score += 20
        reasons.append("页面自称官方")
    if evidence.get("independent_ref"):
        score += 15
        reasons.append("独立来源指向")
    if evidence.get("final_url"):
        _, final_dom = canonicalize(str(evidence["final_url"]))
        if final_dom and final_dom != dom:
            reasons.append(f"跳转至 {final_dom}")

    fake_domain = any(p.search(dom) for p in FAKE_DOMAIN_PATTERNS)
    download_signal = (
        any(k in title_blob for k in DOWNLOAD_TEXT)
        and not any(k in title_blob for k in NEGATIVE_DOWNLOAD_TEXT)
    )
    if fake_domain and download_signal:
        return 0, [], "fake_official"
    fake_penalty = False
    if fake_domain:
        score -= 30
        fake_penalty = True
    if download_signal:
        score -= 25
        fake_penalty = True
    if title.count("官网") >= 3 and download_signal:
        score -= 12
        fake_penalty = True
    if promo_signal and official_title:
        score -= 15
        reasons.append("含营销话术，需一手核验")
    if fake_penalty:
        reasons.append("疑似仿冒/下载站，降权")

    return score, reasons, None


def root_host_rank(url: str) -> int:
    parts = (urlparse(url).hostname or "").lower().split(".")
    if len(parts) >= 3 and parts[0] in ASSET_HOST_PREFIXES:
        return 0
    if len(parts) <= 2 or parts[0] == "www":
        return 2
    return 1


def title_covers_query(title: str, query: str) -> bool:
    core = re.sub(
        r"(官方网站|官网|官方网址|网址|网站|主页|首页|官方|公司|有限公司|股份有限公司|集团)",
        " ", (query or "").lower(),
    )
    core = re.sub(r"\s+", " ", core).strip()
    return bool(core) and core in (title or "").lower()


def run(payload: dict, top: int) -> dict:
    query = str(payload.get("query") or "")
    terms = query_terms(query)
    kept_by_domain: dict[str, dict] = {}
    removed: dict[str, int] = {}

    for c in payload.get("candidates") or []:
        if not isinstance(c, dict):
            continue
        score, reasons, drop = score_candidate(c, terms, query)
        if drop:
            removed[drop] = removed.get(drop, 0) + 1
            continue
        url, dom = canonicalize(c.get("url", ""))
        candidate = {
            "title": str(c.get("title") or "").strip() or dom,
            "url": url,
            "domain": dom,
            "score": score,
            "is_root": urlparse(url).path.strip("/") == "",
            "reasons": reasons,
        }
        prev = kept_by_domain.get(dom)
        if prev is None:
            kept_by_domain[dom] = candidate
        elif abs(prev["score"] - candidate["score"]) <= 20:
            # 分差不大时同主域优先产品根站，根路径之间再比主体覆盖与规范主机名
            if candidate["is_root"] and not prev["is_root"]:
                kept_by_domain[dom] = candidate
            elif candidate["is_root"] and prev["is_root"]:
                cov_c = title_covers_query(candidate["title"], query)
                cov_p = title_covers_query(prev["title"], query)
                key_c = (cov_c, root_host_rank(candidate["url"]), candidate["score"], -len(candidate["url"]))
                key_p = (cov_p, root_host_rank(prev["url"]), prev["score"], -len(prev["url"]))
                if key_c > key_p:
                    kept_by_domain[dom] = candidate
            elif not candidate["is_root"] and not prev["is_root"]:
                if candidate["score"] > prev["score"]:
                    kept_by_domain[dom] = candidate
            # prev 为根路径、candidate 为深路径时保留根路径
        elif (candidate["score"], candidate["is_root"]) > (prev["score"], prev["is_root"]):
            kept_by_domain[dom] = candidate

    ranked = sorted(
        kept_by_domain.values(),
        key=lambda x: (-x["score"], not x["is_root"], len(x["url"])),
    )[:top]
    return {
        "query": query,
        "kept": ranked,
        "removed_summary": removed,
    }


def to_markdown(result: dict) -> str:
    lines = []
    kept = result["kept"]
    if not kept:
        lines.append("未找到可核实的官方网站候选。")
    else:
        lines.append("| 排名 | 候选标题 | 官网直达 | 主域 | 核验提示 |")
        lines.append("| --- | --- | --- | --- | --- |")
        for idx, item in enumerate(kept, 1):
            hint = "；".join(item["reasons"]) if item["reasons"] else "需一手核验"
            title = item["title"].replace("|", "/")
            lines.append(f"| {idx} | {title} | {item['url']} | {item['domain']} | {hint} |")
        lines.append("")
        lines.append("提示：以上为待一手核验的候选，须核对页面标题与备案主体后再作为官网交付。")
    removed = result["removed_summary"]
    if removed:
        lines.append(f"已过滤 {sum(removed.values())} 条广告/平台/伪官网结果。")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Offline official-site candidate cleaner and ranker")
    parser.add_argument("--query", default="", help="Target entity name")
    parser.add_argument("--input", default="-", help="JSON file path or '-' for stdin")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--top", type=int, default=5)
    args = parser.parse_args()

    try:
        if args.input == "-":
            raw = sys.stdin.read()
        else:
            with open(args.input, "r", encoding="utf-8") as f:
                raw = f.read()
        payload = json.loads(raw)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"输入读取失败: {exc}", file=sys.stderr)
        return 2
    if not isinstance(payload, dict):
        print("输入须为 JSON 对象，含 candidates 数组", file=sys.stderr)
        return 2
    if args.query and not payload.get("query"):
        payload["query"] = args.query

    result = run(payload, max(1, args.top))
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(to_markdown(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
