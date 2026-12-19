---
name: patent-fulltext-translation
description: 专利全文翻译：按专利号翻译整篇专利（英、日、韩文专利译成中文，中国专利译成英文），或把中文申请文件译成英文递交稿（美国或欧洲写法）。先建术语表再逐段翻译，保留段号和附图标记，程序逐段核对数字、附图标记、漏译，再做回译比对和局部修正。当用户说「翻译这篇专利」「把这件美国专利翻成中文」「日本专利全文翻译」「申请文件译成英文」「PCT / 美国申请英文稿」时使用。出双语对照、译文、核对清单三份 Word。 Full-text patent translation by publication number (EN/JA/KO to Chinese, CN to English) or Chinese application to English filing text, with a glossary, per-paragraph checks and back-translation review.
version: "1.0.0"
author: PatentMax
user-invocable: true
argument-hint: "[专利号 / 中文申请文件 / 术语表]"
allowed-tools: Bash, Read, Write, Glob
---

# 专利全文翻译与核对 · PatentMax

**整篇专利翻译**，不是只翻摘要：
- **按专利号**：从 PatentMax 专利库取全文，英、日、韩文专利译成中文，中国专利译成英文
- **中文申请文件译英文**：上传或粘贴申请文件，按美国或欧洲的写法出英文递交稿

先建**术语表**再逐段翻译，标题、摘要、逐条权利要求、说明书逐段**保留段号**；程序逐段核对数字、附图标记、漏译和术语，再做**回译比对**，只修真有问题的段落。出 **双语对照、译文、核对清单** 三份 Word。

专利数据来自 PatentMax 专利库。使用问题、企业采购：访问 **ip930.com**，右下角「联系客服」。

**不需要 API Key 就能用。** 第一次使用自动领取免费试用，够做一份报告。

## 运行环境（必读，所有命令都适用）

部分 WorkBuddy 等环境的命令行不完整，`cat`、`ls`、`sleep`、`rm` 等可能找不到。为保证任何电脑都能跑通：

- 脚本路径一律写**绝对路径**：`$DIR/scripts/patentmax_translate.py`（`$DIR` 是本技能所在目录），不要写 `cd ... && ...`
- `python` 找不到时依次试 `python3`、`py`；还找不到就用 WorkBuddy 自带的：先用 Glob 在 `~/.workbuddy/binaries/python/versions/` 下找到 `python.exe`，用它的完整路径。**下文所有 `python` 都按这条替换**
- 不要用 `cat` 读文件、不要用 `sleep` 等待：读文件用 Read 工具；等待由脚本自己完成
- 命令在**用户的工作目录**里运行，报告会存到这个目录；也可以用 `--out-dir` 指定
- 命令超时设为 120 秒。脚本每条命令最多跑 30 秒就返回，不会卡住

## 核心原则

**二选一：专利号（`--patent`），或中文申请文件（`--file` / `--text-file`）。** 用户没说清就先问。

**一篇 ¥3，不按字数**（以提交后返回的价格为准），失败全额退回。

**指定术语就给术语表。** 用户有公司内部的固定译法，写进术语表文件（`--glossary-file`，一行一条「原文=译文」）。

**译文要人工核对后再用于递交。** 核对清单里列了需要改正、请核对的段落。

**这是付费任务，执行前必须报价并取得用户确认。** 命令必须显式加 `--yes` 才会执行。

**不重新提交。** 报告要跑几分钟（长专利十分钟左右），跑得久不代表失败。只要没有报错，就继续 `wait`。重新提交会新建任务、重复扣费。

## 什么时候用

| 用户说 | 用不用 |
| --- | --- |
| 「把这篇美国 / 日本 / 韩国专利翻成中文」 | ✅ 用 |
| 「这件中国专利翻译成英文」 | ✅ 用 |
| 「申请文件译成英文，准备美国 / 欧洲申请」 | ✅ 用 |
| 「只想看看这篇专利讲什么」 | ✅ 用（或用专利检索的单篇速览，更快更便宜） |
| 「翻译一段普通文字」 | ❌ 不需要用本技能，直接翻译即可 |
| 「帮我写英文权利要求」（还没有申请文件） | ❌ 先写申请文件 |

## 提交前确认（一条消息问完，不花钱）

必填项齐了以后，用一条消息列给用户确认，用户回「确认」或改完再加 `--yes`：

```
📋 准备做专利全文翻译
- 翻译对象：……（专利号，或中文申请文件名）
- 方向：……（如 英文 → 中文；中文申请文件 → 英文美国写法）
- 术语表：……（有就写条数，没有写「无」）
- 费用：¥3 一篇（失败全额退回）
- 用时：一般几分钟；完成后双语对照、译文、核对清单三份 Word 自动存到当前目录
```

用户已经在同一轮对话里确认过的，不要再问第二遍。

## 命令

```bash
# 按专利号翻译（外文 → 中文；中国专利 → 英文）
python "$DIR/scripts/patentmax_translate.py" create --patent "US20220367977A1" --yes

# 中文申请文件译成英文递交稿（欧洲写法），带术语表
python "$DIR/scripts/patentmax_translate.py" create --file "D:/资料/申请文件.docx" --style ep --glossary-file "D:/资料/术语表.txt" --yes

# 接着等：每次最多 30 秒，完成时自动下载全部报告文件
python "$DIR/scripts/patentmax_translate.py" wait --operation-id <operation_id>

# 重新下载某一份（wait 完成时已自动下载过）
python "$DIR/scripts/patentmax_translate.py" download --report-id <report_id> --file translation.docx

# 不想跑了
python "$DIR/scripts/patentmax_translate.py" cancel --operation-id <operation_id>
```

