#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v8.1.0 报告设计系统锁（F91）——design tokens + 双主题 + 打印样式。

2026 前端实践吸纳：dark mode 标配（避纯黑/双主题实测）、design tokens、
accessibility-first（WCAG AA 4.5:1 机械自检）。单文件自包含不变：零外链、
零外部字体、切换器纯内联 JS。锁面：令牌在位/对比度两主题全对过闸/切换器
无障碍属性/打印块/自包含/XSS 转义回归/层预算/md 报告不受染。"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402

def _r(i, title, verdict, **kw):
    base = {"index": i, "title": title, "verdict": verdict, "note": "",
            "http_status": None, "needs_human_check": False, "checks": {},
            "tier": kw.pop("tier", "")}
    base.update(kw)
    return base


_RESULTS = [
    _r(1, "Paper A", "verified", doi="10.1/a", tier="journal",
       checks={"doi": {"ran": 1, "matched": 1}}),
    _r(2, "Paper B", "unreachable", url="https://x.example"),
    _r(3, "Paper C", "invalid"),
]


def _lum(hexc):
    if not hexc.startswith("#"):
        hexc = "#" + hexc
    r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def _ratio(a, b):
    la, lb = _lum(a), _lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def _tokens(block):
    return dict(re.findall(
        r"(--ch-(?:fg|meta|bg|card|ok|part|unreach|bad|unk)):#([0-9a-f]{6})", block))


class F91_Tokens(unittest.TestCase):
    def setUp(self):
        self.html = vr.render_html(_RESULTS, True)

    def test_light_and_dark_tokens_present(self):
        self.assertIn(":root{", self.html)
        self.assertIn("--ch-bg", self.html)
        self.assertIn("prefers-color-scheme: dark", self.html)
        self.assertIn('html[data-theme="dark"]', self.html)
        self.assertIn('html[data-theme="light"]', self.html)
        self.assertIn("color-scheme", self.html)

    def test_dark_bg_not_pure_black(self):
        dark = _tokens(self.html[self.html.index('html[data-theme="dark"]{'):
                                 self.html.index('html[data-theme="light"]')])
        self.assertNotEqual(dark["--ch-bg"].lower(), "000000",
                            "2026 实践：暗色底禁纯黑")
        self.assertEqual(dark["--ch-bg"].lower(), "12141a")

    def test_body_uses_tokens_not_hex(self):
        self.assertIn("color:var(--ch-fg);background:var(--ch-bg)", self.html)
        head = self.html.split("</head>")[0]
        self.assertNotIn("background:#fbfaf7", head)
        self.assertIn("background:var(--ch-bg)", head)
        self.assertIn("border:1px solid var(--ch-border)", head)


class F91_WCAG(unittest.TestCase):
    """机械对比度闸：正文/元信息/五态判定色 × 底色，两主题全对 ≥4.5:1。"""

    def test_contrast_both_themes(self):
        html = vr.render_html(_RESULTS, True)
        light = _tokens(html[html.index(":root{"):
                             html.index("@media (prefers-color-scheme: dark)")])
        dark = _tokens(html[html.index('html[data-theme="dark"]{'):
                             html.index('html[data-theme="light"]')])
        pairs = [("fg", "bg"), ("meta", "bg"), ("ok", "card"), ("part", "card"),
                 ("unreach", "card"), ("bad", "card"), ("unk", "card")]
        fails = []
        for name, tk in (("light", light), ("dark", dark)):
            for a, b in pairs:
                r = _ratio(tk["--ch-" + a], tk["--ch-" + b])
                if r < 4.5:
                    fails.append(f"{name} {a}/{b}={r:.2f}")
        self.assertEqual(fails, [], "WCAG AA 不足 4.5:1: %s" % fails)

    @staticmethod
    def _spec(sel):
        """CSS 特异性 (a,b,c)（本文件选择器词表内：id/类-属性-伪类/元素；
        :not 本体计 b，其参数逐项计入）。"""
        a = sel.count("#")
        b = len(re.findall(r"\[[^\]]*\]", sel)) + len(
            re.findall(r"(?<!:):(?!:)[a-zA-Z-]+", sel))
        c = len(re.findall(r"(?:^|[^\w-])([a-zA-Z]+)(?=[^\w-]|$)",
                           re.sub(r"\[[^\]]*\]|:[a-zA-Z-]+(?:\([^)]*\))?", "", sel)))
        return (a, b, c)

    def test_print_block_cascade_gate(self):
        # 审计必修③：打印段必须锁「级联结果」而非「声明存在」——
        # 暗色 media 块选择器 :root:not([data-theme=light]) 特异性 (0,3,0)，
        # 打印段若压不过它，OS 暗色用户打印=浅墨 1.23:1 不可读（CDP 实锤）
        html = vr.render_html(_RESULTS, True)
        self.assertIn("@media print", html)
        self.assertIn("page-break-inside:avoid", html)
        pr = html[html.index("@media print"):]
        self.assertIn(".ch-theme-toggle{display:none!important", pr)
        style_end = pr.index("</style>")
        pr_css = pr[:style_end]
        # ①同特异选择器参战（源序取胜）
        self.assertIn(':root:not([data-theme="light"])', pr_css)
        # ②--ch-link 打印覆盖（暗色链接 #8ab8ff 上白纸 2.02:1）
        self.assertIn("--ch-link:#0b5394", pr_css)
        # ③机械特异性对账：打印段令牌选择器 max ≥ 全部暗色令牌选择器 max
        def max_spec(block):
            best = (0, 0, 0)
            for sel in re.findall(r"([^{}]+)\{", block):
                if "--ch-" not in block[block.index(sel) + len(sel):
                                          block.index(sel) + len(sel) + 400]:
                    continue
                for part in sel.split(","):
                    s = self._spec(part.strip())
                    if s > best:
                        best = s
            return best
        dark_zones = html[html.index("prefers-color-scheme: dark"):
                          html.index("@media print")]
        self.assertGreaterEqual(max_spec(pr_css), max_spec(dark_zones),
                                "打印段令牌特异性压不过暗色块——级联失效")
        # ④判定色用浅色值（暗色值白纸上过浅）
        self.assertIn("--ch-ok:#155d33", pr_css)


