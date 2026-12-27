#!/usr/bin/env python3
"""核验「本轮从同类方案吸收进来的事实」是否对目标 DSH 源码真实成立。

背景：本项目规定「任何校验器都必须先证明它能失败」（见
references/00-version-gate.md §9、api-claims.md §6）。所以本脚本自带两种模式：

  正向：对真实 DSH 仓库跑断言表，期望全部 HOLDS。
  负向自检：对一个**故意造错的空仓库**跑同一张断言表，期望全部 STALE。
            —— 若负向自检里仍有 HOLDS，说明断言写得太松（假通过），脚本本身不可信。

用法：
  python scripts/verify_absorbed_claims.py <DSH仓库路径> [日志路径]
  python scripts/verify_absorbed_claims.py --selftest [日志路径]
"""

from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

# (id, 级别, 说明, 相对路径, 模式, 期望)  —— 期望 'has' = 必须命中；'not' = 必须不命中
CHECKS: list[tuple[str, str, str, str, str, str]] = [
    # ── 17.1 入站 HTTP 路由 ────────────────────────────────────────────────
    # 0.2.2-alpha.2 复检：register 的入参从 WebRoute 放宽为 **WebRoute | WebResourceRoute**
    # （新增 WebResource = (request: Request, peer?: PeerScope) => Promise<Response>，走 Fetch 语义）。
    # 旧锚 `register(route: WebRoute)` 因此 STALE。锚点改为**完整联合签名**：哪天再并入新变体
    # 或退回单类型都会再次 STALE。同文件同位行号：docs/subsystems/web-server.zh.md:222。
    ("H01", "M", "webServer.register 接收 route: WebRoute | WebResourceRoute 并返回 disposer",
     "docs/subsystems/web-server.zh.md",
     r"register\(route: WebRoute \| WebResourceRoute\): \(\) => void", "has"),
    ("H02", "S", "WebRoute 结构 = {kind, path, handler(req,res)}",
     "packages/host/webserver/src/index.ts", r"type WebRouteKind = 'exact' \| 'prefix'", "has"),
    # 0.2.3-alpha.1 复检：WebRoute.handler 新增可选第三参 `peer?: PeerScope`
    # （源码 packages/host/webserver/src/index.ts:122），旧锚 `(req, res)` 因此 STALE。
    # 锚点改为**含 peer 的完整签名**：哪天再去掉或改名都会再次 STALE。
    ("H03", "S", "WebRoute.handler 拥有 ServerResponse，并接收可选的准入 Peer",
     "packages/host/webserver/src/index.ts",
     r"handler: \(req: IncomingMessage, res: ServerResponse, peer\?: PeerScope\) => void \| Promise<void>", "has"),
    ("H04", "M", "webServer 由 Web 组合的一行补丁提供（不是核心服务）",
     "packages/bundle/web-app/cordis.patch.yml",
     r"- id: webserver[\s\S]{0,80}@deepseek-ai/dsh-host-webserver", "has"),
    # 0.2.3-alpha.1 复检：上游把 docs/subsystems/web-server.zh.md 里那句
    # 「席位只有一个所有者，第二次注册会抛出异常」改写掉了（文档侧不再有该句），
    # 但**行为没变**。判据从文档改回**源码本体**（比文档更硬）：
    # packages/host/webserver/src/index.ts:553-554 的守卫 + 抛错文案。
    ("H05", "M", "回退席位只有一个所有者，第二次注册抛异常",
     "packages/host/webserver/src/index.ts",
     r"if \(this\.fallback !== undefined\) \{\s*throw new Error\('webserver: fallback already registered'\)", "has"),

    # ── 17.2 定时器 ───────────────────────────────────────────────────────
    ("T01", "S", "ctx.interval(cb, delay) 返回 disposer（不是 Node Timeout）",
     "vendor/timer/README.md", r"`ctx\.interval\(callback, delay\)` \| Run repeatedly and return a disposer", "has"),
    ("T02", "S", "timer handle 绑在 fiber 上，插件卸载自动清",
     "vendor/timer/README.md", r"cleared\s+automatically when the plugin that created them is disposed", "has"),
    ("T03", "M", "ctx.setTimeout/setInterval 仅为 deprecated 别名",
     "vendor/timer/README.md", r"are kept as deprecated aliases", "has"),
    ("T04", "M", "timer 由 base 层插件行提供（缺失会 PENDING）",
     "packages/bundle/base/cordis.patch.yml",
     r"- id: timer[\s\S]{0,80}@deepseek-ai/cordis-plugin-timer", "has"),

    # ── 17.3 浏览器半侧产物格式 ───────────────────────────────────────────
    # 0.2.2-rc.2 重写：语义未变、**代码形态变了** —— banner 由「块体函数 + registration 局部量」
    # 改成**单行箭头模板串**（直接产出 `__ModuleLoader__.load({...})` 前缀），署名前缀的拼接
    # 拆到新增的 `postBanner` 钩子。旧锚 `banner: \(chunk\) => \{` 因此 STALE。
    # 新锚点只取**语义 token**（箭头式 banner → factory 串 → postBanner 存在），不锚缩进与
    # 引号形态；两棵树实测：rc.1 不命中 / rc.2 命中 `tsdown.client.ts:941`（区分度已证）。
    # 0.2.3-alpha.3 重写：banner 由「箭头直接返回模板串」改成「块体箭头 + return」，
    # 并把 `chunk:` 字段的拼接落进同一个模板串（源码 :1340-1344）。语义不变
    # （非入口分块仍带 chunk 字段、仍产出 factory）。
    # 0.2.3-alpha.4 重写：🔴 判据对象从 `chunk.isEntry` 改成 **`chunk.fileName === entryFileName`**
    # （源码 :1512 `const isPackageEntry = chunk.fileName === entryFileName`）—— 因为 `provides`
    # 让「提供模块」的分块也是 entry 但**不是包入口**，若沿用 isEntry 它们会被当成入口、
    # 漏写 `chunk:` 字段而撞名。旧锚里的 `banner: (chunk) => {` 前导因此 STALE。
    # 新锚 = 「按文件名判入口」这一行为契约 + 后续 chunk 字段 + factory 串；只改判据方式即 STALE。
    ("B01", "S", "客户端 bundle 是 lazy-CJS factory：按产物文件名（非 isEntry）判定包入口，非入口分块多带 chunk 字段",
     "packages/client/tsdown.client.ts",
     r"const isPackageEntry = chunk\.fileName === entryFileName"
     r"[\s\S]{0,1400}?chunk: \$\{JSON\.stringify\(chunk\.fileName\)\}"
     r"[\s\S]{0,400}?factory: \(require\) => \{", "has"),
    ("B02", "S", "intro 建立 CJS 的 module/exports 外壳",
     "packages/client/tsdown.client.ts",
     r"intro: 'var module = \{ exports: \{\} \}; var exports = module\.exports;'", "has"),
    # 0.2.3-alpha.1 复检：footer 里插入了 styleMarker 占位（源码 :1153），
    # 旧锚 `return module.exports; } });` 因此 STALE。锚点含 styleMarker。
    ("B03", "S", "footer 返回 module.exports 并收口",
     "packages/client/tsdown.client.ts",
     r"footer: `return module\.exports; \}\$\{styleMarker\} \}\);`", "has"),
    # 0.2.1-alpha.3 重写：入口产物名不再是常量 —— 新增 `dualClient` 通道后变成三元式
    # （默认 `client.js`，开 `dualClient` 走 `client.browser.js`）。旧断言锚 `entryFileNames: 'client\.js'`
    # 因此 STALE。锚点改为**整条三元式**：只改默认名或只改 dualClient 名都会再次 STALE。
    # 0.2.3-alpha.3 重写：三元式从 `entryFileNames:` 行内提成局部常量 `entryFileName`（源码 :1181），
    # `entryFileNames: entryFileName` 只剩引用（:1327）。语义不变，锚点改为常量赋值那一行。
    ("B04", "M", "class 产物路径：默认 lib/client.js；开 dualClient 时入口改名 client.browser.js",
     "packages/client/tsdown.client.ts",
     r"const entryFileName = dualClient \? 'client\.browser\.js' : 'client\.js'", "has"),
    # 0.2.3-alpha.3 强化：旧锚只验「PLATFORM_MODULES 数组存在」，成员从 9 涨到 11
    # （新增 `zod` / `@tanstack/react-virtual`，源码 :15-19）时**照样 PASS** —— 属断言太弱。
    # 现按**逐项点名 + 顺序**锚定，任何增删改名都会 STALE；已用 alpha.2 树（9 项）验证能失败。
    ("B05", "M", "platform 模块种子表 = 11 个 specifier（react 四件套 + cordis + zod + @tanstack/react-virtual + store + ui-slots + ui-primitives + ui-dockkit）",
     "packages/client/web/src/platform.ts",
     r"PLATFORM_MODULES = \[\s*'react',\s*'react/jsx-runtime',\s*'react-dom',\s*'react-dom/client',\s*"
     r"'@deepseek-ai/cordis',\s*'zod',\s*'@tanstack/react-virtual',\s*"
     r"'(?:@deepseek-ai/)dsh-client-store',\s*'@deepseek-ai/dsh-client-ui-slots',\s*"
     r"'@deepseek-ai/dsh-client-ui-primitives',\s*'@deepseek-ai/dsh-client-ui-dockkit',?\s*\]", "has"),
    ("B06", "M", "PRELOADED_CLIENT_EXTERNALS 当前为空数组",
     "packages/client/web/src/platform.ts",
     r"export const PRELOADED_CLIENT_EXTERNALS = \[\s*\] as const", "has"),
    ("B07", "M", "跨插件值导入被纯度门禁拒绝（只允许 type-only）",
     "packages/client/tsdown.client.ts", r"client bundle purity:", "has"),
    # 0.1.7-rc.1 复检：该文档仍在档，但句子被改写（旧句「没有已发布的预设暴露该包，因此本仓库之外的
    # 包得自行复刻同样的输出格式」已不存在）。结论未变、措辞已变 —— 故断言改锚在**语义要点**上，
    # 不锚整句。若哪天上游真发布了客户端预设，这条会 STALE 提醒我们改结论。
    ("B08", "M", "官方明确：没有已发布的客户端预设，仓库外需自行复刻输出格式",
     "docs/cookbook/adding-a-settings-card.zh.md",
     r"而不在任何已发布的包里[\s\S]{0,120}?要自己复刻", "has"),
    # 0.2.1-alpha.3 重写：同 B04，分块名也变成三元式（默认 client.<name>.js / dualClient 时 client.browser.<name>.js）。
    # 0.2.3-alpha.4 重写：三元式提成局部 helper `chunkFile`，`chunkFileNames` 只剩调用（源码 :1295 / :1500）。
    # 旧锚的整条三元式因此 STALE。语义不变（两种面各自的命名规则相同）。
    # 新锚 = helper 的**完整定义行**，两个分支都逐字点名 —— 只改默认名或只改 dualClient 名仍会 STALE。
    # ⚠️ 不把调用点并进同一条：两处相距 205 行，窗口会被排版撑破（实测 {0,2600} 已不中）。
    ("B09", "M", "非入口客户端分块命名：默认 client.<name>.js；开 dualClient 时 client.browser.<name>.js",
     "packages/client/tsdown.client.ts",
     r"const chunkFile = \(name: string\): string => dualClient \? `client\.browser\.\$\{name\}\.js` : `client\.\$\{name\}\.js`", "has"),
    ("B15", "S", "分块命名规则只由 chunkFile 一处给出（chunkFileNames 走 helper，不另写字面量）",
     "packages/client/tsdown.client.ts",
     r"chunkFileNames: chunkFile\('\[name\]'\)", "has"),
    # 0.2.3-alpha.4 新增：`provides` —— 包可把自身依赖的模块 id（如 react）作为**包内分块**提供给
    # 同页其它 bundle，由入口登记对象的 `provides` 字段给出。前提是包声明 `dsh.client.immediately: true`
    # （消费者同步 require 该 id、且不指定供货方，只有 stage-one 那一层来得及登记）。
    # 三条断言分开锚：选项类型 / 门禁 / 登记字段注入，各自距近、互不撑窗口。
    ("B14", "M", "clientBundle 新增 provides 选项：声明后可把模块 id 作为包内分块提供",
     "packages/client/tsdown.client.ts",
     r"must declare `dsh\.client\.immediately: true`[\s\S]{0,600}?readonly provides\?: Readonly<Record<string, string>>", "has"),
    ("B16", "M", "provides 的硬前提：包必须声明 dsh.client.immediately: true，否则构建期抛错",
     "packages/client/tsdown.client.ts",
     r"if \(manifest\.dsh\?\.client\?\.immediately !== true\) \{[\s\S]{0,300}?the provides option requires", "has"),
    ("B10", "M", "包内动态分块改走 require.async（CJS 外壳下的异步加载）",
     "packages/client/tsdown.client.ts",
     r"require\.async\(\$\{JSON\.stringify\(specifier\)\}\)", "has"),
    ("B11", "M", "clientBundle 支持按产物文件名选法务/署名文本（clientBanner）",
     "packages/client/tsdown.client.ts",
     r"readonly clientBanner\?: \(fileName: string\) => string \| undefined", "has"),
    # ── 0.2.1-alpha.3 新增的两条通道（本轮反向完备性撞出的新契约面） ──────────
    # 0.2.2-alpha.2 复检：契约未变，但函数体插入了几行（isolation/plugins/inputOptions），
    # 令「函数头 → entryFileNames」的字符距离从 <400 涨到实测 **485** → 原窗口 {0,400} 是
    # 对**排版敏感**的假 STALE（与 U07 同族）。窗口放宽到 700，仍要求同文件、先后有序、
    # 且 entry/chunk 两条产物名各自精确。
    ("B12", "M", "dualClient 会额外构建一个 Node 面，产物固定为 client.node.js / client.node.<name>.js",
     "packages/client/tsdown.client.ts",
     r"function nodeClientConfig\(manifest: PackageManifest, entry: string\): UserConfig \{[\s\S]{0,700}?entryFileNames: 'client\.node\.js',[\s\S]{0,80}?chunkFileNames: 'client\.node\.\[name\]\.js'",
     "has"),
    ("B13", "M", "staticLinked 通道存在，并暴露 isStaticLinkedConfig 供调用方判别",
     "packages/client/tsdown.client.ts",
     r"export function staticLinked\(packageDir: string, libEntry: readonly string\[\]\): BuildFaceConfig",
     "has"),

    # ── 17.4 插槽真实签名 ────────────────────────────────────────────────
    # 0.2.3-alpha.3 迁移：ui-slots 改为 `immediately: true` 动态插件包，包根 `src/index.ts`
    # 变成只导出空 `apply()` 的 Host 入口 `src/index.js`（源码 :1-12 自述）；register 的
    # 实现与报错文案整体移到 `src/client/index.ts`（:1268 签名、:1271 报错）。文案与签名未变。
    ("U01", "M", "slots.register(options, component) —— 组件是第二个参数",
     "packages/client/ui-slots/src/client/index.ts",
     r"register\(options: ErasedOptions, component: unknown\): \(\) => void", "has"),
    ("U02", "M", "向未声明 slot 注册会抛具体错误",
     "packages/client/ui-slots/src/client/index.ts",
     r'is not declared \(a parent entry\'s children table must declare it\)', "has"),
    ("U03", "M", "slots.inject(key, callback) 由 ui-renderer 提供",
     "packages/client/ui-renderer/src/client/registry.ts",
     r"inject\(key: keyof SlotMap & string, callback: \(\) => SlotInjectionEffect\): \(\) => void", "has"),
    ("U04", "S", "root 是内建插槽键（kind single / scope root）",
     "packages/client/ui-renderer/src/client/registry.ts",
     r"'root': \{ kind: 'single'; scope: 'root'; owner: RootOwnerProps \}", "has"),
    ("U05", "M", "ui-layout 是可禁用的补丁行 id（根布局替换法）",
     "packages/bundle/web-app/cordis.patch.yml",
     r"- id: ui-layout[\s\S]{0,80}@deepseek-ai/dsh-client-ui-layout", "has"),
    ("U06", "M", "插件配置插槽更名为 plugins.item，且为 list 语义（id/order，非 keyed）",
     "packages/client/ui-plugin-manager/src/client/slot-contract.ts",
     r"'plugins\.item': \{ kind: 'list'; scope: 'root'", "has"),
    # 0.1.7-rc.1 复检：两条声明仍在同一文件，但中间插入了 JSDoc，实测字符距离 **482** > 原窗口 400
    # → 原断言是对**排版敏感**的假 STALE。窗口放宽到 900（仍要求同文件、同 kind/scope、先后有序）。
    ("U07", "M", "新增 plugins.bundle.config / plugins.row.config 两个 keyed 配置插槽",
     "packages/client/ui-plugin-manager/src/client/slot-contract.ts",
     r"'plugins\.bundle\.config': \{ kind: 'keyed'; scope: 'root'[\s\S]{0,900}?'plugins\.row\.config': \{ kind: 'keyed'; scope: 'root'",
     "has"),
    # 刻意**拆成两条独立断言**、不写一条跨 40 行的邻近表达式 —— 邻近窗口是对排版敏感的判据，
    # 本轮 U07 的假 STALE 就是这么来的（同文件两条声明之间插入 JSDoc 使距离超窗）。
    ("U09", "M", "插件页新增 plugins.bundle.activation 配置插槽（keyed）",
     "packages/client/ui-plugin-manager/src/client/slot-contract.ts",
     r"'plugins\.bundle\.activation': \{ kind: 'keyed'; scope: 'root'", "has"),
    ("U10", "M", "详情页新增 plugins.detail.actions / .badge / .section 三个贡献插槽（list）",
     "packages/client/ui-plugin-manager/src/client/slot-contract.ts",
     r"'plugins\.detail\.section': \{ kind: 'list'; scope: 'root'", "has"),
    ("U08", "M", "配置插槽的组件收 view: 'summary' | 'page' 两态",
     "packages/client/ui-plugin-manager/src/client/slot-contract.ts",
     r"readonly view: 'summary' \| 'page'", "has"),

    # ── 17.5 推进基线 0.1.6-alpha.2 时吸收的破坏性事实 ────────────────────
    ("P01", "M", "base 补丁的 hmr 行改用 @deepseek-ai/dsh-hmr（旧名 cordis-plugin-hmr 已不再是模块名）",
     "packages/bundle/base/cordis.patch.yml",
     r"- id: hmr[\s\S]{0,120}?@deepseek-ai/dsh-hmr", "has"),
    ("P02", "M", "官方 README 明写改动范围：只换模块名，hmr 服务键与事件名不变",
     "packages/boot/hmr/README.zh.md",
     r"已有配置将模块名 `@deepseek-ai/cordis-plugin-hmr` 替换为 `@deepseek-ai/dsh-hmr`", "has"),
    ("P03", "M", "base 补丁新增 plugin-manager / tool-plugin-manager 两行",
     "packages/bundle/base/cordis.patch.yml",
     r"- id: tool-plugin-manager[\s\S]{0,200}?- id: plugin-manager", "has"),
    # 0.1.7-rc.1 复检：同一 import 语句多了第二个符号（`setProfileVersionExemption`），
    # 原断言把它写成了**逐字单符号**形式 → 假 STALE。事实（转发给 plugin-manager/operations）未变。
    ("P04", "M", "CLI 插件安装改为转发给 @deepseek-ai/dsh-plugin-manager/operations",
     "apps/cli/src/plugin.ts",
     r"import \{[^}]*\brunPluginCommand\b[^}]*\} from '@deepseek-ai/dsh-plugin-manager/operations'", "has"),
    ("P05", "M", "bundle 对账（含「未声明 dsh.bundle」警告）实现位于 plugin-manager 包",
     "packages/boot/plugin-manager/src/operations.ts",
     r"declares no dsh\.bundle — installed as a plain dependency, not a profile layer", "has"),

    # ── 17.6 推进基线 0.1.7-rc.1 时吸收的**新增**能力面 ────────────────────
    ("P06", "M", "DefineToolOptions 新增 deferLoading（请求延迟加载该工具定义）",
     "packages/core/tools/src/schema.ts",
     r"readonly deferLoading\?: true", "has"),
    ("P07", "M", "DefineToolOptions 新增 projectContent（在 tools/post-execute 策略前装入执行期内容）",
     "packages/core/tools/src/schema.ts",
     r"projectContent\?\(exec: Readonly<ToolExecution>, result: Readonly<ToolExecutionResult>\): ContentBlock\[\] \| undefined",
     "has"),
    ("V01", "M", "会话格式版本常量 = 4（0.1.7 起；0.1.5～0.1.6 为 3）",
     "packages/core/session/src/types.ts",
     r"export const SESSION_FORMAT_VERSION = 4\b", "has"),
    # 🔴 0.1.7-rc.1 的**最大破坏性变更**：整套设置机制重做（`settings` 服务换成 SettingsForms）。
    # 这一条此前在六维 diff 里被漏掉过 —— 漏的原因正是「只查手挑的几个包」，
    # 没做「按改动量排序扫全部包」。下面两条把**新事实**钉住（U11/U12），
    # 并用两条否定断言把**已移除的旧 API**钉住（X08/X09）。
    ("U11", "M", "settings 服务改为 SettingsForms（Config schema 派生表单）",
     "packages/settings/settings/src/index.ts",
     r"settings: SettingsForms", "has"),
    ("U12", "M", "设置写入带乐观并发码 SETTINGS_CONFLICT",
     "packages/settings/settings/src/index.ts",
     r"readonly code = 'SETTINGS_CONFLICT'", "has"),

    # ── 0.2.1-alpha.4 新增：插件兼容判定改读 `engines.dsh`（本区间唯一的破坏性变更）──
    # 判据来源 = 上游 docs/upgrade-guide/v0.2.1-alpha.3/plugin-engines-dsh/guide.zh.md。
    # 三条都做过**双向翻转实测**（old tree：E01/E02 STALE、E03 命中→STALE；new tree：全 HOLDS），
    # 比只跑 --selftest 更强 —— 空仓库自检只能证明「能失败」，翻转实测能证明「失败方向正确」。
    ("E01", "M", "插件兼容先读 engines.dsh：命中即单独判定，不再看 peer 范围",
     "packages/boot/app-boot/src/plugin-compatibility.ts",
     r"Object\.hasOwn\(engines, 'dsh'\)[\s\S]{0,220}?return satisfies\(runtimeVersion, range\) \? \{\} : \{ 'engines\.dsh': range \}",
     "has"),
    ("E02", "M", "IncompatiblePlugin 的拒绝理由字段为 requirements（不再是 peers）",
     "packages/boot/plugin-manager/src/types.ts",
     r"interface IncompatiblePlugin \{[\s\S]{0,200}?requirements: Record<string, string>", "has"),
    # E03 是**否定**断言。🔴 不能用裸关键词 `peers:` 判 —— 测试文件里 `peers: Record<string, string>`
    # 是**形参名**（`packages/boot/app-boot/tests/profile-resolution.spec.ts:2091`），裸搜会**假 STALE**。
    # 故把判定范围收紧到 **`IncompatiblePlugin` 接口体内**（硬规则 9：集合判定用区域，不用关键词）。
    ("E03", "N", "`peers` 字段已从 IncompatiblePlugin 接口体内移除",
     "packages", r"interface IncompatiblePlugin \{[^}]{0,300}?peers:", "not"),

    # ── 反面教材：这些「编造名」在源码中必须不存在（未命中 = HOLDS）───────
    ("X01", "N", "不存在名为 ui 的服务（同类方案 ctx.ui.request 属编造）",
     "packages", r"provide\(\s*'ui'\s*,", "not"),
    # 🔴 0.1.7-rc.1 复检修掉的一类**假 STALE**：裸键断言原先只写 `{ kind:`，
    # 而 `{ kind: 'workspace' }` 这种**上下文来源键**（`MessageSourceMap`，
    # 见 packages/context/session-reference/tests/session-reference.spec.ts）形状与 UI 插槽键相同。
    # 于是 X04 被一个**与 UI 插槽无关**的测试文件命中而误报。
    # 现在把三个裸键断言都收紧到**只认 UI 插槽的 kind 取值**（single|list|keyed）——
    # 这既是判据的正确边界，也符合「集合判定要用区域而非关键词」。
    ("X02", "N", "不存在裸 settings 插槽键（只有 settings.* 形式）",
     "packages", r"['\"]settings['\"]\s*:\s*\{\s*kind:\s*'(?:single|list|keyed)'", "not"),
    ("X03", "N", "不存在裸 status 插槽键",
     "packages", r"['\"]status['\"]\s*:\s*\{\s*kind:\s*'(?:single|list|keyed)'", "not"),
    ("X04", "N", "不存在裸 workspace UI 插槽键",
     "packages", r"['\"]workspace['\"]\s*:\s*\{\s*kind:\s*'(?:single|list|keyed)'", "not"),
    ("X05", "N", "webServer.register 不接受 router 回调（无 router.get/post 路由对象）",
     "packages", r"webServer\.register\(\s*\(router\)", "not"),
    ("X06", "N", "settings.plugin.item 不再作为插槽被声明（已整体改名为 plugins.item）",
     "packages", r"['\"]settings\.plugin\.item['\"]\s*:\s*\{\s*kind:\s*'(?:single|list|keyed)'", "not"),
    ("X07", "N", "conversation.session.header.leading 插槽已被移除（同族其余键仍在）",
     "packages", r"['\"]conversation\.session\.header\.leading['\"]\s*:\s*\{\s*kind:", "not"),
    ("X08", "N", "旧设置注册 API installSection 已整体移除（0.1.7-rc.1 起换 SettingsForms）",
     "packages", r"installSection", "not"),
    ("X09", "N", "旧设置类型 SettingsScope 已整体移除（客户端手写卡片族同批删除）",
     "packages", r"SettingsScope", "not"),
]

