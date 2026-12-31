#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""__PROJECT_NAME__ — C2 通道：HTTP 拉 HTML + lxml 解析表格（由 web-use skill 脚手架生成于 __GENERATED__）。

适用：数据表**已在原始 HTML 里**（服务端渲染），不需要启动浏览器。
流程：读 config.json → 带 Cookie 请求页面 → html_extract 解析表格（自动展开 colspan/rowspan、
合并多级表头）→ 自动翻页（url_param / rel_next）→ 本地筛选 → 增量去重 → 写 xlsx。

通用能力都在 lib/ 下，**优先复用，不要重写**：
  - web_client   : 会话 / Cookie / 重试
  - html_extract : 编码仲裁 / 表格抽取 / 分页识别 / 选择器建议
  - xlsx_lite    : 纯标准库 xlsx 读写（防科学计数法、前导零丢失）
  - export_state : 幂等去重 + 列漂移检测

用法：
    python3 scrape_html.py --check               # 验证可访问性与登录态
    python3 scrape_html.py --limit 20 --dry-run  # 小样本统计，不写文件
    python3 scrape_html.py                       # 全量导出
    python3 scrape_html.py --state               # 增量：只导出未导出过的行
    python3 scrape_html.py --field 状态=处理中   # 按列筛选（AND）
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "lib"))

import requests                   # noqa: E402
import web_client as wc           # noqa: E402
import html_extract as hx         # noqa: E402
import credentials
from export_state import (ColumnSnapshot, ExportState, append_log,
                          pending_rows, write_verified)

CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
STATE_FILE = os.path.join(BASE_DIR, ".export_state.json")
SNAPSHOT_FILE = os.path.join(BASE_DIR, ".column_snapshot.json")
LOG_FILE = os.path.join(BASE_DIR, "export.log")


def load_config(path=CONFIG_PATH):
    if not os.path.exists(path):
        sys.exit("缺少配置文件 %s" % path)
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    src = cfg.get("source") or {}
    if not src.get("url"):
        sys.exit("config.json 缺少 source.url（要抓的列表页地址）")
    return cfg


def make_session(cfg, args):
    syscfg = cfg.get("system", {})
    cookie, _ = credentials.for_cli(args, syscfg, BASE_DIR)
    s = wc.make_session(cookie or None,
                        referer=syscfg.get("referer") or syscfg.get("base_url"),
                        target=cfg["source"]["url"])
    # HTML 页面用浏览器 UA 更稳（web_client 默认是 XHR 风格）
    s.headers["Accept"] = ("text/html,application/xhtml+xml,application/xml;q=0.9,"
                           "*/*;q=0.8")
    return s, cookie


def get_page(session, url, timeout, verify_ssl=True):
    """GET 一个页面 → (html_text, final_url, encoding, encoding_source)。"""
    r = session.get(url, timeout=timeout, verify=verify_ssl,
                    allow_redirects=True)
    r.raise_for_status()
    text, enc, enc_src = hx.decode_html(r.content, headers=r.headers)
    return text, r.url, enc, enc_src


def pick_table(html_text, selector=None, min_score=0.25):
    """按选择器（或最高分）挑数据表。返回 html_extract.extract_tables 的单个 dict。"""
    tables = hx.extract_tables(html_text, selector=selector)
    tables = [t for t in tables if (t.get("score") or 0) >= min_score]
    if not tables:
        return None
    return tables[0]


def looks_like_login(html_text, final_url):
    """判定是否被重定向到登录页（Cookie 过期的第一信号）。"""
    u = (final_url or "").lower()
    if any(k in u for k in ("login", "signin", "sso", "auth")):
        return True, "最终 URL 含登录特征: %s" % final_url
    root = hx.parse_html(html_text)
    if root.xpath("//input[@type='password']"):
        return True, "页面含密码输入框"
    return False, ""


def match_filters(headers, row, args):
    """本地筛选（AND）：--field 列名=值（包含匹配，大小写不敏感）。"""
    for kv in (args.field or []):
        if "=" not in kv:
            continue
        k, v = kv.split("=", 1)
        k = k.strip()
        if k not in headers:
            sys.exit("筛选列 %r 不存在。实际列: %s" % (k, headers))
        if v.strip().lower() not in str(row[headers.index(k)]).lower():
            return False
    return True


