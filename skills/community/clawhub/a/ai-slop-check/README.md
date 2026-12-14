# ai-slop-check

> 文章读着有股「AI 塑料味」？ai-slop-check 是一个离线 AI 味检测工具，扫文案里的破折号滥用、伪精确数字、黑话词、空转抒情等特征，标出可疑处供人工过一眼。规则进 yaml 不进代码，可自我更新。用法：把草稿丢给它扫一遍。

中文内容 AI 味离线检测。参考 humanizer（Wikipedia Signs of AI writing）的 24 类模式，但补上了中文互联网特有的 AI 味特征（伪精确数字、心智模型/飞轮黑话、上一秒下一秒等），这些是英文词表覆盖不到的。

## 快速开始

```bash
# 扫草稿
python3 scripts/check_prose.py 草稿.md

# JSON 输出（供流水线编排）
python3 scripts/check_prose.py 草稿.md --json
```

退出码：`0` 未发现明显 AI 味（或仅 P2 提示）/ `1` 发现 P0/P1 级 AI 味 / `-1` 出错。

## 三级判定（宁缺毋滥）

- **P0**：硬伤（当前暂无，留待校准）
- **P1**：明显 AI 味，建议改（破折号×2+、伪精确数字、黑话词×2+、高频过渡词）
- **P2**：轻微提示（空转抒情、虚空否定、段落过均匀、结尾升华）

> 原则：宁可少报、报得准，不要滥报。真人（尤其中文作者）也爱用破折号、「不是X而是Y」，所以这些特征都设了阈值，避免误伤作者自己的文风。

## 规则维护（改 rules.yaml）

特征不写死在代码里，全部在 `references/rules.yaml`，分三类：

- `patterns`：可正则匹配的句式/标点
- `keywords`：高频 AI 味词汇（设阈值）
- `structural`：结构层特征（段落均匀度、结尾升华）

每周轮询发现新 AI 味，往 yaml 加一条，下次检查自动就能拦。

## 和 humanizer 的关系

- humanizer 不是 Bonnie 的 skill，且词表是英文，覆盖不了中文黑话
- 本 skill 参考了 humanizer 的 24 类模式思路，中文化 + 新增中文特有特征
- 本 skill 只做「检测 + 标记」，不做「改写」

## License

MIT

---

巴扎嘿（AI 实操分享）· 博客：bonnieai.me · 更多 skill：ClawHub @bonniegeng-max
