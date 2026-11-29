# Web 集成与真实 API

完整 Web 包用于 React DOM。优先阅读所用组件的 `packages/web/src/components/<id>.tsx` 与 `apps/docs/src/demos/*.tsx`，不要只凭相似的 shadcn 或跨端 API 猜 props。

## 最小接入

包路径示例；registry 路径的对应替换见 [接入](library.md)。

```tsx
import { FrostedProvider } from '@frosted-ui/runtime'
import { FrostedField } from '@frosted-ui/field'
import { Button } from '@frosted-ui/web/button'
import '@frosted-ui/web/styles.css'

export default function App() {
  return (
    <FrostedProvider defaultTheme="system">
      <FrostedField />
      <main style={{ minHeight: '100dvh', padding: 24 }}>
        <Button onClick={() => console.log('保存')}>保存</Button>
      </main>
    </FrostedProvider>
  )
}
```

Provider 已输出 `.frosted-root` 并创建带主题的 Portal 宿主。CSS 中的语义变量在该作用域内，不能假定可从 `body` 继承。目标入口先加载库 CSS，再加载业务布局 CSS；清除 Vite 模板自带的 body 居中、根容器宽度限制和全局 button 重绘。包内 CSS 不会替宿主编译任意新 utility；无 Tailwind 配置时用普通 CSS 写布局。

完整页面组合见 [web-page.tsx](../assets/recipes/web-page.tsx) 和 [页面使用方法](page-patterns.md)。范例的 `FrostedPage` 不含 Provider，可放入已有根环境；默认导出含 Provider，适合全新应用。不要把两种入口嵌套使用。

## 同名组件的 API 差异

| 功能 | 完整 Web | 跨端 |
| --- | --- | --- |
| Button | `onClick`；DOM `disabled`；`variant="default"/"outline"/"ghost"` 等 | `onPress`，异步行为见跨端源码 |
| Input / Textarea | `value`、`onChange={e => setValue(e.target.value)}` | `value`、`onChangeText={setValue}` |
| Field | `Field` + `FieldLabel` + `FieldDescription` + `FieldError` | `Field label="…" description="…" error={…}` |
| Select | `Select` + `SelectTrigger` + `SelectValue` + `SelectContent` + `SelectItem` | `Select label="…" options={[{label,value}]} …` |
| Switch | `checked` / `onCheckedChange`，标签用 Label 关联 | 同一受控值，支持 `label` |
| Toast | `toast` 与 `Toaster` 从 `web/toast` 导入 | `ToastProvider`、`useToast`、`Toaster` 从 react 包导入 |
| 布局 | HTML / CSS | `Box` / `Stack` / `Text` / `Link` |

Web Button 没有 `loading` 或自动等待 Promise 的公共接口；业务负责 pending、防重入、错误和重试。Web Field 不自动验证；业务关联 `htmlFor/id`、`aria-invalid`、描述和错误。自定义业务保存不能用演示计时器冒充后端成功。

Web Combobox 的 `options` 是 `{label:string,value:string}[]`；DatePicker 的值是本地 `Date`，事件是 `onValueChange`。它们与复合 Select 不同。按源码确认是否支持 `className`、`placeholder` 等附加 props，不假定所有组件都支持。

## 主题、背景与 SSR

- 默认系统主题。`useFrostedPreferences()` 提供 `theme/setTheme`、`paused/setPaused`、`dark`、`colors`、`reduced`、`active`、`quality`、`settings`。页面只读偏好时使用它；需要完整 overlay 状态才用 `useFrosted()`。
- Provider 支持受控/非受控主题与暂停、`quality="auto" | "static" | "solid"`、`fieldStrength`。`FrostedField` 接受 `visible` 和 `onStatus`，强度传给 Provider，不是传给 Field。
- 页面至多一个光场。沿用库的生命周期、暂停、减少动态和降级，不另写 shader 或调度器。
- 运行时不写 localStorage、不替宿主修改 document 主题。偏好持久化由业务决定，不能在共享页渲染期读取 window。
- Next App Router 在根 layout 加载库 CSS，把 Provider、背景和交互页面放到 `'use client'` 边界内；不要把整个 layout 标为客户端。已有 Provider 时直接使用 `FrostedPage`。
- SSR 的 system 主题先给浅色快照，水合后同步系统；需要确定首次主题时由服务端读取 cookie，将 light/dark 传给业务 Providers 包装层，再由 `<FrostedProvider defaultTheme={initialTheme}>` 接收。`initialTheme` 是包装层自定义参数，不是 FrostedProvider 的 prop。不要用忽略 hydration 错误代替处理主题边界。

## 弹层与键盘

Dialog、Select、Popover 等已经接入共享遮罩和 Portal。复用完整的 Root/Trigger/Content 组合；`asChild` 包裹真实 Button，避免嵌套 button。提供 DialogTitle/Description，保留 Escape、外点关闭和焦点恢复。

普通业务无需再写 OverlayLease、`backdrop-filter` 全屏层或 z-index 巨值。轻背景 3px，强背景 8px，面板自身 28px；同时只由最高强度拥有者处理全局背景。Tooltip/Toast/被动 HoverCard 不增加全页遮罩。脏表单关闭保护由业务实现，可在原 Dialog 内切换确认视图。

自定义导航容器时避免 transform/filter/overflow 裁掉弹层；优先让库的导航组件处理定位与交互留孔。只为业务布局加 CSS，不覆盖所有 `[data-slot]`、输入焦点或菜单内缩。

## 定位常见接入问题

| 现象 | 首先核对 |
| --- | --- |
| 只有普通按钮/没有磨砂 | CSS 是否导入、是否在 Provider 内、业务全局样式是否覆盖 |
| 主题按钮无效或弹层主题不同 | 是否调用同一 runtime 的 setTheme；是否混入两份 Provider/context |
| 包内组件正常、业务 utility 无效 | 宿主是否编译自己的 Tailwind 类；改用范例布局 CSS 可消除此依赖 |
| Select/Field 类型不匹配 | 是否把跨端 props 用到 Web 复合组件 |
| 弹窗无样式/被裁切 | 是否使用库 Content/Portal；是否另写了宿主与 backdrop |
| 背景不播放 | 是否 paused、reduced、static/solid、fieldStrength=0 或未显示；这些可以是正常降级 |

颜色、圆角与页面层次见 [视觉标准](visual-system.md)；实际检查见 [验证](verification.md)。
