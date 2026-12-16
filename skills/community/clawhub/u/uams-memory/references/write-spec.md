# 写入规范速查（Write Spec）

记忆脏不脏，全看写入守不守规矩。本文件是 `write` 的硬规则与示例速查。

## 写入硬规则（不守，记忆会脏）

- 写之前**必须** `status` 确认权威（`uamsAuthoritative: true`）。
- 非 `note` 类型**必填稳定 `--subject`**；`confirmed` 必填 `--source`。
- 同主题更新必须 `--supersedes <旧entryId>` **替代**旧条目，禁止堆叠矛盾结论。
- 禁止写凭据/令牌/私钥；禁止写未验证的推测。
- 项目记忆：先 `register-project --project-path <根>` 再用 `--project-path` 写。

## write 参数

| 参数 | 必填 | 说明 |
|---|---|---|
| `--title` | 是 | 标题（会 slug 化成文件名） |
| `--body` | 是 | 正文 |
| `--type` | 是 | note / preference / decision / … |
| `--subject` | 非 note 必填 | 稳定主题标识 |
| `--source` | confirmed 必填 | 来源（user-stated / discussion / bootstrap…） |
| `--confidence` | — | confirmed / tentative… |
| `--project-path` | 项目记忆必填 | 先 register-project |
| `--supersedes` | 同主题更新必填 | 旧条目 entryId |

## 示例

```bash
# 全局通用记忆（不传 project）
python uams/uams_memory.py --ai-identity workbuddy --uams-root <根> write \
  --title "全局偏好：亮色界面文字纯黑" --body "文字默认 #000000，层级靠字号+字重" \
  --type preference --subject "全局偏好/UI配色" --source user-stated --confidence confirmed

# 项目记忆（先 register-project）
python uams/uams_memory.py --ai-identity workbuddy --uams-root <根> register-project --project-path "<项目根>"
python uams/uams_memory.py --ai-identity workbuddy --uams-root <根> write \
  --title "方案定稿" --body "采用 A 方案" --type decision --subject "架构/xx" \
  --project-path "<项目根>" --source discussion --confidence confirmed
```

## 命令表

| 命令 | 作用 |
|---|---|
| `discover` | 定位 uams-root（推断 canonicalRoot、列出支持身份） |
| `status` | 显示权威状态、版本（自报 `0.2.0`）、已注册项目 |
| `read` | 读指定条目/范围（`--scope project-archive` 读归档） |
| `search` | 检索（不按身份过滤，工具无关性来源） |
| `write` | 写入（写前闸门要求 `uamsAuthoritative: true`） |
| `archive` | 归档条目（移出 active，默认不检索） |
| `register-project` | 注册项目或加 workspace 别名 |
| `health --repair` | 校验并重建索引（派生产物，可从正文重建） |

`--scope` 取值：`global` / `project-active` / `project-archive` / `default` / `historical-snapshot`。注意：`search` 的 scope **不含** `project-archive`/`historical-snapshot`。