def main():
    ap = argparse.ArgumentParser(description="__PROJECT_NAME__（C2 HTML 解析导出）")
    ap.add_argument("--config", default=CONFIG_PATH)
    ap.add_argument("--check", action="store_true", help="只验证可访问性后退出")
    ap.add_argument("--limit", type=int, help="最多收集行数（调试）")
    ap.add_argument("--pages", type=int, help="最多翻页数（默认 config.source.max_pages）")
    ap.add_argument("--field", action="append", help="列筛选 列名=值（可多次）")
    ap.add_argument("--state", action="store_true", help="增量模式：跳过已导出的行")
    ap.add_argument("--dry-run", action="store_true", help="只统计不写文件")
    ap.add_argument("-o", "--output", help="输出 xlsx（默认按 config.output 命名）")
    ap.add_argument("--insecure", action="store_true", help="跳过 SSL 校验（内网自签）")
    credentials.add_options(ap, browser=False)
    args = ap.parse_args()

    cfg = load_config(args.config)
    syscfg, src = cfg.get("system", {}), cfg["source"]
    outcfg = cfg.get("output", {})
    url = src["url"]
    selector = src.get("table_selector") or None
    id_col = src.get("id_column") or ""
    timeout = src.get("timeout", 30)
    delay = src.get("delay", 0.5)
    max_pages = args.pages or src.get("max_pages", 50)
    verify = not args.insecure

    session, cookie = make_session(cfg, args)
    print("=" * 60)
    print("  %s | C2 HTML 解析 | %s" % (syscfg.get("name", "导出"),
                                        datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    print("=" * 60)

    html_text, final_url, enc, enc_src = get_page(session, url, timeout, verify)
    print("[1] 首页: %s（编码 %s/%s，%d 字符）" % (final_url, enc, enc_src, len(html_text)))

    login, why = looks_like_login(html_text, final_url)
    if args.check:
        tbl = pick_table(html_text, selector)
        pager = hx.detect_paginator(html_text, final_url)
        print("登录态   : %s" % ("疑似登录页！" + why if login else
                                 ("带 Cookie" if cookie else "无需登录")))
        print("数据表   : %s" % ("未找到（选择器 %r，检查 config.source.table_selector）" % selector
                                if not tbl else
                                "%s（%d 行 × %d 列，score %.2f）"
                                % (tbl["selector"], tbl["n_rows"], tbl["n_cols"], tbl["score"])))
        print("分页     : %s%s" % (pager.get("type"),
                                   ("，模板 %s" % pager["template"]) if pager.get("template") else ""))
        if tbl and not login:
            print("列名     : %s" % tbl["headers"][:12])
        sys.exit(0 if (tbl and not login) else 1)
    if login:
        sys.exit("检测到登录页面，请更新凭据来源")

    # ---- 逐页收集 ----
    all_headers, all_rows = [], []
    seen_pages = {final_url}
    page_no, cur_html, cur_url = 1, html_text, final_url
    while page_no <= max_pages:
        tbl = pick_table(cur_html, selector)
        if not tbl:
            print("[!] 第 %d 页未找到数据表，停止" % page_no)
            break
        if not all_headers:
            all_headers = tbl["headers"]
            print("[2] 表头: %s" % all_headers)
        elif tbl["headers"] != all_headers:
            if args.state:
                sys.exit("分页表头发生变化，已停止增量导出，请核对唯一标识列")
            print("[!] 第 %d 页表头漂移: %s → %s（按首页表头对齐）"
                  % (page_no, all_headers[:6], tbl["headers"][:6]))
        rows = tbl["rows"]
        # 列数对齐
        w = len(all_headers)
        rows = [(r + [""] * w)[:w] for r in rows]
        all_rows.extend(rows)
        print("    第 %d 页: %d 行（累计 %d）" % (page_no, len(rows), len(all_rows)))

        if args.limit and len(all_rows) >= args.limit:
            all_rows = all_rows[:args.limit]
            break

        # 翻页
        pager = hx.detect_paginator(cur_html, cur_url)
        nxt = None
        if pager.get("type") == "url_param" and pager.get("template"):
            import re as _re
            m = _re.search(r"[?&;]%s=(\d+)" % _re.escape(pager.get("param") or "page"), cur_url)
            cur = int(m.group(1)) if m else 1
            nxt = pager["template"].replace("{page}", str(cur + 1))
            if pager.get("max_page") and cur + 1 > pager["max_page"]:
                nxt = None
        elif pager.get("type") == "rel_next" and pager.get("next_url"):
            nxt = pager["next_url"]
        elif pager.get("type") in ("js_click", "infinite_scroll"):
            print("[!] 分页是 %s 型，C2 无法翻页 → 请改用 --mode browser 脚手架"
                  % pager["type"])
        if not nxt or nxt in seen_pages:
            break
        seen_pages.add(nxt)
        time.sleep(delay)   # 限速，别把间隔调到 0
        page_no += 1
        try:
            cur_html, cur_url, _, _ = get_page(session, nxt, timeout, verify)
        except wc.OriginError as e:
            sys.exit(str(e))
        except requests.RequestException as e:
            print("[!] 第 %d 页请求失败，停止: %s" % (page_no, e))
            break

    # ---- 筛选 + 去重 ----
    matched = [r for r in all_rows if match_filters(all_headers, r, args)]
    print("[3] 扫描 %d 行，筛选命中 %d 行" % (len(all_rows), len(matched)))

    state = ExportState(STATE_FILE) if args.state else None
    id_index = None
    if state is not None:
        before = len(matched)
        matched, id_index = pending_rows(state, matched, all_headers, id_col)
        print("    增量去重: 跳过 %d 行，剩余 %d 行" % (before - len(matched), len(matched)))

    if not matched:
        print("无命中数据，未生成文件。")
        return
    if args.dry_run:
        print("[dry-run] 样例首行: %s" % dict(zip(all_headers, matched[0])))
        return

    # ---- 写出 ----
    date_str = datetime.now().strftime("%Y%m%d")
    out = args.output or os.path.join(
        BASE_DIR, outcfg.get("file_template", "{name}_{date}.xlsx").format(
            name=wc.safe_filename(syscfg.get("name", "export")), date=date_str))
    write_verified(out, all_headers, matched, outcfg.get("sheet_name", "Sheet1"),
                   state=state, id_index=id_index)
    print("[4] 已写出: %s（%d 行 × %d 列）" % (out, len(matched), len(all_headers)))

    snap = ColumnSnapshot(SNAPSHOT_FILE)
    key = syscfg.get("name", "default")
    drift = snap.detect(key, all_headers)
    print(snap.describe(key, drift))
    if not drift.changed:
        snap.update(key, all_headers)
    append_log(LOG_FILE, "pages=%d scanned=%d matched=%d file=%s"
               % (page_no, len(all_rows), len(matched), os.path.basename(out)))


if __name__ == "__main__":
    main()
