# Mearl Skill 插件规范

编写可复用脚本时读取。插件随 Skill 分发，支持现有 Node 运行时（注册需 Node.js >= 20.18.0）或本机 `python3 >= 3.9`（Mearl 不安装 Python 或 `pip install`，自定义解释器用绝对路径 `MEARL_PYTHON`），无需单独发 npm 包或维护 manifest。

需要扩展界面时另读 [工具箱页面规范](./toolbox-ui.md)；需要 `pageRuntime`、后台模型、`stateStorage`、`taskRecovery` 或大资源分块时另读 [页面运行时与后台宿主能力](./plugin-runtime.md)。

## 入口与注册

入口为 `scripts/main.mjs`（优先）或 `scripts/main.py`，导出 `register(app)`。入口只负责元信息（可选 `name`、`description`、`defaultCommand`）、依赖组装与命令注册，复杂业务、校验、编排与本地 I/O 拆到同目录模块（避免循环依赖）；注册阶段不调浏览器、不读写业务数据。

```js
export const name = 'example'; // 可选，缺省取 Skill 目录名
export const description = '读取和管理示例内容'; // 可选

export default function register(app) {
  app.command('read <url>', async ({ url, expectJson }, context) => {
    context.progress(`正在读取 ${url}`);
    const res = await context.request(url, { expectJson });
    return res.body;
  }, {
    description: '读取内容',
    args: {
      expectJson: { type: 'boolean', default: false, description: '解析并校验 JSON 响应' },
    },
  });
}
```

- **单层默认命令（`defaultCommand`）**：JS 插件可导出 `defaultCommand` 指向已注册的公开命令（不能指向 Toolbox 或 `pageRuntime` 专用命令），提供单层 CLI 入口（如 `mearl sample_request https://example.com` 或 `--payload '{"url":"..."}'`）；SDK 和 MCP 仍使用标准 `{ command, input }`。插件名以小写字母开头，支持小写字母、数字、短横线和下划线，不占内置命令。
- **声明式参数 Schema**：`app.command` / `toolboxCommand` / `runtimeCommand` 可传选项对象 `{ description, examples, args, allowUnknown }`（或第 5 参数 `schema`，Python 传 `schema={...}`）。`args` 支持 `type`（`string`/`number`/`integer`/`boolean`）、`required`、`default`、`enum`、`min`/`max`、`description`；声明后由宿主统一做类型转换、默认值、范围/枚举校验、拒绝未知字段，并自动渲染到 `mearl <plugin> --help`。
- **Python 入口**：导出模块级 `name`/`description` 与 `register(app)`（支持 `@app.command("read <url>", description="...", schema={...})` 或普通/async handler），`app.invoke` 为同步调用且返回已解析 JSON；第三方依赖须已存在于所选解释器，业务日志不写 stdout。
- **本地试跑与注册**：开发调试阶段可用 `mearl plugin run <目录或入口文件> [command] [args...]` 直接在本地 CLI 试跑（不注册，不暴露给 MCP/SDK/工具箱）。正式注册用 `npx @mearl/setup plugin <path>`（支持目录或入口文件；插件名优先取 `name` metadata，覆盖名兼容 `plugin <name> <path>`）。生成的 `SKILL.md` 只需在必要处写明注册命令，无需重复抄写通用宿主选项（`--browser`/`--timeout`/`--payload` 由 `mearl <plugin> --help` 与核心 guide 承载）。单独健康检查用 `mearl <name> --version`（退出码 0 输出 `SKILL.md` `version` 或 `unknown`，异常退出码 2，不连浏览器）。
- **安装与卸载**：需连同源码安装时，仅在 `SKILL.md` 顶层声明 `install: { description, command: "npx @mearl/setup plugin install owner/repo --skill <name>" }`（交给当前 preset 指定的 Skills 管理器全局安装并注册，正文不重复安装命令）。入口源码原地修改对下次 CLI 调用生效，换路径或导入模块导出元数据变化时重新注册。卸载用 `npx @mearl/setup plugin uninstall <name>`（全局安装先调当前 Skills 管理器移除再清注册；手工路径仅解除注册不删源码）。

## 调用形式与多端共享

```bash
mearl example read "https://example.com"
mearl example --payload '{"command":"read","input":{"url":"https://example.com"}}'
```

