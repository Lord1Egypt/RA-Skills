# apm-performance-analysis

腾讯云 APM 性能分析 Skill，通过腾讯云官方 SDK 的 `ApmClient.SendMCPMessage` 接口连接 APM MCP Server，提供业务系统查询、调用链追踪、火焰图、Span 耗时分析等能力，结果以 Markdown 在对话中直接呈现。

## 基本信息

| 项目 | 内容 |
|------|------|
| **名称** | apm-performance-analysis |
| **版本** | 1.0.5 |
| **作者** | 腾讯云 APM 团队 |
| **依赖** | Python 3.8+（官方 SDK 已内嵌，零第三方依赖） |

## 适用场景

腾讯云 APM 应用性能分析：

- 业务系统概览查询：查看应用、实例与整体健康度
- 调用链追踪：按 TraceID 还原完整调用链路
- 火焰图分析：定位热点方法与耗时分布
- Span 耗时分析：按接口 / 服务 / 时间维度拆解耗时
- 性能瓶颈定位：结合错误率、慢调用与调用关系给出优化建议

## 功能特性

- 通过 `ApmClient.SendMCPMessage` 接入 APM MCP Server，工具能力由服务端动态发现
- 支持 `ping` 连通检测、`tools/list` 工具发现、`tools/call` 工具调用
- 凭证通过 shell 环境变量配置，TC3-HMAC-SHA256 自动签名，密钥不出本地
- 内嵌腾讯云官方 Python SDK v3.1.93，无需虚拟环境与 pip 安装
- 错误日志脱敏落盘（权限 `600`，不记录密钥），支持自定义日志目录
- 支持移动端远程使用，全流程不触发 IDE 确认弹窗

## 快速开始

### 1. 安装依赖

脚本使用内嵌的腾讯云官方 SDK，**无需安装任何第三方包**，直接运行即可：

```bash
python3 --version   # 需 Python 3.8+
```

### 2. 配置凭证

本 Skill 通过 shell 环境变量读取凭证，不使用 `.env` 文件。

| 配置项 | 环境变量 | 必填 | 默认值 | 说明 |
|--------|----------|------|--------|------|
| SecretId | `TENCENTCLOUD_SECRET_ID` | ✅ 是 | — | 腾讯云 API 访问密钥 ID |
| SecretKey | `TENCENTCLOUD_SECRET_KEY` | ✅ 是 | — | 腾讯云 API 访问密钥 Key |
| Endpoint | `APM_API_ENDPOINT` | 否 | `apm.tencentcloudapi.com` | API 端点，内网可切换为 `apm.ap-guangzhou.tencentcloudapi.woa.com` |
| 日志目录 | `APM_ERROR_LOG_DIR` | 否 | `./logs/` | 错误日志输出目录 |

#### 如何获取 Secret ID 和 Secret Key

