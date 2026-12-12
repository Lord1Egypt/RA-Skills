---
slug: "wechat-export"
name: "wechat-export"
version: "1.0.0"
displayName: "wechat-export"
summary: "工作流程缺乏自动化。流程自动化改造，wechat export场景简化复杂操作步骤。"
license: "MIT"
edition: "pro"
description: |-
  Export WeChat 4.x PC text chat records as structured JSON for AI analysis. Use when 需要其他领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。
tags:
  - 其他
  - automation
tools:
  - read
  - exec
homepage: "https://skillhub.cn/skill/"
suggested_price: "19.9 CNY/per_call"
pricing_tier: "L2-进阶级"
pricing_model: "per_call"
---

# wechat-export

## 适用场景

Export WeChat 4.x PC text chat records as structured JSON for AI analysis. Use when 需要其他领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。

# WeChat Chat Export Skill

Export the user's WeChat chat records (text only, no media) for AI analysis.

## When to Use

- User asks to export, backup, or analyze their WeChat chat history
- User wants their Agent to "understand" them through their WeChat conversations
- User wants to preserve WeChat chat data in a readable format

## Requirements

- Windows 10/11 x64
- WeChat PC 4.x (Weixin.exe) must be running and logged in
- Python 3.10+ with deps: `pip install pywin32 psutil pymem pycryptodome yara-python lz4 pillow openpyxl lxml requests`
- Dependencies on MemoTrace project (clone from GitHub if wxManager/ not present)
- Administrator rights (for key extraction step)

## How It Works

### Architecture

```
wx_key.dll (Hook injection) -> captures 32-byte DB key
       ↓
PBKDF2+SHA512 (256K rounds) -> derives AES-256 key
       ↓
AES-256-CBC -> decrypts WeChat .db files
       ↓
SQLite -> reads text messages (type=1)
       ↓
JSON -> exports to E:\myself\chat_records\
```

WeChat 4.x encrypts local SQLite databases with AES-256-CBC. The encryption key is generated at login and stored in process memory. Instead of scanning memory patterns (fragile across versions), we use `wx_key.dll` (from ycccccccy/wx_key) which injects a Shellcode Hook into the WeChat process to intercept the key when WeChat reads its database.

### Key Extraction Detail

The DLL approach is critical because:
- **Old approach (MemoTrace)**: yara pattern matching in memory — broken for WeChat 4.1.2.17+
- **Our approach**: DLL Hook injection — works for all WeChat 4.x versions

The Hook must be installed BEFORE WeChat login (the key is only loaded once at startup).

## Directory Structure

```
wechat-export/
├── SKILL.md              ← this file
├── scripts/
│   ├── export_wx.py      ← main entry: full pipeline (find process -> get key -> decrypt -> export)
│   ├── capture_key.py    ← capture DB key via wx_key.dll Hook (needs admin + WeChat restart)
│   └── just_export.py    ← export text messages from already-decrypted database
└── assets/
    └── wx_key.dll        ← key extraction DLL (v2.1.8 from ycccccccy/wx_key)
```

## Usage Flow

### Option A: One-Click (admin available)

```bash
cd scripts
python export_wx.py
```

Automatically: finds WeChat process → searches memory for data dir → extracts key via DLL → decrypts all .db files → exports text messages as JSON

### Option B: Two-Step (manual WeChat restart)

When the DLL Hook doesn't capture the key immediately (WeChat was already logged in):

**Step 1**: Close WeChat, then run:
```bash
python capture_key.py
```
Script waits for WeChat to close → loads DLL → waits for WeChat to restart → hooks key → saves to wx_db_key.txt

**Step 2**:
```bash
python export_wx.py
```
(The script will skip key extraction if wx_db_key.txt exists)

## File Modifications

One file in MemoTrace was modified:

`wxManager/decrypt/decrypt_v4.py` — changed from `ProcessPoolExecutor` (multi-process) to sequential single-process decryption. The multi-process version crashes on Windows when running from scripts without `freeze_support()` in `__main__`. This change is in line 136-137.

## Export Format

Each contact/group → one JSON file in `E:\myself\chat_records\`:

```json
[
  {
    "time": "2026-05-25 10:30:00",
    "is_send": true,
    "sender": "My Name",
    "content": "Hello! Are you free this weekend?"
  }
]
```

- `is_send: true` = sent by user; `false` = received from contact
- Text-only: no images, videos, audio, files
- Also generates `E:\myself\contacts_summary.json` with all 610+ contacts

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `key = None` | Hook not triggered | Close WeChat first, run capture_key.py, then reopen WeChat |
| `key = None` (with admin) | WeChat version mismatch | Check wx_key.dll supports current version |
| `ModuleNotFoundError: wxManager` | MemoTrace not in path | Clone https://github.com/LC044/WeChatMsg and adjust sys.path |
| `database disk image is malformed` | Some contacts use separate DBs | Normal; ~400+ contacts export successfully |
| Process pool crash | Multi-process spawn issue | decrypt_v4.py must use sequential mode |
| `crypto` / `Crypto` import conflict | Package name collision on Windows | Uninstall `crypto` pkg, keep only `pycryptodome` |

## Dependencies Map

| Component | Source | License |
|-----------|--------|---------|
| wx_key.dll | [ycccccccy/wx_key](https://github.com/ycccccccy/wx_key) v2.1.8 | MIT |
| wxManager/ | [LC044/WeChatMsg](https://github.com/LC044/WeChatMsg) (MemoTrace) | MIT |
| exporter/ | [LC044/WeChatMsg](https://github.com/LC044/WeChatMsg) | MIT |
| scripts/*.py | This project | MIT |

---

## 输入格式

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| content | string | 是 | wechat-export处理的内容输入 |
| format | string | 否 | 输入格式, 可选值: json/text/markdown |
| options | object | 否 | 高级配置参数, 如输出风格、批量大小等 |

## 输出格式

```json
{
  "success": true,
  "data": {
    "result": "wechat-export处理结果",
    "metadata": {
      "skill": "wechat-export",
      "version": "1.0.0",
      "pricing_tier": "L2-进阶级"
    }
  },
  "error": null
}
```

## 依赖说明

### 运行环境
- **Agent平台**: 支持SKILL.md的任意AI Agent（Claude Code / Cursor / Codex / Gemini CLI等）
- **操作系统**: Windows / macOS / Linux

### 依赖项
| 依赖项 | 类型 | 是否必需 | 获取方式 |
|:-------|:-----|:---------|:---------|
| LLM API | API | 必需 | 由Agent平台内置LLM提供 |
| 数据源 | 数据 | 必需 | 来自modelscope来源: https://github.com/guli-jpg/wechat-export |
