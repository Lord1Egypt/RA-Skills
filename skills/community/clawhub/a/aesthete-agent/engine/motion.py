#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine/motion.py — 动效系统 2.0(0.77)。

原则(来自 0.40 动效闸 + 2026 CSS Wrapped 的 scroll-driven/view transitions):

1. reduced-motion 是一等公民:reduce 下所有 animation/transition 关掉,reveal 直接可见;
2. 渐进增强:默认可见(不依赖 JS),JS 只在 supported 且非 reduce 时加隐藏/揭示;
3. 滚动驱动动画(animation-timeline: view())必须包在 @supports 内,不可用的浏览器零影响;
4. 元素级 View Transition(Element.prototype.startViewTransition)只做能力检测后增强,
   失败回退普通 showModal();
5. 禁无限循环动画;过渡时长 ≤700ms(阶梯 token:180/320/640)。

导出:MOTION_CSS / MOTION_JS / audit_motion(html) -> issue list。
"""
import re

MOTION_CSS = """
/* motion tokens (0.77) */
:root{--dur-fast:180ms;--dur-mid:320ms;--dur-slow:640ms;--ease-out:cubic-bezier(.22,.61,.36,1)}
[data-reveal]{opacity:1}
.motion-ready [data-reveal]{opacity:0;transform:translateY(14px);
  transition:opacity var(--dur-slow) var(--ease-out),transform var(--dur-slow) var(--ease-out)}
.motion-ready [data-reveal].is-in{opacity:1;transform:none}
@supports (animation-timeline: view()){
  @media (prefers-reduced-motion: no-preference){
    .rule-grow{transform-origin:left;animation:rule-grow linear both;
      animation-timeline:view();animation-range:entry 0% cover 30%}
    @keyframes rule-grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
  }
}
@media (prefers-reduced-motion: reduce){
  *,*::before,*::after{animation:none!important;transition:none!important;scroll-behavior:auto!important}
  [data-reveal]{opacity:1!important;transform:none!important}
}
"""

MOTION_JS = """
(function(){
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce) return;
  var els = document.querySelectorAll('[data-reveal]');
  if (!('IntersectionObserver' in window) || !els.length) return;
  document.documentElement.classList.add('motion-ready');
  var io = new IntersectionObserver(function(entries){
    entries.forEach(function(en){
      if (en.isIntersecting){ en.target.classList.add('is-in'); io.unobserve(en.target); }
    });
  }, {rootMargin:'0px 0px -8% 0px', threshold:0.08});
  els.forEach(function(el){ io.observe(el); });
  function revealInView(){
    document.querySelectorAll('[data-reveal]:not(.is-in)').forEach(function(el){
      if (el.getBoundingClientRect().top < innerHeight * 0.95) el.classList.add('is-in');
    });
  }
  revealInView();
  window.addEventListener('scroll', function(){ requestAnimationFrame(revealInView); }, {passive:true});
})();
"""


def audit_motion(html):
    """检查页面动效纪律;返回 [{sev, rule, msg}]。"""
    issues = []
    low = html.lower()
    if "prefers-reduced-motion" not in low:
        issues.append({"sev": "P1", "rule": "no-reduce",
                       "msg": "缺 prefers-reduced-motion 退场"})
    else:
        m = re.search(r"@media[^{]*prefers-reduced-motion[^{]*\{(.{0,400})", html, re.S | re.I)
        if m and not re.search(r"(animation\s*:\s*none|animation\s*:\s*0)", m.group(1), re.I):
            issues.append({"sev": "P1", "rule": "reduce-noop",
                           "msg": "reduced-motion 块里没有 animation:none"})
    if "infinite" in low:
        issues.append({"sev": "P1", "rule": "infinite",
                       "msg": "出现 infinite 无限循环动画"})
    if "animation-timeline" in low and "@supports (animation-timeline" not in low:
        issues.append({"sev": "P1", "rule": "unguarded-timeline",
                       "msg": "animation-timeline 未包在 @supports 内"})
    if "startviewtransition" in low:
        guarded = ("in element.prototype" in low or "in document" in low
                   or "typeof" in low or "startviewtransition(" in low and "if (" in low)
        if not guarded:
            issues.append({"sev": "P1", "rule": "unguarded-vt",
                           "msg": "startViewTransition 未做能力检测"})
    for ms in re.findall(r"(?:transition|animation)[^;{}]*?(\d{3,})ms", low):
        if int(ms) > 800:
            issues.append({"sev": "P2", "rule": "duration",
                           "msg": f"过渡时长 {ms}ms > 800ms"})
    return issues
