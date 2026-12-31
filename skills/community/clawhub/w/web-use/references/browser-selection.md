# 浏览器选择

选择浏览器前核对用户要求、运行环境及是否需要已有登录态。自动发现依赖 Linux 桌面入口与进程信息。浏览器版本号可能与 Chromium 内核版本不同，兼容性以目标环境的实际测试为准。

## 列出候选

```bash
"$PY" scripts/browser_ctl.py browsers --pretty
"$PY" scripts/browser_ctl.py browsers --scenario unattended
```

浏览器清单检查可能读取本机桌面配置与进程信息，探测内核版本时可能临时启动浏览器。仅在允许执行这些操作时运行。

## 选择场景

| 场景 | 建议参数 | 选择依据 |
|---|---|---|
| 交互任务 | `--scenario interactive` | 已运行的合适实例、系统默认、内核能力 |
| 定时取数 | `--scenario unattended --attach never --no-inspect` | 支持无头运行的独立实例 |
| 用户指定品牌 | `--browser chrome`、`--browser qax`、`--browser 360` | 核实安装情况、版本和目标站点兼容性 |
| 必须使用既有会话 | `--attach require` | 缺少可接管端点时停止 |

内核较新、支持无头运行的候选通常获得较高分数。具体门槛和品牌限制见 scripts/browser_inventory.py。显式选定的浏览器不可用时，应报告原因并等用户决定是否更换。要隔离登录态，优先选择全新上下文。

## 生成项目

浏览器项目通过 source.browser.browser、attach、scenario、no_inspect 和 channel 配置。命令行可显式指定同名策略。运行前用生成项目的 --help 确认参数。定时导出仅在用户批准后启用，定期核对浏览器升级后的兼容性。
