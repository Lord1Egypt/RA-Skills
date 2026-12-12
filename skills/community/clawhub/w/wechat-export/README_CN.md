# 微信聊天记录导出工具

导出微信 4.x PC 端纯文本聊天记录为结构化 JSON，让 AI Agent 通过你的聊天数据了解你。

## 功能

- 自动关闭微信 → 安装 DLL Hook → 捕获数据库密钥 → 解密 → 导出文本 → 全自动
- 导出纯文本 JSON，不含图片/视频/语音/文件
- 输出到 `桌面/wx logs/`，自动创建文件夹
- 实测：611 联系人，408 个有消息，**53 万条**文本

## 用法

**一条命令，管理员身份运行：**

```bash
cd scripts
python export_wx.py
```

脚本提示"请打开微信并登录"时，手动打开微信扫码即可。其余全是自动的。

**自定义导出路径**：编辑 `scripts/export_wx.py` 第 29 行：

```python
OUTPUT_DIR = os.path.join(os.environ.get('USERPROFILE', ''), 'Desktop', 'wx logs', 'chat_records')
```

## 导出格式

```json
[{
  "time": "2026-05-25 10:30:00",
  "is_send": true,
  "sender": "我的昵称",
  "content": "周末有空吗？"
}]
```

- `is_send: true` = 自己发的，`false` = 对方发的
- 同步生成 `contacts_summary.json`（联系人概览）

## 项目结构

```
wechat-export/
├── scripts/
│   ├── export_wx.py       ← 一键导出主入口
│   ├── capture_key.py     捕获密钥
│   └── just_export.py     仅导出（跳过解密）
├── assets/
│   └── wx_key.dll          密钥提取 DLL
├── wxManager/              MemoTrace 数据库管理核心
│   ├── decrypt/             PBKDF2 + AES 解密引擎
│   ├── model/               Message / Contact 数据模型
│   ├── db_v4/               微信 4.0 数据库接口
│   └── parser/              消息解析器
├── README_CN.md            中文说明
├── SKILL.md                AI Agent 技能定义
├── requirements.txt        Python 依赖
└── LICENSE                 MIT
```

## 依赖

| 组件 | 来源 |
|------|------|
| wx_key.dll | [ycccccccy/wx_key](https://github.com/ycccccccy/wx_key) |
| wxManager/ | [LC044/WeChatMsg](https://github.com/LC044/WeChatMsg) |

## 环境

- Windows 10/11 + Python 3.10+ + 微信 4.x + 管理员权限

## 许可证

MIT
