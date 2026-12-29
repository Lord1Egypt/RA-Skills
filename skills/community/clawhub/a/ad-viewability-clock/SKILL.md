---
name: ad-viewability-clock
display_name: "广告连续可视时长核验"
version: "1.0.0"
description: "Check the longest continuous foreground exposure per impression using decimal timestamps."
description_zh: "按采样记录合并前台可视区间，核验每次曝光的最长连续时长，提示重复与冲突。"
---
# 广告连续可视时长核验

用于投放日志复核。两项门槛均为拟议 / PENDING_POLICY_PARAM，须由使用方提供。
仅作辅助核验，须人工复核，不构成最终审计结论。无法验证采样真实性或推断两次采样间未记录的状态变化。

## 使用示例

在仓库根目录运行，`--demo` 与 `--input` 必选其一。可选 `--format json|md` 默认 md，`--strict-exit` 默认关闭，`-h` 或 `--help` 显示帮助。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
```

将以下 UTF-8 JSON 保存为 sample.json。示例应得到一个合格区间 [0.2, 1.2)，最长 1 秒，折合 1000 毫秒，达标且无预警。

```json
{
  "visible_floor": "0.5",
  "duration_floor": 1,
  "impressions": [
    {
      "id": "样例甲",
      "end": 1.2,
      "observations": [
        {"time": 0, "visible": 0.4, "foreground": true},
        {"time": 0.2, "visible": "0.50", "foreground": true},
        {"time": "0.8", "visible": 1, "foreground": true}
      ]
    }
  ]
}
```

## 输入约束

示例列出全部字段，均必填。拒绝多余字段和重复键。数值用普通 JSON 数字或同语法的十进制字符串，整数部分最多 30 位，小数部分最多 18 位。禁止指数、非有限值、布尔代数值和空白。负零归零。

- 根对象的 visible_floor ∈ (0, 1]，duration_floor > 0（秒），impressions 为非空曝光数组。
- 曝光对象的 id 为区分大小写的唯一非空字符串，禁止首尾空白、C0、DEL、C1、行段分隔符和孤立代理码。end 为正数秒，observations 为非空采样数组。
- 采样对象的 time 与 end 同一时间原点，单位秒，0 ≤ time < end，按非降序输入。visible ∈ [0, 1]，foreground 只能为 JSON 布尔值。

## 判定边界

每个采样状态持续到下一不同时间或 end，区间左闭右开。首采样之前不计时。相邻合格区间合并，跨中断不累加。每次有效曝光只比较一次最长时长，无合格段时取 0。

|条件|处理|
|---|---|
|前台且 visible 等于或高于比例门槛|计时|
|后台或 visible 低于门槛|中断|
|最长时长等于或高于时长门槛|达标|
|最长时长低于门槛|未达标，CRITICAL / SHORT_RUN|
|同一曝光同一时间后续记录与首条状态相同|合并，WARNING / DUPLICATE_TIME|
|比例或前后台标记与该时间首条不同|整次曝光暂停判定，CRITICAL / TIME_CONFLICT|
|时间倒序、越界或曝光 id 重复|整份输入无效|

## 输出

JSON 根对象含 policy（两项门槛的拟议标记）、disclaimer（辅助核验声明）、visible_floor、duration_floor、results、alerts。数值输出均为去尾零的十进制字符串。

- results 按输入顺序，每项含 id、spans（合格区间数组，每段为两个端点组成的数组）、longest（精确秒数）、longest_ms（毫秒按 ROUND_HALF_UP 取整，仅展示）、passed（布尔值）。时间冲突时除 id 外均为 null。
- alerts 为预警数组，无预警时为空。每项含 id、level、code（见边界表）和 time（重复或冲突时刻的秒数，SHORT_RUN 为 null）。
- Markdown 展示门槛、声明、逐次区间和风险提示。输入或参数错误返回 1，错误写入标准错误。有效输入默认返回 0，开启严格模式后有 CRITICAL 返回 2，其余返回 0。演示含未达标和重复采样。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库命令行及脱敏演示。
- `test_engine.py` 覆盖边界、输入校验、报告及退出码。
