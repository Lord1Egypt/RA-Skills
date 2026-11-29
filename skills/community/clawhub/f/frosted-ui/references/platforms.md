# Web / iOS / Android 共享界面

## 使用组件库的跨端实现

共享页面使用 `@frosted-ui/react`，先读库的 `docs/native.md`、`shared/SettingsScreen.tsx`、`shared/UniversalGallery.tsx` 与 `apps/expo`。原生支持仍为实验性；只使用 `catalog.json` 标记的平台组件，不假定完整 Web 包可运行于原生。

布局用 Box/Stack/Text/Link，按钮用 onPress，文本输入用 onChangeText，选择用 value/onValueChange，开关用 checked/onCheckedChange。避免 DOM 标签、浏览器全局、CSS 文件和 `@frosted-ui/web` 出现在共享页面中。

以下为 tgz 包方式的原生宿主层级；源码 registry 的导入替换见后表：

```tsx
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context'
import { ScrollView } from 'react-native'
import { FrostedProvider } from '@frosted-ui/runtime'
import { FrostedField } from '@frosted-ui/field'
import { FrostedHost, ToastProvider, Toaster } from '@frosted-ui/react'

// Screen is the application's shared page, composed from @frosted-ui/react.
export function NativeRoot({ Screen }: { Screen: React.ComponentType }) {
  return (
    <SafeAreaProvider>
      <FrostedProvider defaultTheme="system">
        <FrostedHost>
          <ToastProvider>
            <FrostedField />
            <SafeAreaView style={{ flex: 1 }}>
              <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={{ padding: 20, gap: 24 }}>
                <Screen />
              </ScrollView>
            </SafeAreaView>
            <Toaster />
          </ToastProvider>
        </FrostedHost>
      </FrostedProvider>
    </SafeAreaProvider>
  )
}
```

代码只展示宿主组合；完整的 gesture-handler、global.css、Metro/Babel/Tailwind、可选原生模块配置按 `apps/expo` 原文件接入。使用已有根 Provider/Host/ToastProvider 时不要重复嵌套。无动态背景时可移除 Field 与对应可选依赖。

Universal registry 安装时，将整组导入替换为本地路径，不为补齐宿主而另装 npm runtime：

| 宿主/页面能力 | registry 入口 |
| --- | --- |
| FrostedProvider、偏好 hooks | `@/lib/frosted/runtime` |
| FrostedField | `@/lib/frosted/light-field` |
| FrostedHost | `@/lib/frosted/react/host` |
| ToastProvider、Toaster、useToast | `@/components/ui/toast`（安装 universal/toast 条目） |
| 其他组件 | `@/components/ui/<id>` |
| Box、Stack、Text、Link | `@/lib/frosted/react/basics`（由使用基础布局的组件依赖带入） |
| Web CSS | `@/lib/frosted/styles.css` |

Metro/Babel 的 `@/` 与 TypeScript 路径指向目标应用相同源码根。Tailwind content 扫描实际业务页、安装的 `components/ui` 和 `lib/frosted/react`；不能照搬仓库的 `../../shared`、`../../packages/react/src` 相对路径。

Universal 的 Web 入口导入 `@frosted-ui/react/styles.css`。预编译 npm Web 入口和原生源码转换不是同一条工具链；registry 源码在 Vite 中使用 `lib/frosted/vite.mjs` 的 frostedVite helper，参照 `scripts/source-install.mjs`。原生 TypeScript 的 `customConditions: ["react-native"]` 与 Metro 平台导出保持一致；不从 dist 内部文件导入，不把原生 renderer 打进 Web。

依赖版本取所选库副本的 `apps/expo/package.json` 和锁文件，按 `docs/native.md` 安装。以库的 `apps/expo` 为宿主配置参考；不要另写 FrostedButton/Input、Provider 或 Backdrop 来替代正式组件。

## 相同风格的平台映射

| 内容 | iOS / Android | 移动网页 |
| --- | --- | --- |
| 页面层次 | 共享设置页的窄列、24 间距、Card/Field 组合 | 同一层级，CSS 响应式 |
| 控件命中区 | iOS 44pt、Android 48dp | 主要触控操作至少 44 CSS px |
| 字体缩放 | 遵循系统字体缩放，不固定高度裁切文字 | 浏览器缩放、重排与移动输入字号 |
| 玻璃 | 使用库内 BlurView 及稳定底色降级 | 使用库作用域样式与 backdrop-filter 降级 |
| 背景 | 库内原生光场或静态效果 | 单份 Web Field；触屏无鼠标水面轨迹 |
| 返回、键盘、安全区 | 系统返回、手势、SafeArea 与键盘避让 | 浏览器历史、焦点恢复和底部安全区 |

28px 是 Web 材质参照，不能直接当作原生 BlurView intensity。保持中性配色、12/18/24 圆角层次和克制动效；实际模糊清晰度、系统降级与最低支持版本按依赖能力及目标设备确认。

复杂选择可使用库 Drawer/Sheet；长表单在键盘打开时仍须能滚动至主操作。系统文件选择、权限和认证使用平台界面。减少动态、减少透明、暂停、AppState 与离屏停止由库处理；导航隐藏而组件保持挂载时，把实际可见性传给 Field 的 visible。

## 验证边界

运行目标类型检查、Metro 导出及适用的 RN Web 检查；再在目标设备核对 VoiceOver/TalkBack、焦点进入与恢复、键盘、安全区、模糊合成、返回手势及性能。不能把 Web 截图、类型或 Metro 通过写成设备验证通过。需要检查底层实现时，直接读取所选库副本的原生源码。
