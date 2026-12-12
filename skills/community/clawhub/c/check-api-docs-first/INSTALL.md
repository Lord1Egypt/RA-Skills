# Check API Docs First - 安裝與選配指南

## 關於此技能

`check-api-docs-first` 強制 AI 在撰寫第三方 API、SDK 或框架整合程式碼前，先核對專案鎖定版本並查閱對應版本的官方文件，避免過時語法與幻覺方法。

> **開箱即用**：本技能**不強制依賴**任何特定 MCP。即使沒有安裝 Context7，AI 仍會自動依序降級使用本地型別定義（`.d.ts`）與 Web Search 查閱官方文件；安裝 Context7 MCP 則可大幅提升查詢精準度與速度。

## 包含內容

```text
check-api-docs-first/
├── SKILL.md     # 主 workflow（由 AI Agent 載入）
└── INSTALL.md   # 本安裝與選配指南
```

---

## 安裝技能

### 方式一：透過 Skills CLI（推薦）

```bash
npx skills add cowcfj/workhorse-ai-skills
```

### 方式二：手動複製到本機技能目錄

```bash
# 全域安裝（依你使用的 Agent 調整目錄）
cp -r check-api-docs-first ~/.agents/skills/

# 或專案專屬安裝
mkdir -p .agents/skills
cp -r check-api-docs-first .agents/skills/
```

---

## 選配：安裝 Context7 MCP（強烈推薦）

[Context7](https://github.com/upstash/context7) 是專為 AI Coding Agent 設計的官方文件 MCP 伺服器，能即時拉取指定版本的函式庫文件與範例。以下為常見接入方式（API Key 可於 [context7.com](https://context7.com) 取得，完整與最新設定請以 [Context7 官方文件](https://github.com/upstash/context7) 為準）：

### 方式 A：遠端 HTTP MCP（免本機 Node 環境）

在支援 Remote HTTP MCP 的 Agent 設定檔中加入：

```json
{
  "mcpServers": {
    "context7": {
      "type": "http",
      "url": "https://mcp.context7.com/mcp",
      "headers": {
        "Authorization": "Bearer YOUR_API_KEY"
      }
    }
  }
}
```

### 方式 B：本機 `npx`（Stdio）

適用 Cursor、Cline、VS Code 等支援標準 `mcpServers` 設定的用戶端：

```json
{
  "mcpServers": {
    "context7": {
      "command": "npx",
      "args": ["-y", "@upstash/context7-mcp", "--api-key", "YOUR_API_KEY"]
    }
  }
}
```

### 方式 C：Claude Code CLI

```bash
# 本機 stdio 模式
claude mcp add --scope user context7 -- npx -y @upstash/context7-mcp --api-key YOUR_API_KEY

# 或遠端 HTTP 模式
claude mcp add --scope user --header "Authorization: Bearer YOUR_API_KEY" --transport http context7 "https://mcp.context7.com/mcp"
```

### 驗證是否生效

設定完成後重啟 Agent session，確認工具清單中出現 Context7 的文件查詢工具（如 `resolve-library-id`、`query-docs`）即可開始使用。

---

## 其他可選配工具

- **程式碼範例搜尋**：如 `exa-code` 等 MCP，可用於補充官方文件以外的真實專案範例（本技能的 Step 3 為選用步驟，未安裝不影響運作）。
- **知識庫／記憶 MCP**：若環境有掛載 Knowledge Graph 類 MCP，可在 Step 5 記錄版本差異與踩坑筆記；未安裝時 AI 會直接於回覆中提醒。
