# Mearl Browser Provider 契约

实现 Provider 或评审状态、控制、生命周期和安全边界时读取。完整 TypeScript 类型以目标项目实际解析的 `@mearl/provider` 版本为准（不假定源码位于固定目录）。

## 包元数据

在 `package.json#mearl.provider` 声明 `providerId`、`name`、`protocolVersion`（当前 Socket 协议 3）、`entry`（发布包内真实产物）和 `browserType`。manifest 与 runtime descriptor 必须一致——建议从 `package.json` 单一事实源读取并填充，避免发布时遗漏同步。管理消息按 `browser_providers`（`configure`/`launch_form`）与 `browser_instances`（`start`/`detach`）分组，协议升级需重编、重注册并重启进程（不保留旧别名）。

```json
{
  "name": "@example/mearl-provider-device",
  "version": "1.0.0",
  "type": "module",
  "mearl": {
    "provider": {
      "providerId": "example-device",
      "name": "Example device provider",
      "protocolVersion": 3,
      "entry": "./dist/runtime.js",
      "browserType": {
        "name": "Device",
        "help": ["Pair a device, then use its browserId."],
        "inputSchema": {
          "type": "object",
          "properties": { "code": { "type": "string", "title": "Pairing code" } }
        }
      }
    }
  }
}
```

- `browserType.inputSchema` 描述 `browser_manage.providerOptions`，自有配置放 `browserType.configuration.inputSchema`；含凭据字段标记 `secret`，仅当次使用不回流实例列表。
- 构建后的 `entry` 须能从安装目录独立启动（打包 `@mearl/provider` 或声明真实运行时依赖，不依赖开发工作区提升）。外部依赖缺失时返回可执行的 `setup` 命令与路径覆盖方式。

## 状态与控制

| `status` | 语义 | 常规 action |
| --- | --- | --- |
| `connected` | 实例运行且控制通道可用 | 按 capability 允许 |
| `pairing` | 已创建，等待扫码或外部配对 | 不可用 |
| `running_disconnected` | 外部资源运行中，控制链路未建或中断 | 不可用 |
| `stopped` | 持久化资源保留但未运行 | 不可用 |

- `control` 独立于状态：`provider`（经 `handleAction` 执行，必声明 `actions` 与 `screenshot` capability）、`host`（宿主经 Extension/CDP 控制，不实现 `handleAction`）、`none`（配对/失联/停止）。
- 仅 `connected` 且控制可用时执行常规 action。动作清单用显式已实现白名单（不用 SDK 全量减排除项），避免依赖升级误声明未实现能力。

## 资源、传输与生命周期

- **入口与会话**：`browserType.openOperations` 声明实例入口（默认 `["launch"]`，支持 `attach`，首项为默认）。控制会话由 Mearl 统一管理，`handleAction` 只处理目标实例与普通动作。
- **上传与下载**：按 `capabilities.actions` 中的 `page_upload`/`page_download` 声明。`page_upload` 接收执行宿主 `filePaths`；`page_download` 接收 `{ tabId, trigger, url?, timeout? }`，先监听下载再点击，返回 `ProviderDownloadResult`（`{ filename, filePath, action, owned? }`，`filePath` 须为本地 Provider 进程宿主绝对路径，`owned: true` 允许 Mearl 导入后清理；超时或来源不明直接报错，不重复点击）。
- **实例元数据与操作映射**：
  - `ownership`：`owned`（管理生命周期）\| `attached`（接入已有资源）；`persistence`：`ephemeral` \| `persistent`（临时实例不得伪装为可恢复资源）。
  - `operations` 只声明当前真实允许且已实现的操作：`start`、`detach` 对应同名方法，`access` 对应 `getAccess`，`close` 与 `deleteData` 均走 `close`（以 `request.deleteData: true` 区分）；`close`/`detach`/`deleteData` 三者不得互相替代。
  - `references` 为稳定资源标识，`details` 为可展示非敏感 JSON（不含凭据）；临时访问地址仅经 `getAccess` 返回并标记 `sensitive: true`。
- **Socket 与超时**：转发须正确处理跨分块 UTF-8 帧并有界缓冲；仅请求尚未发送时的断连可自动重连重试，已发送请求的超时/断连/业务失败不得重放。适配器等待预算须覆盖长等待、文件传输与持久化关闭，不硬截断在固定 2 分钟。

## Runtime 骨架

```ts
import { createProviderServer, type BrowserProviderDefinition } from '@mearl/provider';

const baseDefinition = {
  descriptor: { providerId: 'example-device', name: 'Example device provider', version: '1.0.0' },
  browserType: { name: 'Device', inputSchema: { type: 'object', properties: {} } },
  listBrowsers: () => adapter.list(),
  launch: (options, context) => adapter.launch(options, context),
  close: (request, context) => adapter.close(request, context),
  handleAction: actionContext => adapter.dispatch(actionContext),
} satisfies BrowserProviderDefinition;

let server: ReturnType<typeof createProviderServer>;
const publish = async () => server.updateBrowsers(await baseDefinition.listBrowsers());
const definition: BrowserProviderDefinition = {
  ...baseDefinition,
  launch: async (options, context) => { const b = await baseDefinition.launch(options, context); await publish(); return b; },
  close: async (request, context) => { const r = await baseDefinition.close(request, context); await publish(); return r; },
  handleAction: async context => { try { return await baseDefinition.handleAction(context); } finally { await publish(); } },
};
server = createProviderServer({ definition });
await server.start();
await publish();
```

`launch` 须返回合法 `ProviderBrowser`，`listBrowsers` 在创建/配对/失联/停止/关闭后反映真实终态；任何异步状态变更均须调用 `publish()` 更新宿主快照。

## 验证矩阵

| 层级 | 必须证明 |
| --- | --- |
| 静态 | manifest 与 descriptor 一致，schema、状态、operation 与 capability 通过 Runtime 校验 |
| 单测 | 创建、列表、快照发布时机、状态转换、拒绝未声明 action、关闭与敏感信息边界 |
| 包 | typecheck 与 build 通过，发布包包含 `entry` 且不依赖开发工作区解析 |
| 安装（包已发布时） | `mearl <providerId> --help` 可读，`browser_manage` 与 `browser_list` 语义一致 |
| 端到端 | 一个真实 action 返回可核对结果，关闭/释放后外部资源达预期终态 |

未发布包时将安装层标为未验证；涉及计费云资源、扫码配对或删除持久化数据时须用户明确授权。
