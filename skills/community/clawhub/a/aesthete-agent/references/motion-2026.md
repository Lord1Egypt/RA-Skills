# motion-2026.md — 动效系统 2.0(0.77)

> 何时读我:要给渲染器页加动效、或检查动效是否安全(reduced-motion/渐进增强/新 API 守卫)时。
> 最短路径:token → 三层能力 → 守卫 → 审计 → 边界。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## token

`:root{--dur-fast:180ms;--dur-mid:320ms;--dur-slow:640ms;--ease-out:cubic-bezier(.22,.61,.36,1)}`
——三档时长,过渡不超过 800ms;审计对 >800ms 报 P2。

## 三层能力(全部渐进增强)

1. **揭示(reveal)**:`[data-reveal]` 默认可见;仅在 JS 可用、非 reduce、且有
   IntersectionObserver 时,给 `<html>` 加 `.motion-ready`,元素进入视口(或已在视口上方)
   时加 `.is-in` 淡入上移。附 scroll 兜底:锚点跳转/快速滚动跳过的元素也会立刻显示。
2. **滚动驱动(scroll-driven)**:`.rule-grow` 用 `animation-timeline: view()` +
   `animation-range: entry 0% cover 30%` 做横线生长——整段包在
   `@supports (animation-timeline: view())` 里,不支持的浏览器零影响。这是 2026 CSS Wrapped
   的 Scroll-Driven Animations(Baseline Newly available)。
3. **元素级 View Transition**:灯箱打开时若 `el.startViewTransition` 存在(Chrome 147+ 的
   Element-scoped View Transitions),用 `el.startViewTransition(() => el.showModal())`;
   否则走普通 `showModal()`。能力检测后增强,不是必需路径。

## reduced-motion

`@media (prefers-reduced-motion: reduce)` 块里 `animation:none!important;transition:none!important`
并对 `[data-reveal]` 强制可见;JS 在 reduce 下直接 return,不加 `.motion-ready`。

## 审计

`engine.motion.audit_motion(html)`(4 条 P1 + 1 条 P2):

- no-reduce:缺 prefers-reduced-motion;
- reduce-noop:reduce 块里没有 animation:none;
- infinite:出现无限循环动画;
- unguarded-timeline:`animation-timeline` 没有包在 `@supports` 内;
- unguarded-vt:`startViewTransition` 没有能力检测;
- duration( P2):过渡 >800ms。

所有渲染器页(12 世界 + scaffold/build 页)自动带上述 CSS/JS;测试覆盖真实世界页为 0 问题。

## 边界

- 动效是增强不是内容:关掉 JS 或打开 reduce,页面必须完整可读(默认可见策略保证);
- 不引入动画库,零外链;
- 滚动驱动只用在装饰性横线,不用于承载信息出现——信息出现用 reveal 兜底。
