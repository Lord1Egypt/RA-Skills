---
name: mearl-provider-creator
description: Use when/适用于：用户希望将云浏览器、真机、外部浏览器平台或已有控制 SDK 接入 Mearl Browser Provider，或要求审计、升级已有 Provider。不用于普通页面操作、设备模拟，或只是安装和使用现成 Provider。
version: "3.16.0"
metadata:
  argument-hint: '<浏览器平台、SDK 或已有 Provider，以及期望接入的能力>'
---

# Mearl Provider Creator

把外部浏览器平台或控制 SDK 转化为可安装、可观测、可验证的 Mearl Browser Provider。新建或实质修改前先读 [Provider 契约](./references/provider-contract.md)，再以目标项目实际解析的 `@mearl/provider` 包导出类型与随包文档为准（不使用仅存在于未发布源码中的内部接口）。

## 输入与产物

- 从 SDK、API 文档、现有包或 Provider 目录推导 Provider ID、包名、目标目录、生命周期语义、控制方式、支持的 action 与输入 schema。
- 已有 Provider 在原目录增量修改并保留用户可见的 Provider ID、输入字段与实例语义（除非平台契约或用户要求不兼容变更）。新建时遵从指定目录，否则按工作区现有布局选不冲突位置（无法唯一确定再询问，不预设 monorepo 或固定父目录）。
- 默认产出独立 npm 包（含 `package.json#mearl.provider`、Provider runtime、必要 SDK adapter 与测试），不添加占位实现或无关文档。

## 工作流

1. **确认能力边界**：核查目标 SDK/Provider 的包结构、版本、生命周期 API 与凭据来源；无法从代码或官方文档确认的能力不得声明。
2. **建模状态与 Schema**：按 [Provider 契约](./references/provider-contract.md) 设计实例状态、control、归属、持久化策略与允许操作（不用单一 `connected` 布尔值隐藏配对/停止/失联）；对齐 `browserType.inputSchema`、`configuration.inputSchema` 与 `help`。
3. **实现 Runtime**：优先从 `package.json#mearl.provider` 读取单一事实源 descriptor；实现 `BrowserProviderDefinition`（仅 `control.kind: "provider"` 实现 `handleAction`，且只声明已端到端验证的 capability）。
4. **发布快照**：在 server 启动后及每次可观察状态变化后（含轮询或 SDK 事件）通过 `server.updateBrowsers()` 发布完整快照（仅实现 `listBrowsers` 不会自动更新宿主 `browser_list`）。
5. **实现约束**：
   - `providerId` 用稳定 kebab-case（不与 `local` 冲突）；关闭、释放（`detach`）、删除持久化数据（`deleteData`）与同步 Cookie 语义严格区分。
   - 进程退出时关闭本地 server、连接与计时器，除非平台契约明确要求，不得把退出信号等同于关闭/释放/删除远端资源。
   - 外部 CLI、系统服务或非 npm 运行环境由显式幂等 `setup`（与只读 `doctor`）准备，加载与帮助阶段不得静默安装。
6. **验证与交付**：
   - 用目标包所在工作区的包管理器跑单测、typecheck 和 build（确认 `entry` 被打包且能独立解析运行时依赖，不靠宽化类型掩盖契约错）；按 [验证矩阵](./references/provider-contract.md#验证矩阵) 验证。
   - 仅在包已发布到可访问源时执行 Mearl 安装验证，**不擅自发包、创建计费资源、扫码配对或删除持久化数据**（需此类步骤时停下请用户介入）。
   - 交付路径、控制方式、生命周期与 action、安装/调用示例、验证结果及待人工完成的端到端步骤，不把“编译通过”表述为“平台接入已验证”。
