# shotkit · 通用镜头积木库

8 个轻量 Remotion 组件，原生适配 9:16 竖屏与 16:9 横屏（以短边 1080 为基准自动缩放），自带自然缓动、安全区与手机端字号兜底（对齐 `design-video.md` §3.4）。

**定位：可选基础积木，不是固定片单。** 表达能力足够的模型可以自由改造、组合或完全自创画面；积木的作用是把成片下限托住——直接组合调用也不会出现无缓动、裁边、叠字或静态 PPT。不得把 8 个积木按顺序各用一遍就当成分镜；用不用、用哪几个由内容决定（`design-video.md` §2.2.1 / §3.1）。

## 使用方式

把 `src/` 里需要的组件和 `shared.ts` 一起拷进作品 Remotion 工程的 `src/`（如 `src/shots/`），import 即用。除 `remotion` 本身外零依赖；所有组件由帧驱动，确定性渲染。

```tsx
import { ElasticTitle } from "./shots/ElasticTitle";
import { CountUp } from "./shots/CountUp";
import { GrowChart } from "./shots/GrowChart";
import { CompareSplit } from "./shots/CompareSplit";
import { SpotlightZoom } from "./shots/SpotlightZoom";
import { TimelineSteps } from "./shots/TimelineSteps";
import { KenBurns } from "./shots/KenBurns";
import { Caption } from "./shots/Caption";
```

## 组件一览

| 组件 | 用途 | 关键 props |
| --- | --- | --- |
| `ElasticTitle` | 开场钩子 / 大字弹性入场，一秒内落版，保前 3 秒抓人 | `title` `kicker` `accent`（高亮词） |
| `CountUp` | 数字滚动（KPI、关键数字节拍） | `value` `unit` `label` `decimals` |
| `GrowChart` | 柱状 / 折线动态生长，数据驱动 | `data=[{label,value}]` `type="bars"\|"line"` |
| `CompareSplit` | 前后 / 双项对比：拉帘划变或分栏 | `before` `after`（任意 ReactNode）`mode` |
| `SpotlightZoom` | 界面 / 图片局部聚光放大（产品演示、教程） | `x` `y`（焦点 0–1）`zoom` `label`；children 为被聚焦画面 |
| `TimelineSteps` | 时间轴 / 流程节点依次点亮（竖屏纵向、横屏横向） | `steps=[{title,note}]` `interval` |
| `KenBurns` | 实景 / AI 图缓慢推拉 + 轻量无框微标签 | `src` `direction` `labels=[{text,x,y,at}]` |
| `Caption` | 旁白字幕条：安全区、44–54px 弹性、无底色块 | `text` `from` `to` `accent` |

## 用法要点

1. **积木嵌套在真实内容之上**，不是画面的全部：`CountUp` 要有对应实体对象，`SpotlightZoom` 的 children 是真实界面或素材，`KenBurns` 的 `src` 必须满足 `design-video.md` §3.2 的素材分层与核验红线。
2. **节拍自定**：所有组件用 `from` / `interval` / `durationInFrames` 对齐旁白时间线；不要让所有元素同时入场。
3. **改色不改结构**：`accentColor` 跟随全片统一视觉基准；需要别的形态时直接改组件源码（它们就是普通 Remotion 组件），不要在外面套壳硬凑。
4. **红线不变**：微标签不用实心底色块；不在动态主体上下堆叠信息卡；单构图停滞不超过约 4–6 秒；成片仍须过 `scripts/qa-video.mjs` 机器质检与抽帧过眼。
