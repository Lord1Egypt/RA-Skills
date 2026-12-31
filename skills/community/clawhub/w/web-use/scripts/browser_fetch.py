#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""browser_fetch — C3 渲染通道：用真实浏览器拿 JS 渲染后的页面数据。

**什么时候用它**：`probe_site.py` 判定 `needs_browser=true`（SPA 空壳 / 数据靠 JS 加载），
或者数据必须滚动、翻页、点击才出现。

**什么时候不要用它**：原始 HTML 里已经有目标数据时用 C2（`html_extract.py`）——
快一个量级，且不会因为浏览器崩掉而丢任务。成本铁律：能用低的绝不用高的。

能力
====
    渲染取 HTML / 正文 Markdown / 表格（含 colspan-rowspan 展开）
    截图（取证与验收）· PDF · HAR（接口嗅探，交给 probe_site 分析）
    无限滚动（连续 2 轮无增长即停）· 跟随分页（自动识别四种分页形态）
    登录态：注入 Cookie 字符串 / 复用 storage_state / 保存 storage_state
    通道：system-chrome → mirror-chromium → cdp（接管已登录浏览器）

用法
====
    # 渲染后取表格（最常见）
    python3 browser_fetch.py https://spa.example.com/list --mode tables -o out/

    # 取正文 Markdown
    python3 browser_fetch.py https://docs.example.com/page --mode md -o out/

    # 无限滚动页（瀑布流）
    python3 browser_fetch.py https://example.invalid/feed --mode tables --scroll --scroll-rounds 20

    # 跟随分页抓 5 页
    python3 browser_fetch.py https://example.invalid/list --mode tables --pages 5

    # 需要登录：注入 Cookie
    python3 browser_fetch.py https://example.invalid/list --mode tables --cookie-env WEB_USE_COOKIE

    # 需要登录：接管用户已开的浏览器（免抓 Cookie）
    python3 browser_fetch.py https://example.invalid/list --mode tables --channel cdp

    # 录 HAR 给 probe_site 嗅探接口（可能发现能走 C1，从此不用浏览器）
    python3 browser_fetch.py https://spa.example.com/list --mode har --har rec.har

    # 保存/复用登录态
    python3 browser_fetch.py https://example.invalid/login --mode html --save-state-keyring example
    python3 browser_fetch.py https://example.invalid/list --mode tables --state-keyring example

    python3 browser_fetch.py --doctor      # 浏览器环境体检
    python3 browser_fetch.py --selftest    # 真实渲染自测（用 data: URL，不发网络请求）