- `app.command(signature, handler, description?, examples?)`：`<name>` 必填、`[name]` 可选、末尾 `<names...>`/`[names...]` 为数组。CLI 业务选项统一 `--kebab-case`（由 `@mearl/client` 自动映射为驼峰 `input`），复杂类型或与宿主选项（`browser`/`timeout`/`output`）重名字段用 `--payload`。三者进入同一 handler，同字段不可重复传，`--payload` 不与前两者混用；handler 应拒绝未知字段并自行校验枚举、范围、互斥项与危险环境。
- **SDK 与 MCP 共享**：SDK 用 `invokePlugin(name, { command, input }, options?)`；MCP 统一走固定工具 `plugin_invoke`（`plugin`/`command`/`input`/可选 `browser`/`timeoutSec`），仅用已注册名或当前 preset 按需目录已声明并通过来源检查的插件（不接收调用方入口路径），不为每个插件建独立 MCP 工具。

## 注入能力、输出与边界

- **`context` 上下文与站点助手**：handler 第二参数 `context` 提供只读 `identity`（`invocationId`/`host.hostId`/`host.epoch`/`source`/`plugin`/`parentInvocationId`，`source` 不授权限）、`invoke`、`progress`、`signal`（Python 用 `context.signal.throw_if_aborted()`），以及内置站点助手：
  - `context.request(url, options?)`：封装 `send_request`、HTTP 状态校验、JSON 解析与 HTML 登录页诊断，并在非工具箱模式下自动处理一次 `DOMAIN_PERMISSION_REQUIRED`（仅限 `requestDispatched === false` 且域名匹配）。
  - `context.withTab(target, fn)`（Python 为 `with context.with_tab(target) as tab:`）：按域名复用或打开标签页、自动透传 `sessionId`/`browserId`、在非工具箱模式下自动处理单次域权限申请与授权后 origin 防漂移复核，提供 `tab.invoke()` / `tab.eval()` / `tab.request()`，可选 `closeOnExit` 仅关闭新建标签页。
  上下文仅在本次执行期间有效；取消后应停止后续批次并中断本地操作。后台命令跑在独立执行器中，跨命令资源不可依赖模块内存。
- **`app.invoke` 与 `app.progress`**：调浏览器 action 传 action 参数；调其他插件传 `app.invoke('plugin-name', { command, input })`（继承宿主选项、拒绝循环依赖；preset 按需目录声明的插件缺失时可安装后重试一次）。`app.progress` 仅在 handler 执行期间上报非空进度（JS 支持 `{ message, data }` 供工具页识别阶段，CLI 仅输出 `message`）。
- **输出、路径与错误**：返回字符串输出文本，对象/数组输出 JSON（`success: false` 完整输出且 CLI 退出码 1）；宿主支持 `--compact` 与 `--output`。脚本不直接写 stdout/stderr、不主动 `exit`、不改 cwd；命令行路径按调用 cwd 解析，随 Skill 资源用 `new URL('./res', import.meta.url)` / `Path(__file__).with_name('res')`。`action.success === false` 时 `app.invoke` 抛错；HTTP 与业务成功信号由业务模块检查。工具箱宿主自动处理浏览器域权限申请并重试一次（未获准时 JS 可按 `code='DOMAIN_PERMISSION_REQUIRED'` 且 `requestDispatched=false` 保留任务，网络/业务失败与 `run_actions` 不自动重放）。
- **对外命令边界**：任务、模型、状态与页面属内部宿主能力，对外只注册业务命令（如 `translate start/state/stop`），不包装 `tab_list` 等无业务含义的通用命令，也不要求调用方理解分块、缓存集合或页面实例协议。
- **状态存储取舍**：纯 UI 草稿/选择放浏览器内存；sandbox 页不假定可用 `localStorage`/IndexedDB/`chrome.storage`；仅确有业务记录、后台执行、安全重试或传输暂存需求才用 Node 存储并说明保留与清理策略。

## 验证

- 验证默认/自定义入口注册、`--help` 不调浏览器、位置参数与 `--payload` 等价、写操作目标校验/单次提交/回查/失败处理。
- 遵循目标项目已有测试布局（无项目约定时在临时目录验证，不把开发测试随 Skill 分发）；可向 `register(app)` 注入假 `app` 脱离浏览器单测业务逻辑。
