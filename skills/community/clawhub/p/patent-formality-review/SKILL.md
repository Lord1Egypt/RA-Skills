---
name: patent-formality-review
description: 专利申请文件形式自查：递交前几秒钟查一遍申请文件的形式问题——权利要求引用关系、多项从属、不确定用语、附图标记前后不一致、说明书和摘要的格式要求等，逐条给出位置、依据和改法，分「必须改 / 建议改 / 提示」三档。当用户说「帮我查查申请文件格式」「递交前自查一下」「权利要求引用对不对」「附图标记有没有写错」「形式审查会不会被挑」时使用。支持上传 Word / PDF 或粘贴全文，出一份 Word 意见。 Quick formality self-check of a Chinese patent application before filing, covering claim dependency, indefinite terms and reference numerals, with fixes and a Word report.
version: "1.0.0"
author: PatentMax
user-invocable: true
argument-hint: "[申请文件 Word / PDF，或全文 / 专利类型]"
allowed-tools: Bash, Read, Write, Glob
---

# 专利申请文件形式检查 · PatentMax

申请文件写好、**递交之前**，几秒钟查一遍**形式问题**：权利要求的引用关系和多项从属、「约」「左右」「或其他合适的材料」这类不确定用语、附图标记前后不一致、说明书各部分和摘要的格式要求等，依据专利法实施细则和审查指南逐条给出**位置、原文、问题、改法**，分「必须改 / 建议改 / 提示」三档，出一份 **Word 自查意见**。

专利数据来自 PatentMax 专利库。使用问题、企业采购：访问 **ip930.com**，右下角「联系客服」。

**不需要 API Key 就能用。** 第一次使用自动领取免费试用，够做一份报告。

## 运行环境（必读，所有命令都适用）

部分 WorkBuddy 等环境的命令行不完整，`cat`、`ls`、`sleep`、`rm` 等可能找不到。为保证任何电脑都能跑通：

- 脚本路径一律写**绝对路径**：`$DIR/scripts/patentmax_formal_check.py`（`$DIR` 是本技能所在目录），不要写 `cd ... && ...`
- `python` 找不到时依次试 `python3`、`py`；还找不到就用 WorkBuddy 自带的：先用 Glob 在 `~/.workbuddy/binaries/python/versions/` 下找到 `python.exe`，用它的完整路径。**下文所有 `python` 都按这条替换**
- 不要用 `cat` 读文件、不要用 `sleep` 等待：读文件用 Read 工具；等待由脚本自己完成
- 命令在**用户的工作目录**里运行，报告会存到这个目录；也可以用 `--out-dir` 指定
- 命令超时设为 120 秒。脚本每条命令最多跑 30 秒就返回，不会卡住

## 核心原则

**必填一项：申请文件。** 最好让用户直接给 Word（`--file`），PDF 也行；也可以给整篇文本（`--text-file`）或分栏给权利要求书（`--claims-file`，说明书、摘要可选）。用户没给就先问。

**一次 ¥0.5**（以提交后返回的价格为准），失败全额退回。

**只查形式，不查新颖性创造性。** 用户还想知道能不能授权、有没有对比文件，推荐「专利预审」。

**这是付费任务，执行前必须报价并取得用户确认。** 命令必须显式加 `--yes` 才会执行。

**不重新提交。** 报告要跑几秒到一分钟，跑得久不代表失败。只要没有报错，就继续 `wait`。重新提交会新建任务、重复扣费。

## 什么时候用

| 用户说 | 用不用 |
| --- | --- |
| 「帮我查查申请文件有没有格式问题」 | ✅ 用 |
| 「递交前自查一下权利要求引用」 | ✅ 用 |
| 「附图标记、不确定用语有没有问题」 | ✅ 用 |
| 「审查员会怎么看、能不能授权」 | ❌ 那是专利预审（含新颖性创造性） |
| 「这个方案能不能申请专利」（还没写申请文件） | ❌ 那是申请前新创性评估 |
| 「收到审查意见通知书了」 | ❌ 那是 OA 答复 |

## 提交前确认（一条消息问完，不花钱）

必填项齐了以后，用一条消息列给用户确认，用户回「确认」或改完再加 `--yes`：

```
📋 准备做形式自查
- 申请文件：……（文件名，或「粘贴的全文」）
- 费用：¥0.5（失败全额退回）
- 用时：几秒到一分钟；完成后 Word 自查意见自动存到当前目录
```

用户已经在同一轮对话里确认过的，不要再问第二遍。

## 命令