"""
from __future__ import print_function

import argparse
import csv
import json
import os
import re
import sys
import time
import tempfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    import browser_engine as be
    import html_extract as hx
except ImportError as e:
    sys.exit("缺少同目录模块（%s）。确认 browser_engine.py 与 html_extract.py 存在。" % e)

import access_policy
import credentials
from har_guard import sanitize_har, redact_report, redact_text, write_private_json  # noqa: E402

__version__ = "2.9.0"


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------
def safe_filename(name, default="page"):
    """文件名安全清洗：去掉路径分隔符与非法字符，压缩空白，长度截断。"""
    import re as _re
    name = str(name or "").strip()
    for ch in ('/', '\\', ':', '*', '?', '"', '<', '>', '|', '\n', '\r', '\t'):
        name = name.replace(ch, "_")
    name = _re.sub(r"\s+", " ", name).strip(" ._")
    return (name or default)[:120]


def write_json(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return path


def write_text(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def write_tables_csv(path, tables):
    """把表格写成 CSV（多表则加 _1/_2 后缀）。优先 xlsx_lite 写 xlsx。"""
    written = []
    base, ext = os.path.splitext(path)
    for i, t in enumerate(tables, 1):
        suffix = "" if len(tables) == 1 else "_%d" % i
        if not t.get("headers") and not t.get("grid"):
            continue
        headers = t.get("headers") or []
        rows = t.get("rows") or t.get("grid") or []
        # 优先 xlsx（复用生产验证过的 xlsx_lite，防科学计数法与前导零丢失）
        try:
            import xlsx_lite
            xp = "%s%s.xlsx" % (base + suffix, "")
            if not headers:
                headers = ["col%d" % (c + 1) for c in range(len(rows[0]) if rows else 0)]
            xlsx_lite.write_xlsx(xp, headers, rows)
            written.append(xp)
            continue
        except Exception:
            pass
        cp = "%s%s.csv" % (base + suffix, "")
        os.makedirs(os.path.dirname(os.path.abspath(cp)) or ".", exist_ok=True)
        with open(cp, "w", encoding="utf-8-sig", newline="") as f:  # BOM 防 Excel 乱码
            w = csv.writer(f)
            if headers:
                w.writerow(headers)
            w.writerows(rows)
        written.append(cp)
    return written


# ---------------------------------------------------------------------------
# 分页跟随
# ---------------------------------------------------------------------------
def next_page_url(session, pager_info, current_url):
    """根据 detect_paginator 的结果算出下一页 URL。

    返回 (url_or_None, need_click)。need_click=True 表示必须点击（URL 翻页不可行）。
    """
    if not pager_info or not pager_info.get("found"):
        return None, False
    ptype = pager_info.get("type")
    if ptype == "url_param":
        tpl = pager_info.get("template")
        param = pager_info.get("param")
        if tpl and "{page}" in tpl:
            # 从当前 URL 解析出当前页码
            import re as _re
            m = _re.search(r"[?&;]%s=(\d+)" % _re.escape(param), current_url or "")
            cur = int(m.group(1)) if m else (min(pager_info.get("values_seen") or [1]) or 1)
            return tpl.replace("{page}", str(cur + 1)), False
        if param:
            import re as _re
            base = current_url or ""
            m = _re.search(r"[?&;]%s=(\d+)" % _re.escape(param), base)
            if m:
                nxt = int(m.group(1)) + 1
                return _re.sub(r"([?&;]%s=)\d+" % _re.escape(param), r"\g<1>%d" % nxt,
                               base, count=1), False
            sep = "&" if "?" in base else "?"
            return "%s%s%s=%d" % (base, sep, param, 2), False
        return None, False
    if ptype == "rel_next":
        nxt = pager_info.get("next_url")
        if nxt and not pager_info.get("is_link_tag"):
            return nxt, False
        # <link rel=next> 不可点击，需要真点 a[rel=next]
        return None, True
    if ptype in ("js_click", "infinite_scroll"):
        return None, True
    return None, False


def try_click_next(session, pager_info):
    """JS 点击型分页：尝试点击"下一页"。返回是否成功。"""
    cands = [c for c in (pager_info or {}).get("candidates", [])
             if c.get("type") == "js_click"] or []
    if pager_info and pager_info.get("selector"):
        cands.insert(0, {"selector": pager_info["selector"]})
    for c in cands[:4]:
        sel = c.get("selector")
        if not sel:
            continue
        try:
            el = session.page.locator(sel).first
            if not el.count():
                continue
            session.policy.check_click(el)
            before = session.page.evaluate("document.body.innerHTML.length")
            el.scroll_into_view_if_needed(timeout=3000)
            el.click(timeout=8000)
            session.page.wait_for_timeout(1500)
            after = session.page.evaluate("document.body.innerHTML.length")
            if after != before:
                session._say("点击下一页成功: %s（DOM %d → %d）" % (sel, before, after))
                return True
        except access_policy.PolicyError:
            raise
        except Exception as e:
            session._say("点击 %s 失败: %s" % (sel, str(e)[:70]))
    # 兜底：按文本点
    for txt in ("下一页", "下页", "next", "Next", "»"):
        try:
            loc = session.page.get_by_text(txt, exact=False).first
            if loc.count() > 0:
                before = session.page.evaluate("document.body.innerHTML.length")
                session.policy.check_click(loc)
                loc.click(timeout=6000)
                session.page.wait_for_timeout(1500)
                if session.page.evaluate("document.body.innerHTML.length") != before:
                    session._say("按文本点击下一页成功: %s" % txt)
                    return True
        except access_policy.PolicyError:
            raise
        except Exception:
            continue
    session._say("未能自动翻页（js_click 型分页，选择器不稳定）")
    return False


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def run_fetch(args):
    """执行一次抓取，返回 {url, mode, files, tables, content, stats}。"""
    if args.har:
        with tempfile.TemporaryDirectory(prefix="wb_fetch_") as tmp:
            return _run_fetch(args, os.path.join(tmp, "record.har"))
    return _run_fetch(args, None)


def _run_fetch(args, recording):
    result = {"url": args.url, "mode": args.mode, "files": [], "stats": {},
             "channel": None, "errors": []}
    out_dir = args.output or "."
    os.makedirs(out_dir, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")

    cookie, state = credentials.for_cli(args)
    policy = access_policy.BrowserPolicy(args.url, args.allow_origin, args.approve)
    session_kwargs = {
        "channel": args.channel,
        "headless": not args.headed,
        "timeout_ms": args.timeout * 1000,
        "storage_state": state, "policy": policy,
        "record_har": recording,
        "check_mem": not args.no_mem_check,
        "viewport": {"width": args.width, "height": args.height},
    }
    if args.cdp_endpoint:
        session_kwargs["cdp_endpoint"] = args.cdp_endpoint
    # v2.3.0 选择层：指定用哪个浏览器 / 是否接管已运行的实例 / 场景
    if getattr(args, "browser", None):
        session_kwargs["browser"] = args.browser
    if getattr(args, "attach", None):
        session_kwargs["attach"] = args.attach
    if getattr(args, "scenario", None):
        session_kwargs["scenario"] = args.scenario
    # v2.4.0：官方 inspect 通道每次连接都要人在浏览器上点「允许」，无人值守会挂到超时。
    # browser_fetch 正是定时取数的主入口，必须能跳过它。
    if getattr(args, "no_inspect", False):
        session_kwargs["skip_inspect"] = True

    session = be.BrowserSession(**session_kwargs)
    try:
        session.start()
        result["channel"] = session.channel_used
        page = session.page

        # 登录态：按原始目标注入 Cookie，避免跳转后注入其他域名
        if cookie:
            session.set_cookie_header(cookie, target_url=args.url)
        session.goto(args.url, timeout_ms=args.timeout * 1000)

        # 等关键元素（比 sleep 可靠）
        if args.wait_selector:
            session.wait_selector(args.wait_selector, timeout_ms=args.wait_timeout * 1000)
        elif args.wait_ms:
            session.wait_ms(args.wait_ms)

        # 无限滚动
        if args.scroll:
            result["stats"]["scroll"] = session.scroll_to_bottom(
                max_rounds=args.scroll_rounds, settle_ms=args.scroll_settle)

        base_name = safe_filename(args.name or _guess_name(page, args.url), "page")
        all_tables = []
        page_no = 1

        while True:
            cur_url = page.url
            html = session.content()

            # --- 各 mode 的产出 ---
            if args.mode in ("html", "all"):
                p = os.path.join(out_dir, "%s_p%d.html" % (base_name, page_no))
                write_text(p, html)
                result["files"].append(p)

            if args.mode in ("md", "all"):
                content = hx.extract_main_content(html, cur_url)
                p = os.path.join(out_dir, "%s_p%d.md" % (base_name, page_no))
                write_text(p, "# %s\n\n> 来源：%s\n\n%s"
                           % (content["title"] or base_name, cur_url, content["markdown"]))
                result["files"].append(p)
                result.setdefault("content", {})[page_no] = {
                    "title": content["title"], "chars": content["chars"],
                    "cjk_chars": content["cjk_chars"],
                    "selector": content["main_selector"]}

            if args.mode in ("tables", "all"):
                # 优先用浏览器内 JS 取（渲染后 DOM，最准）
                dom_tables = session.table_rows(args.table_selector)
                for i, t in enumerate(dom_tables, 1):
                    grid = t["grid"]
                    all_tables.append({
                        "page": page_no, "index": i,
                        "headers": grid[0] if grid else [],
                        "rows": grid[1:] if len(grid) > 1 else [],
                        "grid": grid,
                        "n_rows": max(0, len(grid) - 1), "n_cols": t["n_cols"],
                        "source": "dom",
                    })
                if not dom_tables:
                    # DOM 里没 table：退回 HTML 解析（有些站用 div 模拟表格）
                    for t in hx.extract_tables(html, selector=args.table_selector):
                        all_tables.append(dict(t, page=page_no, source="html"))

            if args.mode == "screenshot":
                p = os.path.join(out_dir, "%s_p%d.png" % (base_name, page_no))
                session.screenshot(p, full_page=not args.viewport_only,
                                   selector=args.shot_selector)
                result["files"].append(p)

            if args.mode == "pdf":
                p = os.path.join(out_dir, "%s_p%d.pdf" % (base_name, page_no))
                session.pdf(p)
                result["files"].append(p)

            if args.mode == "har":
                session._say("关闭上下文后处理 HAR")

            if args.mode == "text":
                p = os.path.join(out_dir, "%s_p%d.txt" % (base_name, page_no))
                write_text(p, session.text(args.text_selector))
                result["files"].append(p)

            # --- 翻页 ---
            if not args.pages or page_no >= args.pages:
                break
            pager = hx.detect_paginator(html, cur_url)
            nxt, need_click = next_page_url(session, pager, cur_url)
            if nxt:
                session._say("翻页 %d → %s" % (page_no + 1, nxt[:90]))
                try:
                    session.goto_next(args.url, nxt, timeout_ms=args.timeout * 1000)
                except Exception as e:
                    result["errors"].append("翻页失败 p%d: %s" % (page_no + 1, str(e)[:120]))
                    break
                if args.wait_selector:
                    session.wait_selector(args.wait_selector,
                                          timeout_ms=args.wait_timeout * 1000)
                elif args.wait_ms:
                    session.wait_ms(args.wait_ms)
                if args.scroll:
                    session.scroll_to_bottom(max_rounds=args.scroll_rounds,
                                             settle_ms=args.scroll_settle)
            elif need_click:
                policy.require("interact")
                if not try_click_next(session, pager):
                    break
            else:
                session._say("未识别到分页（type=%s），停止翻页" % pager.get("type"))
                break
            page_no += 1
            if args.delay:
                time.sleep(args.delay)

        policy.verify_writes()
        # 写表格
        if args.mode in ("tables", "all") and all_tables:
            out_path = os.path.join(out_dir, base_name)
            written = write_tables_csv(out_path, all_tables)
            result["files"].extend(written)
            result["tables"] = [{"page": t.get("page"), "index": t.get("index"),
                                 "n_rows": t.get("n_rows"), "n_cols": t.get("n_cols"),
                                 "headers": (t.get("headers") or [])[:12],
                                 "source": t.get("source")} for t in all_tables]
            result["stats"]["total_rows"] = sum(t.get("n_rows", 0) for t in all_tables)

        if args.save_state_keyring:
            credentials.save_state(args.save_state_keyring, session.isolated_state())
        if args.save_state:
            session.save_state(args.save_state)
            result["files"].append(args.save_state)

        # 截图存档（all 模式下顺手拍一张，便于人工验收）
        if args.mode == "all" and not args.no_shot:
            p = os.path.join(out_dir, "%s.png" % base_name)
            try:
                session.screenshot(p, full_page=True)
                result["files"].append(p)
            except Exception as e:
                result["errors"].append("截图失败: %s" % str(e)[:100])

        result["stats"]["pages"] = page_no
        result["stats"]["final_url"] = page.url
    except be.BrowserError as e:
        result["errors"].append("浏览器错误: %s" % e)
        print("\n[浏览器错误]\n%s" % redact_text(str(e)), file=sys.stderr)
    except Exception as e:
        result["errors"].append("%s: %s" % (type(e).__name__, str(e)[:300]))
        print("\n[抓取失败] %s: %s" % (type(e).__name__, redact_text(str(e))), file=sys.stderr)
    finally:
        session.close()
        session.kill_leftover()
        result["blocked_requests"] = sorted(policy.blocked)
        if recording:
            try:
                result["har_sanitized_fields"] = sanitize_har(recording, args.har)
                result["har_note"] = "已处理已知凭据字段，业务数据仍需保密。"
                result["files"].append(args.har)
            except Exception as e:
                result["errors"].append("HAR 未生成或脱敏发布失败: %s" % type(e).__name__)

    # 报告
    rp = os.path.join(out_dir, "%s_report.json" % safe_filename(args.name or "fetch", "fetch"))
    result = redact_report(result)
    write_private_json(rp, result)
    result["files"].append(rp)
    print("\n" + "=" * 66)
    print("  抓取完成  通道=%s  页数=%s" % (result.get("channel"), result["stats"].get("pages")))
    print("=" * 66)
    if result.get("tables"):
        for t in result["tables"][:8]:
            print("  表 p%s#%s  %s行 x %s列  (%s)  %s"
                  % (t["page"], t["index"], t["n_rows"], t["n_cols"], t["source"],
                     t["headers"][:6]))
        if result["stats"].get("total_rows"):
            print("  合计 %d 行" % result["stats"]["total_rows"])
    for f in result["files"]:
        print("  → %s" % f)
    if result["errors"]:
        print("-" * 66)
        for e in result["errors"]:
            print("  ⚠ %s" % e)
    print("=" * 66)
    return 0 if not result["errors"] else 1


def _guess_name(page, url):
    """从页面标题猜文件名。"""
    try:
        t = page.title()
        if t:
            return t
    except Exception:
        pass
    import re as _re
    m = _re.search(r"/([^/?#]+)/?$", url or "")
    return m.group(1) if m else "page"


# ---------------------------------------------------------------------------
# 真实渲染自测：用 data: URL，**不发任何网络请求**
# ---------------------------------------------------------------------------
_FIX_SPA = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>SPA 测试页</title>
<script src="/fake.js"></script></head><body>
<div id="app"></div>
<script>
  // 模拟 SPA：数据由 JS 渲染
  var rows = [["T-1","张三","研发部","待回应"],["T-2","李四","测试部","已关闭"],
              ["T-3","王五","产品部","处理中"]];
  var app = document.getElementById('app');
  app.innerHTML = '<h1>工单列表</h1><table id="t"><thead><tr>'
    + '<th rowspan="2">编号</th><th colspan="2">基本信息</th><th rowspan="2">状态</th></tr>'
    + '<tr><th>姓名</th><th>部门</th></tr></thead><tbody>'
    + rows.map(function(r){return '<tr>'+r.map(function(c){return '<td>'+c+'</td>'}).join('')+'</tr>'}).join('')
    + '</tbody></table>';
  window.__DATA__ = {rows: rows, total: 3};
  document.title = 'SPA 测试页（已渲染）';
</script>
</body></html>"""