class F91_Toggle(unittest.TestCase):
    def setUp(self):
        self.html = vr.render_html(_RESULTS, True)

    def test_toggle_markup_and_a11y(self):
        self.assertIn('id="chThemeToggle"', self.html)
        self.assertIn('aria-pressed="false"', self.html)
        self.assertIn('type="button"', self.html)

    def test_toggle_js_behavior(self):
        self.assertIn("localStorage", self.html)
        self.assertIn("prefers-color-scheme: dark", self.html)
        self.assertIn('setAttribute("data-theme"', self.html)
        self.assertIn('setAttribute("aria-pressed"', self.html)

    def test_self_contained(self):
        self.assertNotIn("<link ", self.html)
        self.assertNotIn("script src", self.html)
        self.assertNotIn("@import", self.html)
        style = self.html[self.html.index("<style>"):self.html.index("</style>")]
        self.assertNotIn("https://", style)
        m = re.search(r"<script>(.*?)</script>", self.html, re.S)
        self.assertIsNotNone(m)
        self.assertNotIn("http", m.group(1))


class F91_Regression(unittest.TestCase):
    def test_xss_escape_unchanged(self):
        results = [{"index": 1, "title": '<script>alert(1)</script>"x',
                    "verdict": "verified", "doi": "10.1/a", "tier": "journal"}]
        html = vr.render_html(results, True)
        self.assertNotIn("<script>alert(1)", html)  # 主题 JS 的 <script> 除外
        self.assertIn("&lt;script&gt;", html)

    def test_bluf_machine_comment_kept(self):
        html = vr.render_html(_RESULTS, True)
        self.assertIn("cite-holmes BLUF machine-readable", html)

    def test_layer_budget(self):
        size = os.path.getsize(os.path.join(SK, "scripts", "ch_reports.py"))
        self.assertLess(size, 122_894, f"ch_reports {size}B 超静态阅读线")

    def test_dual_copy_identical(self):
        import hashlib
        a = hashlib.sha256(open(os.path.join(SK, "scripts", "ch_reports.py"),
                                "rb").read()).hexdigest()
        b = hashlib.sha256(open(os.path.join(SK, "mcp", "ch_reports.py"),
                                "rb").read()).hexdigest()
        self.assertEqual(a, b)

    def test_md_report_not_touched(self):
        md = vr.render_md(_RESULTS, True)
        self.assertIn("verified", md)
        self.assertNotIn("--ch-bg", md)  # 设计系统只进 HTML，md 保持原样

    def test_html_verdict_classes_survive(self):
        html = vr.render_html(_RESULTS, True)
        for cls in ("v-ok", "v-part", "v-unreach", "v-bad", "v-unk"):
            self.assertIn(f".{cls}{{color:var(", html)


class TestVersion(unittest.TestCase):
    def test_version_bumped(self):
        self.assertEqual(vr.VERSION, "10.2.0")
        self.assertIn("version: 10.2.0",
                      open(os.path.join(HERE, "..", "SKILL.md"), encoding="utf-8").read())




if __name__ == "__main__":
    unittest.main(verbosity=2)
