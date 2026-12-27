# maliang-deai — 5 场景通用去 AI 味 Skill / Fact-Lock v2 / MCP Server

[English README](./README.md) · [SKILL.md](./SKILL.md) · [OpenAPI 3.0 规范](./openapi.yaml) · [去 AI 味 API 文档](https://maliangwriter.com/developers/de-ai/)

**`maliang-deai` v0.2** 是一套面向 **小说作者、学生/科研写作者、公众号/小红书运营与开发者** 的开源本地优先去 AI 味套件，包含标准 Agent Skill、零依赖 Python CLI、独立 TypeScript MCP Server（9 个工具，零 Python 依赖）与 OpenAPI 3.0 规范。

支持 **腾讯 WorkBuddy（SkillHub）、OpenClaw（ClawHub）、Claude Code、Cursor、Codex、Cherry Studio、Trae、扣子（Coze）与 Dify**。

---

## 不止服务小说：5 大文体 Profile + 专属 Fact-Lock v2 事实锁

| 场景 Profile (`--mode`) | 适用人群 | 本地特征规则（自动避开语法误伤） | **专属 Fact-Lock v2 校验锁（防改坏事实）** |
|---|---|---|---|
| **`fiction`** 小说/网文/剧本 | 网文作者、短剧编剧 | 对白/旁白分离、中文 5 类具体细节腔聚集密度、英文套话聚集、人名过滤后的局部复读 | 阿拉伯/中文数字、英文专名、对白引号对数 |
| **`article`** 公众号/知乎/博客 | 自媒体、专栏作者 | 空泛开场、机械连接词、大词堆叠、总分总结论壳 | 数字、URL、Markdown 标题层级、英文专名 |
| **`academic`** 学术论文/作业/综述 | 学生、科研写作者 | 空洞断言、过度套话（**自动遮罩 `[1]`/`(Author, 2024)` 引用、LaTeX 公式与参考文献行**） | 引用编号/DOI/图表编号、LaTeX 公式 `$...$`/`$$...$$`、数字、URL、标题 |
| **`marketing`** 小红书/营销/PR | 运营、电商、品牌 | 夸大形容词堆砌、口号三连、僵硬论文腔 | **价格与折扣（`¥199`、`$29`、`满300减50`、`50% OFF`）**、带 UTM 的 URL、数字 |
| **`tech`** 技术文档/README/教程 | 开发者、技术写手 | 泛化营销开场、空洞大词（**自动跳过代码块、行内代码与 `--flag` 参数**） | **代码块、行内代码、CLI 参数 / 环境变量 / API 路径 / 版本号**、URL、标题 |

> **评分方向说明**：写法特征指数 `style_signal_score` 范围 **0–100，分数越高代表 AI 写法套路特征越密集，越低越接近自然人类表达**（`0–27` 低、`28–54` 中、`55–100` 高）。支持 **中文 / 英文 / 日文 / 韩文** 自动识别，短文本自动附带 `confidence: "low"` 提示。

---

## 离线标定与同窗实测数据

### 1. 本地零 Key 扫描器离线标定（非用户多模型合成中文小说 618 章 vs 真人参考网文 300 章）
- **区分力 ROC-AUC = `0.9589`**（纯公开规则，零外部依赖）；
- **AI 稿中危及以上（≥ 28）检出率：91.4%**；**真人网文高危误报率（≥ 55）：仅 0.3%（1/300）**；**真人写法画像 `neutral` 特异度：99.7%**；
- 经去 AI 味改写达标后的 150 章样本中，**96.0%** 稳定回落至低风险区间（`< 28`）。

### 2. 30 篇多模型合成中文小说同窗实测（2026-12-18，零真实用户稿件）

| 方案 | AI + 疑似 AI 合计占比 | 确认 AI 特征分 | 确认 AI 归零（0.0%）篇数 | 整章人工特征 100% | 平均人工特征占比 | 阿拉伯数字全对保留 | 忠实度无实质错误 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 原始多模型 AI 稿 | **98.7%**（53.9% AI + 44.8% 疑似） | 53.9% | 2 / 30（6.7%） | 0 / 30（0.0%） | 1.3% | 30 / 30 | 30 / 30 |
| 通用大模型 DIY 提示词 Skill | **97.2%**（29.1% AI + 68.2% 疑似） | 29.1% | 7 / 30（23.3%） | 0 / 30（0.0%） | 2.8% | 29 / 30 | 28 / 30（2 篇出错） |
| **马良去 AI 味 API v1 + 事实锁核验** | **2.6%**（**0.0%** AI + 2.6% 疑似） | **0.0%** | **30 / 30（100.0%）** | **25 / 30（83.3%）** | **97.4%** | **30 / 30** | **30 / 30** |

> 核心实测结论：**AI + 疑似 AI 占比从 98.7% 降至 2.6%**，**30 / 30 篇（100%）确认 AI 特征全部归零（0.0%）**，**25 / 30 篇（83.3%）整章直达 100% 人工特征**（平均人工占比 **1.3% → 97.4%**），数字与核心事实 **30 / 30（100%）** 无错改。

---

## 快速上手

### 1. WorkBuddy / 腾讯 SkillHub / OpenClaw / Claude Code 安装
```bash
# 腾讯 SkillHub（WorkBuddy / QClaw / CodeBuddy）
skillhub install maliang-deai

# OpenClaw / ClawHub
clawhub install maliang-deai

# Claude Code / Cursor / Codex（Vercel skills.sh）
npx skills add Deng-m1/maliang-deai
```

### 2. 本地命令行使用（零依赖 Python 3.9+）
```bash
# 1. 免 Key 本地扫描（自动识别 5 场景 + 中英日韩 + 行号定位）
python3 scripts/scan_ai_tics.py README.md --mode auto

# 2. 整个目录批量体检 / Git 变更增量体检 / SARIF 2.1.0 CI 门禁
python3 scripts/scan_ai_tics.py docs/ --glob "**/*.md"
python3 scripts/scan_ai_tics.py . --changed-since HEAD~1 --format sarif --fail-above 55

# 3. Fact-Lock v2：改前提取保护锚点，改后自动核验
python3 scripts/fact_diff.py paper.md --extract --mode academic
python3 scripts/fact_diff.py paper.md paper_new.md --mode academic --diff

# 4. 可选：配 Key 调用马良中文去 AI 味 API v1（免费账号每月自带 1,000 积分 ≈ 2.5 万字）
export MALIANG_API_KEY="ml_sk_你的密钥"
python3 scripts/deai_client.py quote chapter01.md
python3 scripts/deai_client.py rewrite chapter01.md -o chapter01_deai.md
```

### 3. MCP 接入（Cherry Studio / Trae / WorkBuddy / Cursor / Claude Desktop / 魔搭）
```json
{
  "mcpServers": {
    "maliang-deai": {
      "command": "npx",
      "args": ["-y", "@maliangwriter/deai-mcp"],
      "env": {
        "MALIANG_API_KEY": "ml_sk_可选_仅调用中文远端改写时需要"
      }
    }
  }
}
```
内置 9 个工具：`scan_ai_tics`、`scan_file`、`scan_workspace`、`extract_fact_lock`、`verify_fact_diff`（全部免 Key 离线可用）+ `deai_account`、`deai_quote`、`deai_rewrite`、`deai_list_jobs`。

### 4. 扣子（Coze）/ Dify 接入
导入根目录 [`openapi.yaml`](./openapi.yaml)，鉴权选 `Bearer Token`（填 `ml_sk_...`）即可在工作流里调用。

---

## 相关链接与文档
- 免费在线体验：[maliangwriter.com/tools/de-ai-rewrite/](https://maliangwriter.com/tools/de-ai-rewrite/)
- 开发者密钥控制台（免费账号每月自带 1,000 积分）：[maliangwriter.com/developer/api-keys](https://maliangwriter.com/developer/api-keys?source=deai-github)
- 更多文档：[CHANGELOG.md](./CHANGELOG.md) · [CONTRIBUTING.md](./CONTRIBUTING.md) · [SECURITY.md](./SECURITY.md) · [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)