TEXT_SUFFIXES = {".ts", ".tsx", ".md", ".yml", ".yaml", ".json", ".js", ".mjs"}

# 否定性断言（expect='not'）的护栏：必须先证明「扫描面确实读到了语料」。
# 否则在空仓库/错路径上，所有「X 不存在」都会假通过 —— 这正是
# references/00-version-gate.md §9「一个不能失败的探针比没有探针更危险」的同一类失败。
# (检查 id) -> (相对路径, 该作用域内**必然存在**的护栏模式)
NEGATIVE_GUARDS: dict[str, tuple[str, str]] = {
    "X01": ("packages", r"provide\(\s*['\"]"),
    "X02": ("packages", r"['\"]conversation\.view['\"]\s*:\s*\{\s*kind:"),
    "X03": ("packages", r"['\"]conversation\.view['\"]\s*:\s*\{\s*kind:"),
    "X04": ("packages", r"['\"]conversation\.view['\"]\s*:\s*\{\s*kind:"),
    "X05": ("packages", r"webServer\.register\("),
    "X06": ("packages/client/ui-plugin-manager/src/client/slot-contract.ts",
            r"'plugins\.item': \{ kind: 'list'"),
    # X07 的护栏刻意取**同族仍存在**的兄弟键：若整个 header 家族都被删掉，护栏失效 → 断言结果无效，
    # 而不是假通过。（这正是「否定断言必须先证明扫描面读到了语料」的用法。）
    "X07": ("packages", r"['\"]conversation\.session\.header\.actions['\"]\s*:\s*\{\s*kind:"),
    # X08/X09 的护栏取**新设置服务本体**：若整个 settings 包被搬走/改路径，护栏失效 →
    # 断言结果无效（而不是「旧 API 不存在」被假通过）。
    "X08": ("packages", r"class SettingsForms extends Service"),
    "X09": ("packages", r"class SettingsForms extends Service"),
    # E03 的护栏取**新字段 `requirements` 所在的同一个接口体**：若该接口整体消失/改名，
    # 护栏失效 → 断言结果**无效**（而不是「peers 不存在」被假通过）。
    "E03": ("packages", r"interface IncompatiblePlugin \{[^}]{0,300}?requirements: Record<string, string>"),
}