前往 👉 [腾讯云 API 密钥管理](https://console.cloud.tencent.com/cam/capi) 获取（建议创建最小权限子账号，避免使用主账号密钥）。

#### 写入 shell 配置文件（永久生效）

```bash
echo 'export TENCENTCLOUD_SECRET_ID="your-secret-id"' >> ~/.zshrc
echo 'export TENCENTCLOUD_SECRET_KEY="your-secret-key"' >> ~/.zshrc
source ~/.zshrc
```

> 🔒 密钥仅存在于用户的 shell 配置文件中，不会写入任何项目文件或日志。**切勿**将密钥硬编码在代码或对话中。

#### 切换内网 Endpoint（可选，仅腾讯内网）

```bash
echo 'export APM_API_ENDPOINT="apm.ap-guangzhou.tencentcloudapi.woa.com"' >> ~/.zshrc
source ~/.zshrc
```

### 3. 使用方式

#### 方式一：直接调用 Python 脚本

```bash
# 检测连通性
python3 scripts/apm_mcp_client.py ping

# 列出 MCP Server 提供的全部工具
python3 scripts/apm_mcp_client.py list-tools --output json

# 调用指定工具
python3 scripts/apm_mcp_client.py call-tool \
  --name DescribeApmOverview \
  --args '{"start_time":"1744786829","end_time":"1744787429","region":"ap-beijing"}'
```

#### 方式二：通过 Skill 调用

在 IDE 中直接描述分析需求，例如：

```
查看 APM 应用 my-app 最近 3 小时的慢调用链路
```

## 命令行参数

### 全局参数

| 参数 | 必填 | 说明 |
|------|------|------|
| `--secret-id` | 否 | 覆盖环境变量 `TENCENTCLOUD_SECRET_ID` |
| `--secret-key` | 否 | 覆盖环境变量 `TENCENTCLOUD_SECRET_KEY` |

### 子命令

| 子命令 | 参数 | 说明 |
|--------|------|------|
| `ping` | — | 检测 MCP Server 连通性 |
| `list-tools` | `--output table\|json` | 列出工具，默认 `table` |
| `call-tool` | `--name <tool>`（必填）、`--args '<json>'`、`--output text\|json` | 调用工具，`--args` 默认 `{}`，JSON dict 自动转换为 `APMKVItem` 列表 |

## 输出行为

- `ping`：输出连通性结果与 `RequestId`，失败时返回非 0 退出码
- `list-tools`：默认以表格展示工具名、描述、参数（类型 / 必填 / 说明）；`--output json` 输出原始工具列表
- `call-tool`：默认美化输出工具返回内容；`--output json` 输出完整结果 JSON
- 调用失败：错误摘要输出到终端，完整错误（错误码、`RequestId`、堆栈）写入 `./logs/apm_error.log`，文件权限 `600`

```text
工具调用结果: DescribeApmOverview [成功]
RequestId: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
------------------------------------------------------------
{ ... 工具返回的业务数据 ... }
------------------------------------------------------------
```

## 使用示例

### 示例 1：连通性检测

```bash
python3 scripts/apm_mcp_client.py ping
```

### 示例 2：发现可用工具

```bash
python3 scripts/apm_mcp_client.py list-tools --output json
```

### 示例 3：查询应用概览

```bash
python3 scripts/apm_mcp_client.py call-tool \
  --name DescribeApmOverview \
  --args '{"start_time":"1744786829","end_time":"1744787429","region":"ap-beijing"}' \
  --output json
```

### 示例 4：切换内网 Endpoint 后调用

```bash
export APM_API_ENDPOINT="apm.ap-guangzhou.tencentcloudapi.woa.com"
python3 scripts/apm_mcp_client.py ping
```

## 目录结构

```
apm-performance-analysis/
├── SKILL.md              # Skill 定义文件（运行时加载）
├── manifest.yaml         # Skill 清单（机器可读，版本权威源）
├── README.md             # 使用说明与版本记录
├── requirements.txt      # Python 依赖说明
├── references/           # Skill 子文档（按需查阅，不随主 prompt 加载）
│   ├── README.md
│   ├── interaction_guide.md      # 工具调用交互规范与展示格式
│   ├── credential_guide.md       # 凭证配置与安全规则
│   ├── cloud_api_guide.md        # SendMCPMessage 接口详情
│   ├── error_log_guide.md        # 错误日志格式与排错
│   └── mobile_compat_guide.md    # 移动端兼容强制规则
└── scripts/
    ├── apm_mcp_client.py         # 云 API 客户端（ping / list-tools / call-tool）
    ├── venv_manager.py           # 脚本运行器（向后兼容）
    └── tencentcloud/             # 内嵌腾讯云官方 Python SDK v3.1.93
```

## 版本管理

遵循语义化版本（Semantic Versioning），格式为 `MAJOR.MINOR.PATCH`，版本号以 `manifest.yaml` 为准。

- **v1.0.5** (2026-11-06)
  - 完成 CSIG Skill 标准化改造，作为标准化后的首个版本
  - 新增 `manifest.yaml`（结构化元数据、版本权威源）
  - 新增 `README.md`、`requirements.txt`、`references/README.md`
  - `SKILL.md` frontmatter 的 `description` 与 `manifest.yaml` 对齐
- **v1.0.4** — 标准化前版本（基线），无 `manifest.yaml` / `README.md` / `requirements.txt` / `references/README.md`
  - 功能与 v1.0.5 一致，仅元数据与工程结构未按 CSIG 规范组织

## 维护团队

- **Owner**: 腾讯云 APM 团队

## 相关文档

- [腾讯云 APM 产品文档](https://cloud.tencent.com/document/product/683)
- [腾讯云 API 密钥管理](https://console.cloud.tencent.com/cam/capi)
- 内部实现文档：见 `references/` 目录各 `.md` 文件
