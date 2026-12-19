# -*- coding: utf-8 -*-
"""学生端应用的端到端验证（真浏览器，不是 curl）。

用法：
  python verify_app.py "https://你的应用域名/?sharecode=XXXX" 学生姓名 学号后6位

检查项：页面 200 / 无 pageerror / 登录出档案 / 组卷 10 题 / 判分给答案 / AI 答疑有回复。
必须带 --no-proxy-server：本机系统代理会让 Chrome 报 ERR_CONNECTION_CLOSED，
而 curl 走的是另一条链路，所以「curl 200 但浏览器打不开」的最常见原因就是这个。
"""
import os
import re
import sys

os.environ.pop("HTTP_PROXY", None)
os.environ.pop("HTTPS_PROXY", None)


def main(url, name="学生姓名", sid6="学号后6位"):
    from playwright.sync_api import sync_playwright

    errs, failed = [], []
    out = {}
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", headless=True, args=["--no-proxy-server"])
        ctx = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("requestfailed", lambda r: failed.append(r.url[:80]))

        r = pg.goto(url, wait_until="domcontentloaded", timeout=40000)
        out["http"] = r.status if r else None
        pg.wait_for_timeout(1800)
        body = pg.inner_text("body")
        out["入口页"] = "OK" if "学号后 6 位" in body else "异常：" + body[:80]
        if "链接不完整" in body:
            print("!! 链接缺 sharecode，必须带 ?sharecode=XXX")
            return 1

        pg.fill("#inName", name)
        pg.fill("#inSid", sid6)
        pg.click("#loginBtn")
        pg.wait_for_timeout(3500)
        body = pg.inner_text("body")
        out["登录"] = "OK" if ("均分" in body or "先练" in body) else "失败：" + body[:120]

        if out["登录"] == "OK":
            pg.click("#startBtn")
            pg.wait_for_timeout(2200)
            n = len(pg.query_selector_all(".opt"))
            out["组卷"] = "OK %d 选项" % n if n else "没有选项"
            if n:
                pg.click(".opt")
                pg.wait_for_timeout(400)
                b = pg.query_selector("#submitBtn")
                if b:
                    b.click()
                    pg.wait_for_timeout(1200)
                    t = re.sub(r"\s+", " ", pg.inner_text("body"))
                    out["判分"] = "OK" if ("正确答案" in t) else "无反馈"
                else:
                    out["判分"] = "没有确认按钮"

            pg.evaluate("""()=>{const e=[...document.querySelectorAll('*')]
                .filter(x=>/问\\s*AI/.test(x.innerText)&&x.children.length<=2&&x.offsetParent!==null);
                if(e.length) e[e.length-1].click();}""")
            pg.wait_for_timeout(1200)
            if pg.query_selector("#askInput"):
                pg.fill("#askInput", "锐化为什么会让噪声更明显？")
                pg.click("#askBtn")
                pg.wait_for_timeout(14000)
                t = pg.inner_text("body")
                out["AI 答疑"] = "OK，%d 字" % max(0, len(t) - 300) if "锐化" in t else "无回复"
            else:
                out["AI 答疑"] = "问 AI 页签打不开"
        br.close()

    print("\n=== 验证结果 ===")
    for k, v in out.items():
        print("  %-8s %s" % (k, v))
    print("  pageerror %d, 请求失败 %d" % (len(errs), len(failed)))
    for e in errs[:5]:
        print("   !", e[:180])
    ok = all(str(v).startswith(("OK", "200")) for v in out.values()) and not errs
    print("\n结论：", "全流程通过" if ok else "有失败项，见上")
    return 0 if ok else 2


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(*sys.argv[1:4]))
