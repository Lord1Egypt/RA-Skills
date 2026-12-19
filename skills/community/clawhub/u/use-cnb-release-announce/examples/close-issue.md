# 清理过期公告示例

`mode: close_issue` 关闭创建时间超过 `days` 天的发版公告。这一步只需要 `mode` 和 `days`，不需要 `version` 和 `body_file`，适合单独放进定时流水线，定期把过期的发版公告关掉。参数说明见 [SKILL.md](../SKILL.md)。

## 定时清理过期公告

```yaml
- name: 关闭过期发版公告
  image: docker.cnb.cool/dtapp/plugins/release-announce:latest
  settings:
    mode: close_issue
    days: 30
  exports:
    closed_count: CLOSED_COUNT
    closed_issues: CLOSED_ISSUES
```

- `mode` 不传时默认是 `issue`（发布公告），已有的发布流水线不用改。
- `days` 是保留天数：创建时间早于「当前时间减 30 天」的 open 公告会被关闭；`days: 0` 表示关闭全部 open 公告。
- 第一次使用时建议先用较大的 `days`，确认关闭范围符合预期后再调小。

## 自定义标题模板

清理按 `title` 模板识别公告，`title` 要和发布公告时用的一致。自定义过标题时，清理这一步也要带上同一个模板：

```yaml
- name: 关闭过期发版公告
  image: docker.cnb.cool/dtapp/plugins/release-announce:latest
  settings:
    mode: close_issue
    days: 30
    title: '发版公告 / {{VERSION}} / {{REPOSLUG}}'
```

识别规则：

- 模板含占位符时，取第一个占位符之前的固定文本作为前缀，标题以它开头的都算发版公告。上面的模板前缀是 `发版公告 / `，`[发版公告] v1.0.0` 这类标题不会被识别。
- 模板不含占位符时，只有标题完全一致的 Issue 才算公告。
- 模板必须以固定文本开头：`{{VERSION}} 公告` 这类以占位符开头的模板无法可靠识别公告，会直接报错。
- 其它 Issue 不会被关闭。

## 输出

| 输出            | 说明                                 |
|-----------------|--------------------------------------|
| `closed_count`  | 本次关闭的过期公告数量               |
| `closed_issues` | 关闭的公告编号，逗号分隔，按编号升序 |

## 与配置文件配合

`days` 和 `title` 可以写在配置文件的全局或 `close_issue` 段，优先级：CI settings > 配置文件 `close_issue` 段 > 配置文件全局 > 内置默认值：

```yaml
# .cnb/release-announce.yml
title: '[发版公告] {{VERSION}}'
days: 30                            # 全局：close_issue 模式默认保留 30 天
close_issue:
  days: 90                          # close_issue 段：覆盖全局，保留 90 天
```

`close_issue` 段只支持 `title` 和 `days`，写别的键会报错；`mode` 只能通过 CI settings 传入。

## 行为说明

- **关闭不是删除**：CNB 开放 API 不支持删除 Issue，过期公告只是被关闭，仍可搜索和重新打开。
- **已关闭的公告不会重复新建**：`issue` 模式按标题匹配时仍会命中已关闭的公告并更新正文。
- **失败处理**：单条关闭失败不中断其余公告，结束后汇总失败并非零退出。
- **创建时间无法识别**：这样的 Issue 会被跳过，日志里有告警。
- **改过标题模板**：清理只认当前模板的前缀，旧模板生成且前缀不同的历史公告不会被清理。

## 排障：没有关闭任何 Issue

按顺序检查：

1. `mode` 是否为 `close_issue`，`days` 是否小于公告已存在的天数；
2. `title` 是否与发布公告时一致；
3. 日志里的「发现 N 个过期公告」，以及创建时间无法识别的告警。
