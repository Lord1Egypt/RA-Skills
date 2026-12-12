# 小说去 AI 味（novel-humanize）

把 AI 味的小说稿改得像一个具体的人写的。只改"怎么说"，不改情节、人物、设定、伏笔、专名。纯本地运行，不需要 API key，不上传稿件。当前版本：**1.0.4**。

## 快速开始

```bash
# 1. 备份原稿（必做）
cp 稿件.txt 稿件.txt.bak

# 2. 改前体检
python3 scripts/lint_ai_tells.py 稿件.txt --genre webnovel --md 体检_改前.md

# 3. 改写后：保真校验 + 改后体检
python3 scripts/check_fidelity.py 稿件.txt 改稿.txt --names-file 人物表.md
python3 scripts/lint_ai_tells.py 改稿.txt --genre webnovel --md 体检_改后.md
```

完整流程（体裁/视角/关系确认、逐段改写手法、复检迭代、交付三件套）见 [SKILL.md](SKILL.md)。

## 目录结构

```
novel-humanize/
├── SKILL.md                  # 入口：触发条件 + 0–7 步流程 + 脚本表
├── README.md                 # 本文件：导航与快速开始
├── _meta.json                # 发布元数据
├── scripts/                  # 脚本（下划线命名）
│   ├── lint_ai_tells.py      # 规则驱动的 AI 味体检
│   ├── check_fidelity.py     # 保真校验（专名/数字/书名号/字数）
│   ├── style_profile.py      # 文本统计指纹与作者样本对比
│   ├── ai_check.py           # 检测结果手工录入与多轮对比
│   ├── safe_io.py            # 统一文件读取与错误提示
│   └── test_scripts.py       # 单元测试
├── references/               # 参考文档（连字符命名）
│   ├── ai-tells.md           # 病灶清单：识别特征与改法
│   ├── human-craft.md        # 手法库：具体 / 人情世故 / 潜台词
│   ├── genre-notes.md        # 四体裁差异与豁免
│   ├── style-profile.md      # 作者风格档案怎么建
│   ├── lint-rules.json       # 体检规则（正则、权重、白名单、阈值）
│   └── faq.md                # 常见问题与冲突仲裁
└── examples/                 # 真实运行生成的样例
    ├── ai-draft-sample.txt   # 典型 AI 味输入
    ├── revised-sample.txt    # 改出的底稿
    ├── names-sample.txt      # 人物表
    ├── lint-before-sample.md # 改前体检报告
    ├── lint-after-sample.md  # 改后体检报告
    └── README.md             # 复现命令与输出解读
```

命名约定：`scripts/` 下用下划线（Python 模块惯例），`references/` 与 `examples/` 下用连字符（文档与样例惯例）。示例文件内的中文标题保持中文，文件名统一用英文连字符，避免两种命名风格混用。`style_profile.py`（脚本）与 `style-profile.md`（文档）一一对应，前者算，后者讲。

## 文档导航

| 你要做什么 | 看哪里 |
|---|---|
| 判断这个技能适不适用 | [SKILL.md](SKILL.md)「路由对照表」、[faq.md](references/faq.md) 第 1 节（含命中/不命中的完整请求示例） |
| 不知道病灶怎么改 | [ai-tells.md](references/ai-tells.md) |
| 想写出人味 | [human-craft.md](references/human-craft.md) |
| 处理网文 / 言情 / 悬疑 / 文学 | [genre-notes.md](references/genre-notes.md) |
| 有作者样本，想对齐口吻 | [style-profile.md](references/style-profile.md) |
| 规则误报、阈值、白名单 | [lint-rules.json](references/lint-rules.json) + [faq.md](references/faq.md) 第 4 节 |
| 体检 0 分但检测器仍判 AI | [ai-tells.md](references/ai-tells.md) 第 8 节 |
| 保真失败、数字新增冲突 | [faq.md](references/faq.md) 第 3 节 |
| 先看一份产出长什么样 | [examples/README.md](examples/README.md) |

## 脚本一览

| 脚本 | 主要参数 | 退出码 |
|---|---|---|
| `lint_ai_tells.py <稿件>` | `--genre` `--json` `--md` `--top` `--rules` | 0 完成 / 2 输入或规则错误 |
| `lint_ai_tells.py --batch 目录` | `--genre` `--json` `--md` `--top`（递归扫描 `.txt`/`.md`，≤100 文件） | 0 完成 / 2 目录或文件错误 |
| `check_fidelity.py <原稿> <改稿>` | `--names` `--names-file` `--max-drift` `--strict-numbers` `--json` | 0 通过 / 1 硬差异 / 2 输入错误 |
| `style_profile.py <稿件>` | `--compare 作者样本 改稿` `--json` | 0 完成 / 2 输入错误 |
| `ai_check.py <稿件>` | `--record --ai 0.42` `--compare` `--source` `--note` | 0 完成 / 2 用法或写入错误 |

所有脚本只依赖 Python 标准库；诊断信息走 stderr，stdout 可直接被脚本解析。退出码逐脚本明细以 [faq.md](references/faq.md) 第 5 节为准，这里只列常用值。

## 测试

从技能根目录运行：

```bash
python3 -m unittest scripts.test_scripts
```

## 边界

UTF-8 纯文本（`.txt` / `.md`），单次建议不超过 8000 字（约一章），超长按章处理。单文件硬上限 20MB，批量目录上限 100 个文件；非 UTF-8 不猜编码，给转码命令。不处理论文、公文、营销文案，不做错别字/零宽字符等对抗式规避，不承诺通过任何 AI 检测器。详细边界见 [faq.md](references/faq.md) 第 1 节。