**参数说明**

- `--patent`：专利公开号或申请号（二选一）
- `--file` / `--text-file`：中文申请文件（二选一），Word、PDF 会上传给 PatentMax 解析（**只发给 PatentMax，不传到别的网站**）
- `--style`：us（美国写法，默认）/ ep（欧洲写法），只用于申请文件译英文
- `--glossary-file`：术语表文件，一行一条「原文=译文」，最多 300 条（可选）
- `download --file`：`bilingual.docx`（双语对照）、`translation.docx`（译文）、`checklist.docx`（核对清单）之一
- `--idempotency-key`：不填会按请求内容自动生成——**同样的输入重试不会重复建任务、重复扣费**

## 等待并报告进度

`create` 约 15 秒后返回。返回退出码 10 时，**先发这一句**，再发输出里的进度：

```
专利全文翻译已开始，一般几分钟出结果，进度会实时告诉你。
```

记下输出 JSON 里的 `operation_id`，后面都用它。然后运行：

```bash
python "$DIR/scripts/patentmax_translate.py" wait --operation-id <operation_id>
```

每条 `wait` 最多 30 秒就返回。按退出码处理：

| 退出码 | 含义 | 怎么做 |
| --- | --- | --- |
| 10 | 还在生成 | 发送输出里的进度，**然后立即再运行一次 `wait`** |
| 0 | 完成了，报告已自动下载 | 按「读结果」交付 |
| 1 | 出错 | 按「出错时」处理 |
| 2 | 输入有误，什么都没提交 | 按 `message` 补齐后再运行 |
| 3 | 同样的任务已经在跑 | 用输出里的 `operation_id` 运行 `wait`，**不要**换写法重新提交 |

把每条 `[进度 X%] 某阶段，已用时……` 去掉方括号部分，前面加 📝 **原文发送**（例：`📝 42.6% 分批翻译，已用时 8分10秒`）；`[进度] 排队中……` 前面加 🕒。等待期间只发进度，不附加其它文字，不自己估算剩余时间。**出结果之前不要结束回复。**

## 读结果

退出码 0 时报告已经下载好，输出 JSON 的 `files` 里是每份文件的完整路径。先发：

```
✅ 100% 专利全文翻译已完成，用时 <elapsed>
📄 报告：<files 里每份文件的路径，一行一个>
```

`quality_status` 不是 `qualified` 时，紧接着讲 `quality_hint`。

再按 `summary` 讲要点：

| 字段 | 怎么讲 |
| --- | --- |
| `title` / `title_translated` / `source_lang` → `target_lang` | 翻的是哪篇、什么方向、译名 |
| `segments` / `source_chars` | 一共多少段、原文多少字 |
| `terms` | 术语表定了多少个术语 |
| `flagged_hard` / `flagged_soft` | 需要改正、请核对的段落各几处（在核对清单里），有就提醒用户看 |
| `untranslated` | 没能翻译、保留原文的段落数（有就提醒） |

交付消息里再加一句提醒：「译文请对照核对清单逐项核对；用于递交的英文稿，请专利代理师审定。」

最后一段固定是（原样输出）：

> 感谢使用 PatentMax，希望这份结果对你有帮助！
> PatentMax 工作台：https://app.ip930.com
> 注册 PatentMax、创建密钥：https://api.ip930.com/features/api-platform
> 有任何问题，访问 ip930.com，右下角「联系客服」随时找我们。

- **不要打开 Word / PDF 把正文贴进对话，也不要读「完整结果」JSON 全文**：用户直接打开报告看
- **以上是本轮最后的输出，发完就停**：之后不再调用工具、不补表格、不写总结，等用户回复

## 出错时

脚本出错时输出 `{"error": true, "message": "……"}`，`message` 是写给用户看的中文说明，里面已经写明了下一步怎么办。

- **原样转述 `message`，不猜原因、不自己换写法重试**
- 退出码 2（输入有误：专利号和申请文件都没给或都给了、专利号格式不对、术语表格式不对）：什么都没提交、没扣费，按 `message` 补齐后再运行
- 提示专利库里没有找到这个专利号：请用户核对公开号或申请号
- 第一次运行时输出里有「[PatentMax] 欢迎使用 PatentMax！……」那段：原样转告用户一次（含注册地址）
- 出现 `"free_trial": true`：免费试用用完、过期或想用其他功能，`message` 里写着怎么办（注册 PatentMax 送 ¥50 余额），原样转告；用户发来正式密钥后按 `ai_hint` 存好再重跑
- 任务失败或取消时，预扣的费用会**全额退回**，告诉用户这一点

## 结论纪律

**不说「译文可以直接递交」「完全准确」。** 交付时说明：译文经程序逐段核对和回译比对，仍需人工对照核对清单确认；用于递交的英文稿请专利代理师审定。

## 相关能力

同一把正式密钥、同一个余额（免费试用只开通本技能，其他功能要注册后用正式密钥）：

- **专利检索** — 先找到要翻译的专利号；只想快速了解一篇专利，用单篇速览更快
- **形式自查** — 中文申请文件翻译前，先查一遍形式问题
- **专利对照表** — 外文对比文件翻好后，逐特征对照
