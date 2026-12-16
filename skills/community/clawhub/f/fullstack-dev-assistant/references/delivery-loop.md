# 交付闭环（deliver.mjs）使用手册

> 本文件是 `scripts/deliver.mjs` 的细节说明。SKILL.md 只保留薄入口；用到闭环时读本文件。

## 一、为什么需要闭环

单独跑 25 个脚本只是"工具清单式"交付：用户得自己决定先跑哪个、失败后怎么办、什么时候算完成。
闭环入口把能力串成**动词链 + 终止条件**，推进到可交付或明确阻塞：

```
接手 → 体检 → 分诊 → 低风险修复 → 验收 → 终止（四态之一）
```

## 二、一句话接手

```bash
# 在当前项目一句话接手
node scripts/deliver.mjs

# 指定项目目录
node scripts/deliver.mjs /path/to/project

# 机读报告（CI 用）
node scripts/deliver.mjs . --json

# 只体检不修（安全优先）
node scripts/deliver.mjs . --no-fix

# 预演：看会做什么，不落盘
node scripts/deliver.mjs . --dry-run
```

## 三、四态终止条件（必须命中其一）

| 状态 | 退出码 | 条件 | 后续动作 |
|---|---|---|---|
| `SHIPPED` | 0 | 全部适用检查通过 | 可交付，列出证据 |
| `PARTIAL` | 0 | 必改项清零，仍有建议项 | 人工确认建议项后交付 |
| `BLOCKED` | 1 | 必改项未清零，或必改项未能验证（离线、npm 不可用、缺文件），或证据缺失 | 明确阻塞点，交人工处理；补齐环境后重跑 |
| `NEEDS_INFO` | 2 | 项目类型无法探测 | 请用户补充技术栈/入口 |

**`--json` 约定**：`deliver --json` 与其它脚本一致——stdout 只有一个 JSON 对象，人读日志全部静默，可直接 `JSON.parse` / `jq`。（旧版是「人读日志 + `---JSON---` + JSON」混排，CI 只能靠字符串切分。）
**fail-closed 硬规则**：体检或验收报告解析失败 → 一律 `BLOCKED`，绝不判通过。
**未验证 ≠ 通过**：doctor 把每个子脚本的结果分成四态——`pass` / `fail` / `unverified`（退出码 2 且输出含"未验证"：环境不支持，没查成）/ `na`（退出码 2 且含"不适用"：不是这类项目）。必改项里只要有一个 `unverified`，doctor 退出码为 2，deliver 终止 `BLOCKED`。
（实测踩坑：旧版把所有退出码 2 都当失败——只有 `app.json` 没有 `project.config.json` 的目录被算成"必改项: 微信小程序"；同时又把 npm audit 离线失败当成通过，deliver 据此判 SHIPPED。两个方向都是假结论。）
（实测踩坑：doctor 的 `--json` 输出会把子脚本的 `---JSON---` 标记嵌进 `results[].output`，
用 `lastIndexOf` 会抓错标记导致解析失败；早期版本因此把有必改项的项目误判成 SHIPPED。）

## 四、各阶段做什么

**1. 接手（intake）**：探测技术栈画像（node/python/go/小程序/前端/Docker/git/env/README/scripts），
识别不了就 NEEDS_INFO，不瞎猜。

**2. 体检（diagnose）**：调 `doctor.mjs --json`，拿到全量调度结果。

**3. 分诊（triage）**：区分必改（fail）/ 建议（optional fail）/ 必改但未能验证（unverified），三类分别列出。
低风险修复仅两类：
- `.env` 存在但无 `.env.example` → 生成脱敏模板（`env-template.mjs` 自带泄漏自检，命中则拒写）
- 其余一律不自动修；README 缺失属必改但内容需人工撰写，明确标 BLOCKED

**4. 验收（verify）**：重跑 doctor，对比必改项数量是否下降。

**5. 终止**：按上表四态给结论 + 完整报告命令。

## 五、红线（硬）

- ❌ 不自动 commit / push / PR
- ❌ 不装依赖、不删文件、不做生产操作
- ❌ 不擅自修改高风险项（重构/迁移/配置大改）
- ❌ 证据缺失时绝不判通过

## 六、实测记录（2026-12-03）

| 场景 | 期望 | 实测 | 退出码 |
|---|---|---|---|
| skill 自身目录（4/4） | SHIPPED | SHIPPED | 0 |
| Web fixture（README 必改缺失） | BLOCKED | BLOCKED，准确指向 README | 1 |
| 空目录 | NEEDS_INFO | NEEDS_INFO | 2 |
| 有建议项无必改项 | PARTIAL | PARTIAL，列出 3 个建议 | 0 |
| 故意损坏 doctor JSON | BLOCKED（fail-closed） | BLOCKED，未误判通过 | 1 |
| 只有 app.json 的目录（微信检查不适用） | 不算必改 | `na`，必改 0，exit 0 | 0 |
| npm audit 离线失败（必改项未能验证） | BLOCKED | BLOCKED，列出"依赖健康度、安全扫描 未能验证" | 1 |

变异测试 `node tests/mutation_test.mjs` 逐条覆盖以上场景。

### 2026-12-09 复测（v8.1.0，真实项目 + 损坏项目）

| 场景 | 期望 | 实测 | 退出码 |
|---|---|---|---|
| 真实 Next/Express 示例（8/9 通过，1 条建议） | PARTIAL | PARTIAL | 0 |
| skill 自身目录 | SHIPPED | SHIPPED | 0 |
| 空目录 | NEEDS_INFO | NEEDS_INFO | 2 |
| `package.json` 语法错误（Node 加载期会抛 `Invalid package config`） | BLOCKED，不能崩栈 | BLOCKED，准确指向 3 个必改项 | 1 |
| 无源码文件但有 `package.json` | 不阻塞 | 代码质量归 `na`，必改 0 | 0 |
| 必改项未清零（安全密钥） | BLOCKED | BLOCKED | 1 |

`package.json` 语法坏掉那条是这轮新增的硬要求：父进程（doctor / deliver）必须把子进程 `cwd` 放在 skill 目录、用 `FDA_TARGET_DIR` 指目标，否则 Node 在脚本执行前就退出，最需要诊断的时候工具自己先崩。

## 七、复核命令

```bash
node scripts/deliver.mjs . --json       # 看完整阶段证据
node scripts/deliver.mjs . --dry-run    # 预演，不落盘
node scripts/deliver.mjs . --no-fix     # 只体检
```
