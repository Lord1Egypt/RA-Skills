# -*- coding: utf-8 -*-
"""test_v07700 — 0.77 motion 2.0:reveal / 滚动驱动 / VT 守卫 / reduced-motion。"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from engine import motion, render  # noqa: E402

DOC = os.path.join(ROOT, "engine", "examples", "nocturne.json")


class TestMotion(unittest.TestCase):
    def setUp(self):
        with open(DOC, encoding="utf-8") as f:
            self.html = render.render(json.load(f))

    def test_css_discipline(self):
        c = motion.MOTION_CSS
        self.assertIn("@supports (animation-timeline: view())", c)
        self.assertIn("prefers-reduced-motion", c)
        self.assertIn("animation:none!important", c)
        self.assertIn("--dur-slow:640ms", c)
        self.assertNotIn("infinite", c)

    def test_rendered_page_clean(self):
        self.assertEqual(motion.audit_motion(self.html), [])
        self.assertIn("data-reveal", self.html)
        self.assertIn("motion-ready", self.html)
        self.assertIn("startViewTransition", self.html)
        self.assertIn("openLb", self.html)
        self.assertRegex(self.html, r'<section id="[^"]+" data-reveal>')
        self.assertRegex(self.html, r'<header class="hero[^"]*" data-reveal>')

    def test_audit_catches_bad(self):
        self.assertTrue(any(x["rule"] == "no-reduce" for x in
                            motion.audit_motion("<div>hi</div>")))
        html = ("<style>@media (prefers-reduced-motion: reduce){.a{color:red}}"
                ".b{animation:spin 2s infinite}</style>")
        rules = {x["rule"] for x in motion.audit_motion(html)}
        self.assertIn("reduce-noop", rules)
        self.assertIn("infinite", rules)
        html2 = "<style>.x{animation-timeline:view()}</style>" \
                "@media (prefers-reduced-motion: reduce){*{animation:none}}"
        self.assertIn("unguarded-timeline",
                      {x["rule"] for x in motion.audit_motion(html2)})
        html3 = ("<style>@media (prefers-reduced-motion: reduce){*{animation:none}}"
                 ".z{transition:opacity 1200ms}</style><script>startViewTransition(fn)</script>")
        rules3 = {x["rule"] for x in motion.audit_motion(html3)}
        self.assertIn("duration", rules3)
        self.assertIn("unguarded-vt", rules3)

    def test_world_pages_clean(self):
        for p in ("w-docs.html", "w-event.html", "w-cinematic.html"):
            html = open(os.path.join(ROOT, "docs", "demo", p), encoding="utf-8").read()
            self.assertEqual(motion.audit_motion(html), [], p)


if __name__ == "__main__":
    unittest.main()
