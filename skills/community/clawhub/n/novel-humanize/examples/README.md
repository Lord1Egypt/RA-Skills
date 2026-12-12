# 样例文件

这一组是**实际运行脚本生成**的样例，不是手写示意。用来确认"这个技能到底产出什么"。

| 文件 | 用途 |
|---|---|
| `ai-draft-sample.txt` | 典型 AI 味输入：缓冲比喻、模板神态、解说腔、对偶否定句、段尾升华 |
| `revised-sample.txt` | 按 [human-craft.md](../references/human-craft.md) 第 7 节流程改出的底稿 |
| `names-sample.txt` | 一行一个人名；短稿自动识别不可靠，演示显式传入 |
| `lint-before-sample.md` | `lint_ai_tells.py` 对 AI 稿的真实报告 |
| `lint-after-sample.md` | 同一脚本对改稿的真实报告 |

文件名用英文连字符风格，与 `references/` 保持一致；文件内的中文标题按稿件内容保留中文。

## 复现命令

从技能根目录运行：

```bash
# 1. 改前体检
python3 scripts/lint_ai_tells.py examples/ai-draft-sample.txt --genre general --md /tmp/体检_改前.md --top 6

# 2. 保真校验（短稿务必显式传人物表）
python3 scripts/check_fidelity.py examples/ai-draft-sample.txt examples/revised-sample.txt \
  --names-file examples/names-sample.txt

# 3. 改后体检
python3 scripts/lint_ai_tells.py examples/revised-sample.txt --genre general --md /tmp/体检_改后.md --top 6
```

实际输出：

- 改前：4 段 / 185 字 / 机器味指数 27.0/千字（高），四段各命中 6–7 分。
- 保真：通过，人名 1 个（指定），185→204 字（+10%），对白段 2→4（软警告，属有意改动）。
- 改后：6 段 / 204 字 / 机器味指数 0.0/千字（低），无段落命中核心规则。

两份报告都带 `样本不足 600 字` 提示——这是刻意的：短稿密度按千字折算会放大单条命中，指数只用于定位段落，不能和整章横向比较。

## 这组样例说明了什么

1. **体检定位的是段落，不是判决**：改前报告直接指出第 1 段的"缓冲比喻 + 一丝情绪 + 模板神态 + 段尾点题"，改的时候逐条处理即可。
2. **改稿不靠同义替换**：删情绪命名、补倒茶这个礼数动作、把对白改成潜台词、用暖气片和铲雪声替代"雨在哭泣"。
3. **保真和"补细节"不打架**：改稿多了 19 字，通过保真校验；若新增的是线索数字，用 `--strict-numbers` 复核。
4. **改后指数 0 不等于高枕无忧**：还要按 [ai-tells.md](../references/ai-tells.md) 第 8 节查分布特征，并由作者亲笔过一遍。
