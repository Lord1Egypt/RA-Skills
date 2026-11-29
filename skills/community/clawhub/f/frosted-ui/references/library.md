# 组件库接入

## 定位官方源码，保持版本一致

官方仓库：https://github.com/ZerephD/frosted-ui 。若用户提供仓库目录或当前工作区已有副本，先确认含有 `packages`、`catalog.json`、`docs`，并核对 `package.json` 的 repository 与 Git remote。不要安装同名第三方库，也不要扫描用户主目录寻找私人项目。

没有已确认的副本时，在目标项目以外的缓存目录执行 `git clone https://github.com/ZerephD/frosted-ui.git <新目录>`，或使用工具读取这个仓库。不要把库克隆进业务 `src`。已有副本不自动 pull/reset；从同一份源码取得组件、token、runtime、样式和安装包。读取与运行默认分支的实际说明，不猜分支名或包版本。构建需要 Node.js 22.13+、npm 与 Git；使用公开仓库不需要用户的 API 密钥。

库目录作为只读来源。若现成 registry/tgz 可用就直接消费；若需要生成，先创建独立源码副本，在副本中运行下列构建命令。库的 build、registry、pack 和 skill-check 会写入生成目录或检查输出，不能为接入业务而在只读来源中运行。

## 选择平台

| 目标 | 正式组件入口 | 首先参考 |
| --- | --- | --- |
| React Web、Vite、Next.js、移动网页、Electron/Tauri | `@frosted-ui/web/<id>` | `apps/docs/src/demos`、`docs/installation.md` |
| Web 与 iOS/Android 共享页面 | `@frosted-ui/react` 或其子路径 | `shared/SettingsScreen.tsx`、`shared/UniversalGallery.tsx` |
| 主题、偏好、Portal、共享遮罩 | `@frosted-ui/runtime` | `packages/runtime/src/core.ts` |
| 动态/静态光场 | `@frosted-ui/field` | `packages/field/src/index.tsx` |
| 语义 token | `@frosted-ui/tokens` | `packages/tokens/tokens.json` |

Web 与跨端目录分别由 `catalog.json` 描述；不是所有 Web 组件都有原生实现。不要因项目是移动网页就改用跨端包。Vue、Flutter、SwiftUI 保持原栈，只映射设计规范并如实说明组件兼容边界。

## 路径 A：源码 registry（新项目默认）

先读库内 `docs/registry.md`。在独立库副本中，按锁文件准备并启动 registry：

```sh
npm ci
npm run build
npm run registry
npm run dev
```

默认地址是 `http://127.0.0.1:54140/r`，它是本地服务而非公网 CDN。先确认服务返回有效 registry JSON。若地址改变，按库文档设置 `REGISTRY_BASE_URL` 后重新生成，否则依赖闭包仍会请求旧地址。无须为了使用 skill 发布或部署网站。

在目标应用中保留已有 `components.json`、CSS 和别名；只有全新项目才创建配置。Web 配置参考如下，路径按实际 `src` 根适配：

```json
{
  "$schema": "https://ui.shadcn.com/schema.json",
  "style": "new-york",
  "rsc": false,
  "tsx": true,
  "tailwind": {"config": "", "css": "src/styles.css", "baseColor": "neutral", "cssVariables": true},
  "aliases": {"components": "@/components", "ui": "@/components/ui", "utils": "@/lib/utils", "lib": "@/lib", "hooks": "@/hooks"},
  "iconLibrary": "lucide"
}
```

Next App Router 按框架使用 `rsc: true`；TypeScript 的 `paths` 与 Vite/框架解析都应将 `@/*` 指向同一个目录。Web 组件保留其配套样式，不通过初始化另一套 shadcn 主题覆盖 Frosted。

按需要添加组件，CLI 版本取库锁文件；下面是该源码的调用形式：

```sh
npx shadcn@4.23.0 add http://127.0.0.1:54140/r/web/button.json http://127.0.0.1:54140/r/web/card.json http://127.0.0.1:54140/r/web/input.json http://127.0.0.1:54140/r/web/select.json
```

CLI 自动带入 foundation 和组件依赖。不要无条件 `--overwrite` 业务已改过的组件。新增范例所需条目见 [页面风格与组合](page-patterns.md)。

```tsx
import { FrostedProvider } from '@/lib/frosted/runtime'
import { FrostedField } from '@/lib/frosted/light-field'
import { Button } from '@/components/ui/button'
import '@/lib/frosted/styles.css'
```

注意背景文件叫 `light-field`；`@/components/ui/field` 是表单 Field。源码导入不能再混用 npm runtime。完整 Web 源码附带预编译作用域 CSS；业务新增 Tailwind utility 仍需宿主生成。

Universal 条目使用 `/r/universal/<id>.json`。它需要 NativeWind 的 JSX/样式转换；严格照 `scripts/source-install.mjs` 的 universal 分支和 `apps/expo` 配置，不把 Web 的配置直接套过去。

## 路径 B：同源 tgz

使用本地已生成且核对来源、版本的 `artifacts/npm`，或在独立源码副本中运行：

```sh
npm ci
npm run build
npm run pack:all
```

复制需要的 tgz 到目标应用 `vendor`，以实际文件名在**同一条安装命令**中安装 tokens、runtime、web（或 react），有光场时加 field。例如当前库版本的 Web 用法：

```sh
npm install ./vendor/frosted-ui-tokens-0.1.1.tgz ./vendor/frosted-ui-runtime-0.1.1.tgz ./vendor/frosted-ui-web-0.1.1.tgz ./vendor/frosted-ui-field-0.1.1.tgz
```

版本以这份源码和包清单为准，核对宿主 React 与 peerDependencies；不要默认 `npm install @frosted-ui/web` 已有可用的公共 npm 发布。包内已编译 CSS，无须为它同时配置 Tailwind 3 和 4。

```tsx
import { FrostedProvider } from '@frosted-ui/runtime'
import { FrostedField } from '@frosted-ui/field'
import { Button } from '@frosted-ui/web/button'
import '@frosted-ui/web/styles.css'
```

两条路径使用同一套组件设计。先运行最小页面再扩大范围；依赖或服务失败时定位具体原因，也可使用另一条可用的正式路径。不要把技能的底层参考资产复制进业务来冒充安装成功。
