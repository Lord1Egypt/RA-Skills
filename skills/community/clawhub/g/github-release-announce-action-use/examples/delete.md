# 删除过期公告示例

`mode: delete_issue` / `delete_discussions` 删除创建时间超过 `days` 天的发版公告。识别与过期规则和关闭模式（[close.md](close.md)）完全相同，只是把「关闭」换成「删除」。参数说明见 [SKILL.md](../SKILL.md)。

> **删除不可恢复**：被删除的 Issue / Discussion（含全部评论 / 回复）无法找回。第一次使用时建议先用较大的 `days` 确认范围，或先用关闭模式验证识别结果。

## 定时删除过期公告

删除 Discussions 里的公告：

```yaml
name: 公告删除

on:
  schedule:
    - cron: '0 1 * * *'
  workflow_dispatch: {}

permissions:
  contents: read
  discussions: write

jobs:
  cleanup:
    runs-on: ubuntu-latest
    steps:
      - name: 删除过期发版公告
        id: cleanup
        uses: dtapps/release-announce-action@main
        with:
          mode: delete_discussions
          days: 90
```

删除 Issue 公告时把 `mode` 换成 `delete_issue`，权限换成 `issues: write`。

- `days` 是保留天数：创建时间早于「当前时间减 90 天」的 open 公告会被删除；`days: 0` 表示删除全部 open 公告。
- 这一步不需要先运行 release-changelog；要读取仓库内的配置文件时，先加一步 `actions/checkout`。
- GitHub 只在 GraphQL API 提供删除接口，Action 内部已处理，权限与关闭模式相同。

## 自定义标题模板

删除按 `title` 模板识别公告，`title` 要和发布公告时用的一致。自定义过标题时，删除这一步也要带上同一个模板：

```yaml
      - name: 删除过期发版公告
        id: cleanup
        uses: dtapps/release-announce-action@main
        with:
          mode: delete_issue
          days: 90
          title: '发版公告 / {{VERSION}}'
```

识别规则与关闭模式相同：模板含占位符时取第一个占位符之前的固定文本作为前缀；模板不含占位符时要求标题完全一致；模板必须以固定文本开头，否则直接报错。其它 Issue / Discussion 不会被删除。

## 使用输出变量

| 输出              | 说明                                 |
|-------------------|--------------------------------------|
| `deleted_count`   | 本次删除的过期公告数量               |
| `deleted_numbers` | 删除的公告编号，逗号分隔，按编号升序 |

```yaml
      - name: 删除结果
        run: echo "已删除 ${{ steps.cleanup.outputs.deleted_count }} 条过期公告：${{ steps.cleanup.outputs.deleted_numbers }}"
```

## 与配置文件配合

`days` 和 `title` 可以写在配置文件的全局或 `delete_issue` / `delete_discussions` 段，优先级：with 参数 > 配置文件当前模式段 > 配置文件全局 > 内置默认值：

```yaml
# .github/release-announce.yml
title: '[发版公告] {{VERSION}}'
days: 30 # 全局：清理模式默认保留 30 天
delete_issue:
  days: 90 # delete_issue 段：覆盖全局，保留 90 天
delete_discussions:
  days: 180 # delete_discussions 段：保留 180 天
```

删除段只支持 `title` 和 `days`，写别的键会报错；`mode` 只能通过 with 参数传入。

## 行为说明

- **删除不可恢复**：公告连同评论 / 回复被永久删除，无法找回。
- **只删过期公告**：只处理 open 状态、标题与 `title` 模板匹配、创建时间早于保留天数的公告。
- **失败处理**：单条删除失败不中断其余公告，结束后汇总失败并非零退出。
- **创建时间无法识别**：这样的公告会被跳过，日志里有告警。
- **改过标题模板**：只认当前模板的前缀，旧模板生成且前缀不同的历史公告不会被删除。

## 排障：没有删除任何 Issue / Discussion

按顺序检查：

1. `mode` 是否为 `delete_issue` / `delete_discussions`，`days` 是否小于公告已存在的天数；
2. `title` 是否与发布公告时一致；
3. 日志里的「发现 N 个过期公告」，以及创建时间无法识别的告警；
4. 日志里逐条列出的删除失败原因（多半是令牌权限不足）。