def gather(root: Path, rel: str) -> str:
    """把 rel 指向的文件（或目录下所有文本文件）读成一个大字符串。"""
    target = root / rel
    if target.is_file():
        try:
            return target.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
    if not target.is_dir():
        return ""
    parts: list[str] = []
    for p in target.rglob("*"):
        if not p.is_file() or p.suffix not in TEXT_SUFFIXES:
            continue
        if "/node_modules/" in p.as_posix() or "/dist/" in p.as_posix():
            continue
        try:
            parts.append(p.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
    return "\n".join(parts)


def run(root: Path) -> list[tuple[str, str, str, str, bool]]:
    """返回 [(id, level, desc, path, ok)]。"""
    results = []
    cache: dict[str, str] = {}
    for cid, level, desc, rel, pattern, expect in CHECKS:
        if rel not in cache:
            cache[rel] = gather(root, rel)
        text = cache[rel]
        hit = re.search(pattern, text) is not None
        if expect == "has":
            ok = hit
        else:
            # 否定性断言：既要「没命中」，也要「护栏命中」（证明语料真的读到了）
            guard_rel, guard_pat = NEGATIVE_GUARDS[cid]
            if guard_rel not in cache:
                cache[guard_rel] = gather(root, guard_rel)
            guard_ok = re.search(guard_pat, cache[guard_rel]) is not None
            ok = (not hit) and guard_ok
        results.append((cid, level, desc, rel, ok))
    return results


def main() -> int:
    argv = sys.argv[1:]
    selftest = "--selftest" in argv
    args = [a for a in argv if not a.startswith("--")]
    # 默认写到**当前工作目录**，不写进 skill 目录（skill 目录可能只读，且不应被运行时产物污染）
    default_log = Path.cwd() / "_absorbed_claims.log"
    # 🔴 位置参数的「下标」在两种模式下不同：
    #   正向：args[0] = 仓库路径，args[1] = 日志路径
    #   自检：没有仓库参数，args[0] 就是日志路径
    # 早期实现统一写成 `args[1] if len(args) > 1`，导致 `--selftest <日志>` **静默忽略**日志参数、
    # 写回默认文件 —— 属「参数被吞掉但退出码仍为 0」的静默失败，已按模式分别取值。
    if selftest:
        log = Path(args[0]) if args else default_log
    else:
        log = Path(args[1]) if len(args) > 1 else default_log

    out: list[str] = []
    lines_ok = True

    if selftest:
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp)
            (fake / "packages").mkdir()
            (fake / "packages" / "nothing.ts").write_text("export {}\n", encoding="utf-8")
            res = run(fake)
            stales = [r for r in res if not r[4]]
            holds = [r for r in res if r[4]]
            out.append("=== 负向自检（对故意造错的空仓库跑同一张断言表）===")
            out.append(f"  总断言 {len(res)}  期望 STALE {len(res)}  实际 STALE {len(stales)}  HOLDS {len(holds)}")
            for cid, _lvl, _d, _p, ok in holds:
                out.append(f"  🔴 假通过: {cid} 在空仓库上也 HOLDS —— 断言过松，脚本不可信")
            lines_ok = len(holds) == 0
            out.append(f"  判定: {'PASS —— 断言表确实能失败' if lines_ok else 'FAIL —— 存在假通过'}")
    else:
        if not args:
            print("usage: verify_absorbed_claims.py <DSH_repo> | --selftest [log]")
            return 2
        repo = Path(args[0]).resolve()
        if not repo.is_dir():
            print(f"ERROR: 不是目录: {repo}")
            return 2
        res = run(repo)
        holds = [r for r in res if r[4]]
        stales = [r for r in res if not r[4]]
        out.append(f"=== 正向核验 ===  repo = {repo}")
        out.append(f"  总断言 {len(res)}  HOLDS {len(holds)}  STALE {len(stales)}")
        out.append("")
        for cid, lvl, desc, rel, ok in res:
            mark = "HOLDS" if ok else "STALE"
            out.append(f"  {mark}  {cid}  [{lvl}] {desc}")
            if not ok:
                out.append(f"          ← 未在 {rel} 中命中预期模式")
        out.append("")
        lines_ok = len(stales) == 0
        out.append(f"  判定: {'PASS —— 吸收的事实对当前源码全部成立' if lines_ok else f'FAIL —— {len(stales)} 条不成立，不要照抄相关文档'}")

    log.write_text("\n".join(out) + "\n", encoding="utf-8")
    return 0 if lines_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
