<img src="../assets/logo.svg" alt="iteration-review logo" width="72" height="72">

# iteration-review

[English](../README.md) | [简体中文](README.zh-CN.md) | 繁體中文 | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt.md) | [Русский](README.ru.md)

用於迭代後程式碼審閱與分步重構的 Agent 技能。

預設檢查這次迭代異動的模組，以及直接呼叫它們的程式碼和共用介面（也可以指定審閱整個專案）。修改任何檔案前，先提供附有具體位置與依據的分級報告等你確認；確認後再分步重構，哪一步出現新錯誤就只還原這一步。

## 工作流程

1. **階段一：界定範圍與唯讀檢查**：先讀專案規範與說明文件，劃定這次迭代範圍並排除建置產物、快取與第三方程式碼。在不修改任何檔案的前提下，重點查六類問題：程式碼與規範、註解或文件脫節；大檔案職責混雜、循環依賴等結構問題；重複邏輯與可抽離的共用模組；死碼與迭代殘留；併發、資料一致性與安全風險；關鍵路徑缺少測試。
2. **階段二：分級報告與確認**：按 P0 / P1 / P2 分級並統一編號，寫明每項問題的位置、原因、建議改法、影響與風險；無法自動修改的項目單獨列在人工檢視區。停下來等你選好要修的編號再動手（沒發現需要修復的問題就直接回報結果並結束）。
3. **階段三：分步重構與複核**：確認後先記下修改前的檢查狀態，按「補測試 → 修 P0 → 拆分與解耦 → 清理與改文件」的順序分步推進（依需求載入 [`references/phase3-refactoring.md`](../references/phase3-refactoring.md) 與 [`references/stop-loss.md`](../references/stop-loss.md)）；哪一步造成新錯誤，就只還原這一步。全部完成後，逐項複查原問題是否解決、有無產生同類問題，再重跑專案的靜態檢查、測試與建置。

完整 Agent 指令請見 [SKILL.md](../SKILL.md)。

## 快速開始

透過 [Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill) 安裝至單一專案，或加上 `-g` 全域安裝：

```sh
# 專案層級安裝
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review

# 全域安裝
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review -g
```

安裝後，在新對話中嘗試以下請求：

> 幫我 review 一下這次迭代的變更，看看有沒有違反專案規範、耦合過重或重複的程式碼，先出報告別改檔案。

> 用 iteration-review 做一次全專案 Review，按 P0/P1/P2 列出問題。

看完報告後，直接按編號告訴它要修哪些：

> 修 1-3 和 5。

### 手動安裝

將整個 `iteration-review` 目錄（包含 `SKILL.md`、`references/` 與 `LICENSE`）複製到用戶端支援的專案層級或全域技能目錄。本技能遵循 [Agent Skills 規範](https://agentskills.io/specification)。

| 用戶端 | 專案層級技能目錄 |
| --- | --- |
| Codex、Cursor、Gemini CLI、OpenCode、GitHub Copilot CLI、Antigravity | `.agents/skills/iteration-review/` |
| Claude Code | `.claude/skills/iteration-review/` |
| GitHub Copilot（VS Code） | `.github/skills/iteration-review/` |
| Cline | `.cline/skills/iteration-review/` |
| Windsurf | `.windsurf/skills/iteration-review/` |
| OpenClaw | Agent 工作區內的 `skills/iteration-review/` |
| Qwen Code | `.qwen/skills/iteration-review/` |
| Trae | `.trae/skills/iteration-review/` |

其他用戶端與對應的全域目錄請查閱官方文件：[用戶端目錄參考](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [VS Code 技能目錄](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

## 授權條款

[MIT](../LICENSE)