```bash
# 给申请文件 Word（最好）或 PDF
python "$DIR/scripts/patentmax_formal_check.py" create --file "D:/资料/申请文件.docx" --yes

# 分栏：权利要求书必填，说明书、摘要可选
python "$DIR/scripts/patentmax_formal_check.py" create --claims-file "D:/资料/权利要求书.txt" --description-file "D:/资料/说明书.txt" --yes

# 接着等：每次最多 30 秒，完成时自动下载全部报告文件
python "$DIR/scripts/patentmax_formal_check.py" wait --operation-id <operation_id>

# 重新下载某一份（wait 完成时已自动下载过）
python "$DIR/scripts/patentmax_formal_check.py" download --report-id <report_id> --file report.docx

# 不想跑了
python "$DIR/scripts/patentmax_formal_check.py" cancel --operation-id <operation_id>
```

**参数说明**

- `--file`：申请文件，Word（.docx / .doc）、PDF 会上传给 PatentMax 解析（上传和解析不收费，**只发给 PatentMax，不传到别的网站**）；.txt / .md 直接按全文读
- `--text-file`：申请文件全文的文本文件
- `--claims-file` / `--description-file` / `--abstract-file` / `--title`：分栏提交，权利要求书必填
- `--type`：发明 / 实用新型（可选）
- `--idempotency-key`：不填会按请求内容自动生成——**同样的输入重试不会重复建任务、重复扣费**

## 等待并报告进度

`create` 约 15 秒后返回。返回退出码 10 时，**先发这一句**，再发输出里的进度：

```
形式自查已开始，一般几秒到一分钟出结果。
```

记下输出 JSON 里的 `operation_id`，后面都用它。然后运行：

```bash
python "$DIR/scripts/patentmax_formal_check.py" wait --operation-id <operation_id>
```

每条 `wait` 最多 30 秒就返回。按退出码处理：

| 退出码 | 含义 | 怎么做 |
| --- | --- | --- |
| 10 | 还在生成 | 发送输出里的进度，**然后立即再运行一次 `wait`** |
| 0 | 完成了，报告已自动下载 | 按「读结果」交付 |
| 1 | 出错 | 按「出错时」处理 |
| 2 | 输入有误，什么都没提交 | 按 `message` 补齐后再运行 |
| 3 | 同样的任务已经在跑 | 用输出里的 `operation_id` 运行 `wait`，**不要**换写法重新提交 |

把每条 `[进度 X%] 某阶段，已用时……` 去掉方括号部分，前面加 📝 **原文发送**（例：`📝 42.6% 检查权利要求引用关系，已用时 8分10秒`）；`[进度] 排队中……` 前面加 🕒。等待期间只发进度，不附加其它文字，不自己估算剩余时间。**出结果之前不要结束回复。**

## 读结果

退出码 0 时报告已经下载好，输出 JSON 的 `files` 里是每份文件的完整路径。先发：

```
✅ 100% 形式自查已完成，用时 <elapsed>
📄 报告：<files 里每份文件的路径，一行一个>
```

`quality_status` 不是 `qualified` 时，紧接着讲 `quality_hint`。

再按 `summary` 讲要点：

| 字段 | 怎么讲 |
| --- | --- |
| `counts` | 必须改（`must`）、建议改（`should`）、提示（`hint`）各几处，开头先讲 |
| `top_issues` | 逐条讲：哪部分、哪个位置、原文、什么问题、怎么改（必须改的排在前面） |
| `claims` / `paragraphs` | 读到了几项权利要求、几段说明书（用来确认文件读全了） |

交付消息里再加一句提醒：「形式自查只看格式和写法，不判断新颖性创造性；改完请专利代理师复核后再递交。」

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
- 退出码 2（输入有误：没给申请文件、文件格式不支持、专利类型写错）：什么都没提交、没扣费，按 `message` 补齐后再运行
- 提示「没有从申请文件中识别出权利要求书」：请用户确认是完整申请文件（带「权利要求书」标题），或改用 `--claims-file` 分栏提交
- 第一次运行时输出里有「[PatentMax] 欢迎使用 PatentMax！……」那段：原样转告用户一次（含注册地址）
- 出现 `"free_trial": true`：免费试用用完、过期或想用其他功能，`message` 里写着怎么办（注册 PatentMax 送 ¥50 余额），原样转告；用户发来正式密钥后按 `ai_hint` 存好再重跑
- 任务失败或取消时，预扣的费用会**全额退回**，告诉用户这一点

## 结论纪律

**不说「格式完全没问题」「一定能通过形式审查」。** 没查出问题时这样说：

> 按专利法实施细则和审查指南的常见形式要求逐项检查，未发现需要修改的问题。本结果是递交前的自查参考，不代表审查结论。

## 相关能力

同一把正式密钥、同一个余额（免费试用只开通本技能，其他功能要注册后用正式密钥）：

- **专利预审** — 除了形式，再查实质问题和新颖性创造性，给 A/B/C 结论
- **专利全文翻译** — 中文申请文件译成英文递交稿
- **OA 答复** — 递交后收到审查意见通知书时用
