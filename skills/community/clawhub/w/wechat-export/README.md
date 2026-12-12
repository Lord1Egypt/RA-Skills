# WeChat Chat Export

Export WeChat 4.x PC text chat records as structured JSON for AI analysis.

## Features

- Auto kill WeChat → install DLL Hook → capture DB key → decrypt → export text → fully automated
- Text-only JSON, no images/video/audio/files
- Output to `Desktop/wx logs/`, auto-created
- Tested: 611 contacts, 408 with messages, **530K+** texts

## Usage

**One command, as Administrator:**

```bash
cd scripts
python export_wx.py
```

When prompted "Please open WeChat and login", open WeChat and scan to login. Everything else is automatic.

**Custom output path**: edit `scripts/export_wx.py` line 29.

## Output Format

```json
[{
  "time": "2026-05-25 10:30:00",
  "is_send": true,
  "sender": "My Name",
  "content": "Hey! Free this weekend?"
}]
```

- `is_send: true` = your message, `false` = received
- Also generates `contacts_summary.json`

## Structure

```
wechat-export/
├── scripts/
│   ├── export_wx.py       Main entry
│   ├── capture_key.py     Key capture
│   └── just_export.py     Export only (skip decrypt)
├── assets/
│   └── wx_key.dll          Key extraction DLL
├── wxManager/              Database engine (MemoTrace)
│   ├── decrypt/             PBKDF2 + AES
│   ├── model/               Message / Contact
│   ├── db_v4/               WeChat 4.0 DB interface
│   └── parser/              Message parser
├── README.md
├── README_CN.md
├── SKILL.md
├── requirements.txt
└── LICENSE
```

## Dependencies

| Component | Source |
|-----------|--------|
| wx_key.dll | [ycccccccy/wx_key](https://github.com/ycccccccy/wx_key) |
| wxManager/ | [LC044/WeChatMsg](https://github.com/LC044/WeChatMsg) |

## Requirements

Windows 10/11 + Python 3.10+ + WeChat 4.x + Admin rights

## License

MIT
