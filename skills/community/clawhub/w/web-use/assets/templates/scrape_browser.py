#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""__PROJECT_NAME__ — C3/C4 通道：浏览器渲染后抓取（由 web-use skill 脚手架生成于 __GENERATED__）。

适用：数据靠 JS 渲染（SPA / 懒加载 / 点击翻页），原始 HTML 里拿不到。
底座是 lib/browser_engine.py（playwright 封装），已处理麒麟环境的全部坑：
  - 通道自动降级：系统 Chrome（首选，零下载）→ 镜像 Chromium
  - 启动参数：--no-sandbox --disable-gpu --disable-dev-shm-usage
  - 内存保护：可用内存 < 700MB 拒绝启动（防 OOM 卡死桌面）
  - 等待降级链：networkidle → load → domcontentloaded
  - 滚动到底触发懒加载（含 IntersectionObserver 型：scrollIntoView 哨兵）

流程：读 config.json → 启浏览器 → 注入 Cookie/storage_state → 等待关键元素
→ 滚动/翻页 → 浏览器内 JS 取渲染后表格 → 增量去重 → 写 xlsx。

用法：
    python3 scrape_browser.py --doctor           # 浏览器环境体检
    python3 scrape_browser.py --check            # 起浏览器验证能看到数据表
    python3 scrape_browser.py --limit 20         # 小样本试跑
    python3 scrape_browser.py                    # 全量导出
    python3 scrape_browser.py --state            # 增量：只导出未导出过的行
    python3 scrape_browser.py --channel cdp --cdp-endpoint http://127.0.0.1:9333
                                                 # 接管已登录浏览器（免抓 Cookie）

注意：
  - 浏览器任务**强制串行**，同一时间只跑一个实例（内存红线）。
  - 定时任务必须用 env_setup.sh 输出的 RECOMMENDED_PYTHON 绝对路径。
