# 配置文件示例

配置文件不是必须的：未传 `config_file` 时按顺序探测 `.cnb/release-announce.yml`、`.cnb/release-announce.yaml`，都读不到就直接用内置默认值，不报错。只支持 `.yml` / `.yaml` 扩展名。

优先级：CI settings > 配置文件当前模式段 > 配置文件全局 > 内置默认值。

## 两层结构

顶层键是全局配置，`issue` / `close_issue` 段是各模式的细化配置，优先于全局：

```yaml
# .cnb/release-announce.yml
body_file: release_body.md      # 全局配置
title: '[发版公告] {{VERSION}}'
labels:
  - 发版公告
issue:                          # 发布公告的细化配置
  comment: true
  skip_versions: nightly
close_issue:                    # 关闭过期公告的细化配置
  days: 90
```

- 模式段只写需要覆盖的键，没写的键继续沿用全局配置或内置默认值；只有当前运行模式的段生效。
- 可配置项与参数表一致：`body_file`、`title`、`labels`、`comment`、`comment_text`、`npc_name`、`skip_versions`、`days`；`mode`、`version`、`previous_tag`、`config_file` 只能通过 CI `settings` 传入。
- 模式段只能写该模式用到的键：`issue` 段支持 `body_file`、`title`、`labels`、`comment`、`comment_text`、`npc_name`、`skip_versions`，`close_issue` 段只支持 `title`、`days`；写别的键会报错。
- 文件存在但解析失败（含未知字段、`issue` 段缩进错误）会报错，避免写错的配置被静默忽略。

## 显式指定配置文件

```yaml
- name: 发布发版公告
  image: docker.cnb.cool/dtapp/plugins/release-announce:latest
  settings:
    version: ${INTERIOR_VERSION}
    body_file: ${ANNOUNCEMENT_BODY_FILE}
    config_file: .cnb/announce-custom.yml
```

- `config_file` 只认 `.yml` / `.yaml`，其他扩展名直接报错。
- 显式指定的文件不存在也不报错（与默认路径行为一致），此时按内置默认值运行。

## 覆盖示例

以 `version: v1.2.3`、配置文件如下为例：

```yaml
title: '[发版公告] {{VERSION}}'
comment: false
issue:
  comment: true
  labels: 发版公告,release
```

各参数最终取值：

| 参数            | 取值                        | 来源             |
|-----------------|-----------------------------|------------------|
| `title`         | `[发版公告] {{VERSION}}`    | 配置文件全局     |
| `comment`       | `true`                      | 配置文件 `issue` 段 |
| `labels`        | `发版公告,release`          | 配置文件 `issue` 段 |
| `body_file`     | `release_body.md`           | 内置默认值       |

若 CI `settings` 同时传了 `comment: false`，最终 `comment=false`：CI 优先级最高。

## 来源可见性

执行日志的「输入参数」会标注每个参数的实际来源（`ci` / `配置文件` / `默认值`），`config_file` 显示实际读取的文件；未读取到任何配置文件时显示 `(未使用)`。
