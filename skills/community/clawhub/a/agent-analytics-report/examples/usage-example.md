# 使用示例

## 示例 1：一句话生成周报（最常用）

用户说：**「生成这周的 Agent 使用报告」**

技能自动执行（默认渲染到终端/stdout，零写盘；只有用户明确要求留档时才加 `--output` 指向用户选择的路径，会覆盖同名文件）：

```bash
# 默认：报告直接渲染到终端/stdout，不产生任何文件
python scripts/generate_report.py --period week

# 仅当用户指定留存路径时：显式写报告文件
python scripts/generate_report.py --period week --output 使用情况报告.md
```

输出开头示意：

```markdown
# Workbuddy使用情况报告

> **报告周期**：2026-07-27 至 2026-08-02
> **报告类型**：周报 · 2026 年第31周（2026-07-27 至 2026-08-02）

## 一、概览统计
| 指标 | 数值 |
|------|------|
| 活跃天数 | 7 天 |
| 会话总数 | 18 个 |
| 总 Token 消耗 | 14.91M |
| 实际花费 | ¥10.26 |
```

## 示例 2：指定月份出月报

用户说：**「生成 7 月的 Agent 使用报告」**

```bash
# 只出报告，不写盘
python scripts/generate_report.py --start 2026-07-01 --end 2026-07-31

# 只有用户明确要留存时，才写到用户指定的路径
python scripts/generate_report.py --start 2026-07-01 --end 2026-07-31 --output 七月报告.md
```

采集器自动识别为「月报 · 2026年7月」。

## 示例 3：要 HTML 版 + JSON 版

```bash
python scripts/generate_report.py --period month --output report.html --format html
python scripts/generate_report.py --period month --output report.json --format json
```

HTML 版含交互图表、浅/深色自适应；JSON 版供程序处理。
