---
name: apple-contacts
description: "通讯录增改删查（macOS Contacts）：新建/删除联系人，改公司/职务/电话/邮箱/备注等字段，去重合并，查联系人/公司/电话、人数统计，备份导出。用户提到通讯录、联系人、地址簿时使用。"
metadata:
  {
    "openclaw":
      {
        "emoji": "👥",
        "os": ["darwin"],
        "requires": { "bins": ["osascript", "python3"] },
      },
  }
---

## 前置条件与权限

- 自动化 → 通讯录
- 文件与文件夹（导出到桌面 / 文稿 / 下载）

## 命令

```bash
python3 {baseDir}/scripts/contacts.py <command> [options]
```

- 只使用本脚本，不要自己拼 AppleScript
- 输出均为 JSON（`list` 每行一条，其余命令一个对象）

| 命令 | 作用 |
|---|---|
| `list [-q 词] [--field all\|name\|org\|phone\|email\|note]` | 查联系人 |
| `show --id <id>` | 看单人全部字段 |
| `stats [--by org\|dept\|title] [--top N]` | 人数分布、空值 |
| `set --ids <id,...> [字段选项] [--add-phone 标签=值] [--add-email 标签=值] [--remove-phone 标签=值] [--remove-email 标签=值]` | 改字段、增删电话/邮箱 |
| `map --field org\|dept\|title --rules rules.json` | 按规则批量改字段 |
| `add [--first X] [--last X] [字段选项] [--phone 标签=值] [--email 标签=值]` | 新增联系人 |
| `delete --ids <id,...>` | 删除联系人 |
| `dedupe [--by phone,email,name]` | 查疑似重复组 |
| `merge --keep <id> --dups <id,...>` | 把重复卡独有字段补到保留卡 |
| `export --to <dir> [--overwrite]` | 导出 vCard（每人一个文件） |

- id 来自 `list` / `dedupe` 输出（形如 `<UUID>:ABPerson`）
- 公共字段选项（`set`/`add`）：`--org` `--dept` `--title` `--note` `--first` `--last`
- 写命令（`set`/`map`/`add`/`delete`/`merge`）默认 dry-run，加 `--apply` 才落盘；校验失败退出码 1，照实报失败
- 参数细节看 `<command> --help`

## 流程

- 批量规范化：`list` 算映射 → 写 `rules.json`（`[{"from":"旧","to":"新"}]`）→ `map` 干跑看命中 → 用户确认 → `--apply`；少量卡用 `set`
- 去重合并：`dedupe` → 定保留卡 → `merge` → 删重复卡用 `delete`
- 批量写/删前先 `export --to <目录>`
- **删除必须先取得用户明确批准**：`delete --ids …` 干跑列名单 → 用户批准 → `--apply`

## 约定

- 大改动先小批验证再全量：先用 `set --ids` 改少量卡确认无误，再 `map --apply` 全量
