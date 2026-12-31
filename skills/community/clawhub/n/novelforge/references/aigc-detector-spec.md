# 可选 AIGC 检测器契约

`scripts/aigc_check.py` 把章节正文提交给腾讯朱雀（EdgeOne Makers 内置模型
`@makers/zhuque-text`），取回整体 AI 置信度与逐段定位，写入
`.novelforge/diagnostics/<chapter-id>-aigc.json`。

它只回答「这段正文有多大比例像 AI 生成」，不评断文笔、剧情、逻辑或命名。词句级
信号由 `scripts/novelforge_lint.py` 负责。

**默认未启用。** 未配置时命令返回 `SKIPPED`，不发任何网络请求，也不写证据。

## 级别契约

`status` 是门禁结论，`verdict` 是测量结论。

| `status` | `verdict` | 含义 | 退出码 | 写证据 | 门禁 | 提示 |
| --- | --- | --- | --- | --- | --- | --- |
| `PASS` | `PASS` | 检测完成，低于 warn 阈值 | 0 | 是 | 放行 | — |
| `PASS` | `WARNING` | 检测完成，落在 warn 区间 | 0 | 是 | 放行 | 列出命中行号 |
| `PASS` | `FAIL` | 超 fail 阈值，项目为 `advisory` | 0 | 是 | 放行 | 明写「advisory 不阻塞」 |
| `FAIL` | `FAIL` | 超 fail 阈值，项目为 `blocking` | 1 | 是 | 不拦截状态转换 | 指向 `rejudge` |
| `SKIPPED` | — | 未执行检测 | 0 | **否** | 视同不存在 | 带 `reason` + `hint` |
| `UNAVAILABLE` | — | 已配置但调用失败（网络/超时/429/5xx） | 2 | 否 | 不阻塞 | 稍后重试 |
| `ERROR` | — | 参数、鉴权或响应解析失败 | 2 | 否 | 不阻塞 | 具体修复动作 |

`SKIPPED` 不写证据文件：门禁只读证据，「未测量」与「未运行」等价，不得被解释为 `PASS`。

## SKIPPED 原因

| `reason` | 触发条件 |
| --- | --- |
| `not_initialized` | 缺少 `.novelforge/state/project.json` |
| `not_configured` | 缺少 `.novelforge/aigc/state.json` 或密钥无法解析 |
| `disabled` | `state.json` 的 `disabled_at` 非空 |
| `state_outdated` | `schema` 或 `state_version` 不匹配，或文件不是合法 JSON |
| `state_foreign` | `project_root` 与当前项目根不一致（状态被复制到别的项目） |
| `insecure_permissions` | 凭证非 `0600`，或凭证路径是符号链接 |
| `sample_miss` | `sample: every_n:<n>` 未命中当前章节 |

## 基础判定值

朱雀只返回置信度（文档原文：「越大越可能命中风险」），**不返回通过/不通过**。
判定线由本工具提供，是可配置的产品基线。

| 键 | 基线 | 含义 |
| --- | --- | --- |
| `fail_softmax` | 0.80 | 整篇置信度达此值判 `FAIL` |
| `fail_ai_share` | 0.50 | AI + 疑似AI 占比达此值判 `FAIL` |
| `warn_softmax` | 0.60 | 整篇置信度达此值判 `WARNING` |
| `warn_ai_share` | 0.20 | AI + 疑似AI 占比达此值判 `WARNING` |

基线为保守起点，不含统计学依据；项目用 `calibrate` 在自己的语料上调整。

### 覆盖优先级

```text
项目画像 aigc_check.thresholds  >  aigc/state.json thresholds（calibrate 写入）  >  基线
```

### 查看与修改

```bash
python3 scripts/aigc_check.py thresholds --root <project>                     # 生效值 + 来源
python3 scripts/aigc_check.py thresholds --root <project> --set warn_softmax=0.65
python3 scripts/aigc_check.py thresholds --root <project> --reset             # 回到基线
```

取值必须落在 `[0, 1]`，且 `warn_*` 不得大于 `fail_*`。

## 聚合规则

- `ai_share = labels_ratio["1"] + labels_ratio["2"]`。
- `FAIL` 优先于 `WARNING`；任一维度越线即取该级。
- 分块按**空行段落**贪心装填；单段超限时按句末标点（`。！？!?…`）切，再
  超限才硬切。块边界不落在自然段内，拼接可还原原文。
- 块尾不足 `min(200, limit//4)` 字时，从上一块末尾搬自然段过来。
- 摘录（`excerpt`）对齐自然段；不足 12 字时向前后邻段扩展，保证极短对话
  （如「“好。”」）也带上下文。
- 分块提交时：`softmax` 取各块最大值（最差段代表整篇），`ai_share` 按字符数加权。
- 分段定位：`segment_labels` 中 `label ∈ {1, 2}` 且 `conf ≥ min_conf`（默认 `0.70`）
  的段落，用 `position[0]` 换算源码行号，作为定点改写目标。
- **`position` 是 `[起点, 长度]`**，第二个值是长度而非终点。

## 门禁行为

AIGC 检测不拦截状态转换。`mode` 只决定 `check` 的退出码：`advisory` 下
`verdict=FAIL` 返回 `status=PASS` / exit 0，`blocking` 下返回 `status=FAIL` / exit 1。

`novelforgectl review apply` 不读取 AIGC 证据：`DRAFTED → TEXT_PASS` 与检测器
是否配置、是否通过无关。


## 配置

```json
{
  "aigc_check": {
    "mode": "advisory",
    "on_missing": "skip",
    "sample": "every_chapter",
    "thresholds": {},
    "segment": {"min_conf": 0.70, "labels": [1, 2]}
  }
}
```

密钥只从 `MAKERS_MODELS_KEY` 或项目内 `.novelforge/aigc/credentials.json`（`0600`）
读取，永不写入项目画像，也不出现在任何输出里。

## Agent 行为约束

1. **按需执行**：项目已配置 `.novelforge/aigc/state.json` 或用户显式要求检测时运行 `check`；未配置时可跳过，避免无意义噪音。
2. **明确反馈**：当已触发检测却返回 `SKIPPED` 或 `UNAVAILABLE` 时，把 `hint` 原样转述给用户，然后继续审查，不得把未测量当成 `PASS`。
3. **不得追分**：不得以降低分数为目标改写正文；改写必须回到蓝图目标和
   Engine Snapshot。