"""
import argparse
import json
import os
import sys
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "lib"))

import browser_engine as be       # noqa: E402  浏览器统一底座
import html_extract as hx         # noqa: E402  分页识别 / HTML 兜底解析
import credentials
import access_policy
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


def dom_tables(session, selector):
    """浏览器内 JS 取渲染后表格（colspan/rowspan 已展开）。

    返回 [(headers, rows), ...]；DOM 无 <table> 时退回 HTML 解析（div 模拟表格）。
    """
    out = []
    for t in session.table_rows(selector):
        grid = t["grid"]
        if len(grid) >= 2:
            out.append((grid[0], grid[1:]))
        elif grid:
            out.append((["col%d" % (i + 1) for i in range(len(grid[0]))], grid))
    if not out:
        for t in hx.extract_tables(session.content(), selector=selector):
            if t.get("rows"):
                out.append((t["headers"], t["rows"]))
    return out


def main():
    ap = argparse.ArgumentParser(description="__PROJECT_NAME__（C3/C4 浏览器渲染导出）")
    ap.add_argument("--config", default=CONFIG_PATH)
    ap.add_argument("--doctor", action="store_true", help="浏览器环境体检后退出")
    ap.add_argument("--check", action="store_true", help="起浏览器验证能看到数据表")
    ap.add_argument("--limit", type=int, help="最多收集行数（调试）")
    ap.add_argument("--pages", type=int, help="最多翻页数（默认 config.source.max_pages）")
    ap.add_argument("--state", action="store_true", help="增量模式：跳过已导出的行")
    ap.add_argument("--dry-run", action="store_true", help="只统计不写文件")
    ap.add_argument("-o", "--output", help="输出 xlsx（默认按 config.output 命名）")
    ap.add_argument("--channel", default=None,
                    help="auto / system-chrome / mirror-chromium / cdp（默认取 config）")
    ap.add_argument("--cdp-endpoint", default=None,
                    help="如 http://127.0.0.1:9333（接管已登录浏览器）")
    ap.add_argument("--browser", default=None,
                    help="用哪个浏览器：chrome / qax(奇安信) / 360 / 绝对路径（默认取 config）")
    ap.add_argument("--attach", default=None, choices=["auto", "never", "prefer", "require"],
                    help="接管策略（默认取 config；无人值守建议 never）")
    ap.add_argument("--scenario", default=None, choices=["interactive", "unattended"],
                    help="场景（默认取 config）")
    ap.add_argument("--no-inspect", action="store_true",
                    help="跳过官方 chrome://inspect 接管通道（它每次连接都要人工点「允许」，"
                         "定时任务/无人值守必须加）")
    ap.add_argument("--headed", action="store_true", help="显示浏览器窗口（调试）")
    ap.add_argument("--save-state", action="store_true",
                    help="把本次登录态存到 .storage_state.json 供下次复用")
    access_policy.add_options(ap)
    credentials.add_options(ap, browser=True)
    args = ap.parse_args()

    if args.doctor:
        rep = be.doctor()
        sys.exit(0 if rep.get("usable") else 1)

    cfg = load_config(args.config)
    syscfg, src = cfg.get("system", {}), cfg["source"]
    outcfg = cfg.get("output", {})
    bcfg = src.get("browser") or {}
    url = src["url"]
    selector = src.get("table_selector") or "table"
    id_col = src.get("id_column") or ""
    max_pages = args.pages or src.get("max_pages", 20)
    delay = max(0.8, src.get("delay", 0.8))          # 页间限速，浏览器抓取别低于 0.5s

    cookie, storage_state = credentials.for_cli(args, syscfg, BASE_DIR, bcfg)
    policy = access_policy.BrowserPolicy(url, args.allow_origin, args.approve)
    state_path = os.path.join(BASE_DIR, ".storage_state.json")
    if (args.save_state or args.save_state_keyring) and (args.dry_run or args.check):
        sys.exit("检查和试运行不能同时保存登录态")

    print("=" * 60)
    print("  %s | C3/C4 浏览器渲染 | %s" % (syscfg.get("name", "导出"),
                                            datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    print("=" * 60)

    session = be.BrowserSession(
        channel=args.channel or bcfg.get("channel", "auto"),
        cdp_endpoint=args.cdp_endpoint or bcfg.get("cdp_endpoint"),
        # v2.3.0 选择层：用哪个浏览器 + 要不要接管已运行的实例
        browser=args.browser or bcfg.get("browser") or None,
        attach=args.attach or bcfg.get("attach") or None,
        scenario=args.scenario or bcfg.get("scenario") or None,
        # v2.4.0：官方 inspect 通道要人工点「允许」，无人值守必挂。CLI --no-inspect
        # 或 config 里 source.browser.no_inspect=true 都能关掉它。
        skip_inspect=bool(args.no_inspect or bcfg.get("no_inspect")),
        headless=not args.headed,
        storage_state=storage_state, policy=policy,
        timeout_ms=bcfg.get("timeout", 30) * 1000,
        viewport={"width": bcfg.get("width", 1366), "height": bcfg.get("height", 900)},
        wait_until=bcfg.get("wait_until", "networkidle"),
    )
    ok = False
    try:
        session.start()
        print("[1] 浏览器就绪（通道 %s）" % session.channel_used)

        if cookie:
            # 按用户指定的目标注入，避免跟随跳转后误用其他域名。
            session.set_cookie_header(cookie, target_url=url)
        session.goto(url)

        ws = bcfg.get("wait_selector")
        if ws:
            session.wait_selector(ws, timeout_ms=bcfg.get("wait_timeout", 15) * 1000)
        elif bcfg.get("wait_ms"):
            session.wait_ms(bcfg["wait_ms"])

        if bcfg.get("scroll"):
            stats = session.scroll_to_bottom(
                max_rounds=bcfg.get("scroll_rounds", 25),
                settle_ms=bcfg.get("scroll_settle", 1200),
                sentinel_selector=bcfg.get("scroll_sentinel"))
            print("[2] 滚动加载: %s" % stats)

        # ---- 逐页收集 ----
        headers, rows = None, []
        page_no = 1
        seen_urls = set()
        while page_no <= max_pages:
            tbls = dom_tables(session, selector)
            if not tbls:
                print("[!] 第 %d 页未找到数据表（选择器 %r）" % (page_no, selector))
                if args.check:
                    session.screenshot(os.path.join(BASE_DIR, "_check_fail.png"))
                    print("    已截图 _check_fail.png 供排查")
                break
            h, r = tbls[0]
            if headers is None:
                headers = h
                print("[3] 表头: %s" % headers[:12])
            elif h != headers:
                if args.state:
                    sys.exit("分页表头发生变化，已停止增量导出，请核对唯一标识列")
                print("[!] 第 %d 页表头漂移（按首页表头对齐）" % page_no)
            w = len(headers)
            rows.extend((x + [""] * w)[:w] for x in r)
            print("    第 %d 页: %d 行（累计 %d）" % (page_no, len(r), len(rows)))
            if args.check:
                print("CHECK_OK: 看到数据表 %d 行 × %d 列" % (len(r), w))
                ok = True
                break
            if args.limit and len(rows) >= args.limit:
                rows = rows[:args.limit]
                break

            # 翻页：优先点击"下一页"（浏览器场景常见 js_click），否则 URL 参数
            cur = session.page.url
            if cur in seen_urls:
                break
            seen_urls.add(cur)
            nxt, need_click = None, False
            pager = hx.detect_paginator(session.content(), cur)
            if pager.get("found"):
                if pager.get("type") in ("js_click", "infinite_scroll"):
                    need_click = True
                elif pager.get("type") == "url_param" and pager.get("template"):
                    import re as _re
                    m = _re.search(r"[?&;]%s=(\d+)"
                                   % _re.escape(pager.get("param") or "page"), cur)
                    nxt = pager["template"].replace("{page}", str((int(m.group(1)) if m else 1) + 1))
                elif pager.get("type") == "rel_next" and pager.get("next_url"):
                    nxt = pager["next_url"]
            if nxt:
                session.goto_next(url, nxt)
            elif need_click or pager.get("found"):
                policy.require("interact")
                clicked = _click_next(session)
                if not clicked:
                    break
            else:
                break   # 无分页
            if ws:
                session.wait_selector(ws, timeout_ms=bcfg.get("wait_timeout", 15) * 1000)
            session.wait_ms(int(delay * 1000))
            page_no += 1

        policy.verify_writes()
        if args.save_state_keyring:
            credentials.save_state(args.save_state_keyring, session.isolated_state())
        if args.save_state:
            session.save_state(state_path)
    except (access_policy.PolicyError, credentials.CredentialError, be.BrowserError) as exc:
        sys.exit(str(exc))
    finally:
        session.close()
        session.kill_leftover()
        for reason in sorted(policy.blocked):
            print("拦截请求：" + reason, file=sys.stderr)

    if args.check:
        sys.exit(0 if ok else 1)
    if not headers or not rows:
        print("未取到数据。")
        return

    # ---- 去重 / 写出 ----
    state = ExportState(STATE_FILE) if args.state else None
    matched = rows
    id_index = None
    if state is not None:
        before = len(matched)
        matched, id_index = pending_rows(state, matched, headers, id_col)
        print("[4] 增量去重: 跳过 %d 行，剩余 %d 行" % (before - len(matched), len(matched)))

    if not matched:
        print("无新增数据，未生成文件。")
        return
    if args.dry_run:
        print("[dry-run] 样例首行: %s" % dict(zip(headers, matched[0])))
        return

    date_str = datetime.now().strftime("%Y%m%d")
    out = args.output or os.path.join(
        BASE_DIR, outcfg.get("file_template", "{name}_{date}.xlsx").format(
            name=syscfg.get("name", "export"), date=date_str))
    write_verified(out, headers, matched, outcfg.get("sheet_name", "Sheet1"),
                   state=state, id_index=id_index)
    print("[5] 已写出: %s（%d 行 × %d 列）" % (out, len(matched), len(headers)))

    snap = ColumnSnapshot(SNAPSHOT_FILE)
    key = syscfg.get("name", "default")
    drift = snap.detect(key, headers)
    print(snap.describe(key, drift))
    if not drift.changed:
        snap.update(key, headers)
    append_log(LOG_FILE, "pages=%d rows=%d file=%s" % (page_no, len(matched),
                                                        os.path.basename(out)))


def _click_next(session):
    """点击"下一页"。返回是否成功（复用 browser_fetch 的成熟实现思路）。"""
    for txt in ("下一页", "下页", "Next", "next", "»"):
        try:
            loc = session.page.get_by_text(txt, exact=False).first
            if loc.count() > 0:
                before = session.page.evaluate("document.body.innerHTML.length")
                session.policy.check_click(loc)
                loc.click(timeout=6000)
                session.page.wait_for_timeout(1500)
                if session.page.evaluate("document.body.innerHTML.length") != before:
                    return True
        except access_policy.PolicyError:
            raise
        except Exception:
            continue
    return False


if __name__ == "__main__":
    main()