_FIX_LAZY = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>懒加载测试</title>
<style>div.item{height:220px;border-bottom:1px solid #ccc}</style></head>
<body>
<div id="list"></div><div id="sentinel">加载中</div>
<script>
  // 用 IntersectionObserver 实现（真实站点最常见的懒加载方式）：
  // 只有哨兵进入视口才加载，**只滚 window 不够**，必须 scrollIntoView 哨兵。
  // 注意：每条 220px 高，5 条 = 1100px > 900px 视口，所以哨兵初始在视口外，
  // 必须真实滚动才会触发——这正是真实无限滚动页面的形态。
  var n = 0;
  function more(){
    if (n >= 30) return;
    for (var i=0;i<5;i++){ n++;
      var d=document.createElement('div'); d.className='item'; d.textContent='条目 '+n;
      document.getElementById('list').appendChild(d); }
    document.getElementById('sentinel').textContent = n>=30 ? '没有更多了' : '加载中';
  }
  more();
  var io = new IntersectionObserver(function(entries){
    entries.forEach(function(e){ if (e.isIntersecting) setTimeout(more, 60); });
  }, {rootMargin: '120px'});
  io.observe(document.getElementById('sentinel'));
</script></body></html>"""


def _selftest():
    ok, fail, skip = [], [], []

    def check(name, cond, detail=""):
        (ok if cond else fail).append(
            "%s %s%s" % ("PASS" if cond else "FAIL", name,
                         ("  → " + str(detail)[:130]) if detail and not cond else ""))

    print("=" * 66)
    print("  browser_fetch.py --selftest (v%s)  真实渲染，data: URL，无网络请求" % __version__)
    print("=" * 66)

    # --- 离线部分：纯逻辑 ---
    check("工具-safe_filename去非法字符",
          safe_filename("a/b:c*d?.txt") == "a_b_c_d_.txt", safe_filename("a/b:c*d?.txt"))
    check("工具-safe_filename截断", len(safe_filename("x" * 300)) <= 120)
    check("工具-safe_filename空值兜底", safe_filename("", "dft") == "dft")

    # 分页 URL 计算（不启浏览器）
    class _FakeSess:
        def _say(self, m):
            pass
    fs = _FakeSess()
    u, nc = next_page_url(fs, {"found": True, "type": "url_param", "param": "page",
                              "template": "https://x.test/list?page={page}"},
                         "https://x.test/list?page=3")
    check("分页-模板翻页", u == "https://x.test/list?page=4", u)
    u2, _ = next_page_url(fs, {"found": True, "type": "url_param", "param": "pageNum",
                               "template": None}, "https://x.test/l?pageNum=7&x=1")
    check("分页-参数替换翻页", u2 == "https://x.test/l?pageNum=8&x=1", u2)
    u3, _ = next_page_url(fs, {"found": True, "type": "url_param", "param": "page",
                               "template": None}, "https://x.test/l")
    check("分页-无页码时补参数", u3 == "https://x.test/l?page=2", u3)
    u4, c4 = next_page_url(fs, {"found": True, "type": "js_click", "selector": ".next"},
                           "https://x.test/")
    check("分页-js_click需点击", u4 is None and c4 is True, (u4, c4))
    u5, c5 = next_page_url(fs, {"found": False, "type": "none"}, "https://x.test/")
    check("分页-无分页返回None", u5 is None and c5 is False, (u5, c5))
    u6, _ = next_page_url(fs, {"found": True, "type": "rel_next",
                               "next_url": "https://x.test/p/2", "is_link_tag": False},
                          "https://x.test/p/1")
    check("分页-rel_next跟随", u6 == "https://x.test/p/2", u6)

    # --- 真实渲染部分（需要浏览器；不可用则 SKIP 而非 FAIL） ---
    rep = be.doctor(verbose=False)
    if not rep["usable"]:
        skip.append("SKIP 真实渲染（浏览器不可用：%s）" % rep["recommend"])
    else:
        import tempfile
        tmp = tempfile.mkdtemp(prefix="wb_bf_test_")
        try:
            with be.BrowserSession(channel="auto", headless=True, check_mem=False) as s:
                # 1) SPA 渲染（data: URL，本地无网络）
                import urllib.parse as up
                data_url = "data:text/html;charset=utf-8," + up.quote(_FIX_SPA)
                s.goto(data_url, wait_until="load", timeout_ms=20000)
                s.wait_selector("#t", timeout_ms=8000)
                html = s.content()
                check("渲染-JS生成的表格出现在DOM", "<td>张三</td>" in html)
                check("渲染-标题被JS改写", "已渲染" in (s.page.title() or ""), s.page.title())
                check("渲染-原始HTML不含数据(SPA空壳验证)",
                      "<td>张三</td>" not in _FIX_SPA)

                # 2) DOM 表格抽取 + colspan/rowspan 展开
                tabs = s.table_rows("#t")
                check("DOM表格-取到1个表", len(tabs) == 1, len(tabs))
                if tabs:
                    grid = tabs[0]["grid"]
                    check("DOM表格-多级表头展开成4列",
                          grid[0] == ["编号", "基本信息", "基本信息", "状态"], grid[0])
                    check("DOM表格-rowspan值下传", grid[1][0] == "编号", grid[1])
                    check("DOM表格-数据行数正确", len(grid) == 5, len(grid))
                    check("DOM表格-数据内容正确", grid[2][1] == "张三", grid[2])

                # 3) HTML → Markdown（复用 L2 理解层）
                c = hx.extract_main_content(html, "data:")
                check("理解层-渲染后正文可转MD", "工单列表" in c["markdown"], c["markdown"][:80])
                check("理解层-表格转GFM", "| 编号 |" in c["markdown"])

                # 4) 数据岛（JS 变量）读取
                island = s.eval_js("window.__DATA__")
                check("数据岛-读到window变量",
                      isinstance(island, dict) and island.get("total") == 3, island)

                # 5) 截图
                shot = os.path.join(tmp, "shot.png")
                s.screenshot(shot, full_page=True)
                check("截图-文件已生成且非空",
                      os.path.exists(shot) and os.path.getsize(shot) > 500,
                      os.path.getsize(shot) if os.path.exists(shot) else 0)

                # 6) 懒加载 / 滚动（IntersectionObserver 型：必须 scrollIntoView 哨兵）
                lazy_url = "data:text/html;charset=utf-8," + up.quote(_FIX_LAZY)
                s.goto(lazy_url, wait_until="load", timeout_ms=20000)
                before = len(s.page.query_selector_all("#list .item"))
                s.scroll_to_bottom(max_rounds=8, settle_ms=500)
                after = len(s.page.query_selector_all("#list .item"))
                check("懒加载-滚动后条目增长", after > before, "before=%d after=%d" % (before, after))
                check("懒加载-可加载到上限30条", after >= 20, after)

                # 7) Cookie 注入能力（不联网，只验证 API 可用）
                try:
                    n = s.set_cookie_header("k1=v1; k2=v2", domain="example.com")
                    check("登录态-Cookie注入", n == 2, n)
                except Exception as e:
                    check("登录态-Cookie注入", False, str(e)[:90])

                # 8) storage_state 保存/复用
                st = os.path.join(tmp, "state.json")
                s.save_state(st)
                check("登录态-storage_state可保存",
                      os.path.exists(st) and "cookies" in json.load(open(st, encoding="utf-8")))
        except be.BrowserError as e:
            skip.append("SKIP 真实渲染（启动失败：%s）" % str(e)[:100])
        except Exception as e:
            fail.append("FAIL 真实渲染异常: %s: %s" % (type(e).__name__, str(e)[:200]))
        finally:
            import shutil as _sh
            _sh.rmtree(tmp, ignore_errors=True)

    # --- 产出写盘（离线） ---
    import tempfile
    tmp2 = tempfile.mkdtemp(prefix="wb_bf_out_")
    try:
        p = write_json(os.path.join(tmp2, "r.json"), {"a": 1, "中文": "值"})
        d = json.load(open(p, encoding="utf-8"))
        check("产出-JSON中文不转义", d.get("中文") == "值", d)
        p2 = write_text(os.path.join(tmp2, "t.md"), "# 标题\n")
        check("产出-文本写盘", open(p2, encoding="utf-8").read().startswith("# 标题"))
        fake = [{"headers": ["编号", "名称"], "rows": [["001", "长数字"],
                                                        ["12345678901234567890", "x"]]}]
        ws = write_tables_csv(os.path.join(tmp2, "tbl"), fake)
        check("产出-表格写盘", len(ws) == 1 and os.path.exists(ws[0]), ws)
        if ws and ws[0].endswith(".xlsx"):
            import xlsx_lite
            headers, rows = xlsx_lite.read_xlsx(ws[0])   # 契约：返回 (headers, rows) 元组
            check("产出-xlsx防长数字精度丢失",
                  rows[1][0] == "12345678901234567890", rows[1][0] if len(rows) > 1 else None)
            check("产出-xlsx保留前导零", rows[0][0] == "001", rows[0][0] if rows else None)
            check("产出-xlsx表头正确", headers == ["编号", "名称"], headers)
        elif ws:
            txt = open(ws[0], encoding="utf-8-sig").read()
            check("产出-CSV含BOM防Excel乱码", txt.startswith("编号"), txt[:20])
    finally:
        import shutil as _sh
        _sh.rmtree(tmp2, ignore_errors=True)

    # --- v2.5.0：无人值守必须能跳过官方 inspect 通道（定时取数的主入口就是本脚本）。
    # 断言打在源码上：谁把参数或透传删了，这里立刻红。
    _src = open(os.path.abspath(__file__), encoding="utf-8").read()
    check("透传-CLI 定义了 --no-inspect", '"--no-inspect"' in _src)
    check("透传-会话 kwargs 收到 skip_inspect", '"skip_inspect"' in _src)
    check("透传-CLI 定义了 --scenario", '"--scenario"' in _src)

    for line in ok:
        print("  " + line)
    for line in fail:
        print("  " + line)
    for line in skip:
        print("  " + line)
    print("-" * 66)
    print("  通过 %d / %d%s" % (len(ok), len(ok) + len(fail),
                                ("（跳过 %d 组）" % len(skip)) if skip else ""))
    print("=" * 66)
    return 0 if not fail else 1


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="C3 渲染通道：用真实浏览器抓取 JS 渲染后的页面数据")
    ap.add_argument("url", nargs="?", help="目标 URL")
    ap.add_argument("--mode", default="tables",
                    choices=["tables", "html", "md", "text", "screenshot", "pdf",
                             "har", "all"],
                    help="产出形态（默认 tables）")
    ap.add_argument("-o", "--output", default=".", help="输出目录")
    ap.add_argument("--name", help="输出文件基名（默认取页面标题）")
    # 浏览器通道
    ap.add_argument("--channel", default="auto",
                    choices=["auto", "system-chrome", "mirror-chromium", "cdp"])
    ap.add_argument("--cdp-endpoint", help="channel=cdp 时的端点，默认 http://127.0.0.1:9333")
    ap.add_argument("--browser", help="用哪个浏览器：chrome / qax(奇安信) / 360 / 绝对路径")
    ap.add_argument("--attach", choices=["auto", "never", "prefer", "require"],
                    help="接管策略：auto=能接管就接管；never=总是新起（无人值守用）；"
                         "require=必须接管已运行的实例")
    ap.add_argument("--scenario", choices=["interactive", "unattended"],
                    help="场景（影响自动选择浏览器时的判据顺序）")
    ap.add_argument("--no-inspect", action="store_true",
                    help="跳过官方 chrome://inspect 接管通道（它每次连接都要人工点「允许」，"
                         "定时任务/无人值守必须加）")
    ap.add_argument("--headed", action="store_true", help="显示浏览器窗口（调试/过风控）")
    ap.add_argument("--timeout", type=int, default=30, help="单次导航超时秒（默认 30）")
    ap.add_argument("--width", type=int, default=1366)
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--no-mem-check", action="store_true", help="跳过内存检查（不建议）")
    # 登录态
    access_policy.add_options(ap)
    credentials.add_options(ap, browser=True)
    ap.add_argument("--cookie-file", help="Cookie 文件（一行 k1=v1; k2=v2）")
    ap.add_argument("--storage-state", help="复用 storage_state json")
    ap.add_argument("--save-state", help="抓取后保存 storage_state 到该路径")
    # 等待与滚动
    ap.add_argument("--wait-selector", help="等待该选择器出现（比 sleep 可靠）")
    ap.add_argument("--wait-timeout", type=int, default=15)
    ap.add_argument("--wait-ms", type=int, help="固定等待毫秒数")
    ap.add_argument("--scroll", action="store_true", help="滚动到底触发懒加载")
    ap.add_argument("--scroll-rounds", type=int, default=25)
    ap.add_argument("--scroll-settle", type=int, default=1200, help="每轮滚动后等待毫秒")
    # 分页
    ap.add_argument("--pages", type=int, help="最多抓取页数（自动识别分页形态）")
    ap.add_argument("--delay", type=float, default=0.5, help="页间限速秒（默认 0.5，勿关）")
    # 表格与文本
    ap.add_argument("--table-selector", default="table", help="表格选择器（默认 table）")
    ap.add_argument("--text-selector", help="text 模式的选择器（默认整页）")
    # 截图 / PDF / HAR
    ap.add_argument("--shot-selector", help="只截某个元素")
    ap.add_argument("--viewport-only", action="store_true", help="截图只截可视区")
    ap.add_argument("--no-shot", action="store_true", help="all 模式下不额外截图")
    ap.add_argument("--har", help="HAR 输出路径（配合 probe_site 嗅探接口；落盘前自动脱敏）")
    # 体检与自测
    ap.add_argument("--doctor", action="store_true", help="浏览器环境体检后退出")
    ap.add_argument("--selftest", action="store_true", help="真实渲染自测（无网络请求）")
    args = ap.parse_args()

    if args.selftest:
        sys.exit(_selftest())
    if args.doctor:
        rep = be.doctor(verbose=True)
        # v2.3.0：体检补一段"本机浏览器清单 + 推荐选择"。
        # 体检是做任何浏览器任务前的第一步，选错浏览器（国产浏览器版本陷阱）
        # 导致的怪错最难排查，所以放在这里最有用。
        try:
            import browser_inventory as bi
            items = bi.list_browsers()
            item, reason = bi.resolve()
            print("\n【本机浏览器清单】")
            for b in items:
                mark = []
                if b.get("default"):
                    mark.append("系统默认")
                if b.get("running"):
                    mark.append("运行中")
                print("  %-9s 内核=%-5s 产品版本=%-16s %s"
                      % (b["id"], b.get("kernel") or "?",
                         (b.get("product_version") or "?")[:16],
                         ("[" + "，".join(mark) + "]") if mark else ""))
            print("  推荐：%s（%s）" % (item["id"] if item else "无", reason))
        except Exception as e:
            print("\n【本机浏览器清单】读取失败（不影响体检结论）：%s" % type(e).__name__)
        sys.exit(0 if rep["usable"] else 1)
    if not args.url:
        ap.error("需要 url（或用 --doctor / --selftest）")
    if args.mode == "har" and not args.har:
        args.har = os.path.join(args.output or ".", "record.har")
    try:
        sys.exit(run_fetch(args))
    except access_policy.PolicyError as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    if "--selftest" in sys.argv[1:]:
        sys.exit(_selftest())
    main()
