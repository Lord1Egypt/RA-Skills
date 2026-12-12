# 配置指引（给用户看）

自检发现缺项时，把对应小节**原样**发给用户。不同 AI 客户端的设置界面不一样，这里只写各家通用的配置内容；界面入口以客户端自己的文档为准。

---

## 一、高德地图 MCP（必需）

用于景点坐标、天气、路线、导航链接和高德行程卡。需要一个免费的高德 Key。

### 申请 Key

1. 打开高德开放平台控制台 https://console.amap.com/dev/key/app ，登录并完成开发者认证（个人认证即可）。
2. 「应用管理」→「创建新应用」，名称随意，比如"旅行规划"。
3. 在该应用上点「添加 Key」，**服务平台选「Web 服务」**，提交后复制 Key。

### 添加到 AI 客户端

在客户端的 MCP 设置里添加一个远程（Streamable HTTP）服务，大多数客户端接受下面这种 JSON 配置：

```json
{
  "mcpServers": {
    "amap-maps": {
      "type": "streamableHttp",
      "url": "https://mcp.amap.com/mcp?key=你的Key"
    }
  }
}
```

- 有的客户端把 `type` 写作 `http` 或 `streamable-http`，按客户端文档填。
- 必须用高德官方托管地址 `https://mcp.amap.com/mcp`：导入高德行程卡的工具只有托管版提供。
- 保存后如果客户端要求确认或信任该服务，选允许。能看到 `maps_weather`、`maps_text_search` 等工具就配好了。

常见问题：

- 连接失败：检查 Key 是否完整、服务平台是不是「Web 服务」。
- 报 `INVALID_USER_KEY`：Key 填错或已删除，回控制台重新复制。
- 偶尔报 `CUQPS_HAS_EXCEEDED_THE_LIMIT`：免费 Key 有并发限制，稍等再试，不用改配置。

---

## 二、路程费用 Key（规划行程需要）

高德 MCP 不返回高速费、打车费和公交票价，本技能用 `scripts/route_cost.py` 直接查高德官方接口，它**只从环境变量 `AMAP_WEB_KEY` 读取 Key**。

建议单独再建一个「Web 服务」Key 专门给它用（也可以用同一个），这样任何一个泄露都能单独删除，不影响另一个。

把 Key 设为 AI 客户端执行命令时能读到的环境变量。不要写进项目文件，也不要在对话里贴出 Key。

**macOS（推荐存进钥匙串，磁盘上没有明文）**

```bash
# 存入钥匙串（只做一次，执行时会提示输入 Key）
security add-generic-password -a "$USER" -s amap-web-key -w
# 在 ~/.zshenv 里加一行，每个 shell 启动时从钥匙串取出
echo 'export AMAP_WEB_KEY="$(security find-generic-password -a "$USER" -s amap-web-key -w 2>/dev/null)"' >> ~/.zshenv
```

**Linux**：用 `secret-tool store --label=amap-web-key service amap-web-key` 保存，再在 shell 配置里加
`export AMAP_WEB_KEY="$(secret-tool lookup service amap-web-key)"`。

**Windows**：`setx AMAP_WEB_KEY "你的Key"`（存在用户环境变量里，重开终端生效）。

也可以直接在客户端的环境变量设置里填 `AMAP_WEB_KEY`。从桌面图标启动的客户端不一定读取 shell 配置文件，配好后让我运行一次 `route_cost.py --check` 确认。

---

## 三、同程程心（可选）

用于机票、火车票、酒店、门票的实时价格和预订链接。本技能已内置同程官方查询脚本，不用另装技能。不可用时也能规划，票价和房价改由高德和网络搜索查询，结果条数和准确度会差一些。

1. **没有 `node`**：安装 Node.js 18 或更高版本（https://nodejs.org ，macOS 也可以 `brew install node`），装好后终端里 `node -v` 能看到版本号即可。
2. **试用额度用完、Key 无效或 HTTP 401**：在同程旅行 App 或小程序里搜索「程心激活码」申领 Key，设为环境变量 `CHENGXIN_API_KEY`，设置方式和第二节的 `AMAP_WEB_KEY` 相同（把变量名换掉）。之前设过的 Key 失效时换成新的，或者删掉这个变量改回试用额度。

---

配好后**新开一个对话**再提需求（多数客户端不会给已打开的对话加载新工具），或者在当前对话回复「好了」让我重新自检。
