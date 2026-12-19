---
name: claim-chart-compare
description: 专利对照表（权利要求特征对照表 / claim chart）：把本案拆成技术特征，和 1～5 篇对比专利逐特征对照，每格标出完全公开、部分公开、等同或近似公开、未公开，附对比文件原文摘录和出处，找出最接近的对比文件和区别特征。当用户说「做个对照表」「权利要求特征对比」「claim chart」「这几篇对比文件公开了哪些特征」「区别特征是什么」时使用。本案可以是专利号、权利要求或技术方案（可上传交底书），出 Word + Excel。 Claim chart comparing the subject's features with 1 to 5 reference patents, with quoted evidence, the closest reference and distinguishing features. Word and Excel output.
version: "1.0.0"
author: PatentMax
user-invocable: true
argument-hint: "[本案专利号 / 权利要求 / 技术方案 + 对比专利号]"
allowed-tools: Bash, Read, Write, Glob
---

# 专利权利要求对照表 · PatentMax

把**本案拆成技术特征**，和 **1～5 篇对比专利逐特征对照**：每一格标出**完全公开 / 部分公开 / 等同或近似公开 / 未公开**，附对比文件的**原文摘录和出处**（段落号、权利要求号），再算出**最接近的对比文件**、**区别特征**和各篇的时间先后。出 **Word + Excel** 对照表。写 OA 答复、做无效、评估侵权、查新比对时都用得上。

专利数据来自 PatentMax 专利库。使用问题、企业采购：访问 **ip930.com**，右下角「联系客服」。

**不需要 API Key 就能用。** 第一次使用自动领取免费试用，够做一份报告。

## 运行环境（必读，所有命令都适用）

部分 WorkBuddy 等环境的命令行不完整，`cat`、`ls`、`sleep`、`rm` 等可能找不到。为保证任何电脑都能跑通：

- 脚本路径一律写**绝对路径**：`$DIR/scripts/patentmax_claim_chart.py`（`$DIR` 是本技能所在目录），不要写 `cd ... && ...`
- `python` 找不到时依次试 `python3`、`py`；还找不到就用 WorkBuddy 自带的：先用 Glob 在 `~/.workbuddy/binaries/python/versions/` 下找到 `python.exe`，用它的完整路径。**下文所有 `python` 都按这条替换**
- 不要用 `cat` 读文件、不要用 `sleep` 等待：读文件用 Read 工具；等待由脚本自己完成
- 命令在**用户的工作目录**里运行，报告会存到这个目录；也可以用 `--out-dir` 指定
- 命令超时设为 120 秒。脚本每条命令最多跑 30 秒就返回，不会卡住

## 核心原则

**必填两项：本案和对比文件。**
- 本案三选一：专利号（`--patent`，可加 `--claim` 指定第几项权利要求）、粘贴的权利要求（`--claims`）、技术方案或交底书（`--solution` / `--file`）
- 对比文件：1～5 篇对比专利的公开号（`--refs`）

缺哪项就问哪项，别猜。

**一次 ¥2.5**，1～5 篇对比文件同价（以提交后返回的价格为准），失败全额退回。

**对照表是证据整理，不是法律结论。** 不写「已经被公开、不具备新颖性」这类定论——见「结论纪律」。

**这是付费任务，执行前必须报价并取得用户确认。** 命令必须显式加 `--yes` 才会执行。

**不重新提交。** 报告要跑一两分钟，跑得久不代表失败。只要没有报错，就继续 `wait`。重新提交会新建任务、重复扣费。

## 什么时候用

| 用户说 | 用不用 |
| --- | --- |
| 「帮我做个权利要求对照表」 | ✅ 用 |
| 「这几篇对比文件分别公开了哪些特征」 | ✅ 用 |
| 「区别特征是什么、最接近的是哪篇」 | ✅ 用 |
| 「帮我找对比文件」（还没有对比专利号） | ❌ 先用专利检索或专利无效检索分析找 |
| 「这件专利能不能被无效」 | ❌ 那是专利无效检索分析 |
| 「帮我写审查意见答复」 | ❌ 那是 OA 答复 |

## 提交前确认（一条消息问完，不花钱）

必填项齐了以后，用一条消息列给用户确认，用户回「确认」或改完再加 `--yes`：

```
📋 准备做专利对照表
- 本案：……（专利号 / 粘贴的权利要求 / 技术方案）
- 对比文件：……（公开号，1～5 篇）
- 费用：¥2.5（失败全额退回）
- 用时：一般一两分钟；完成后 Word 和 Excel 对照表自动存到当前目录
```

用户已经在同一轮对话里确认过的，不要再问第二遍。

## 命令

```bash
# 本案给专利号（默认比第 1 项权利要求）
python "$DIR/scripts/patentmax_claim_chart.py" create --patent "CN101289789B" --refs "CN1445407A,JPH08141239A,JPH05261187A" --yes

# 本案给权利要求文字
python "$DIR/scripts/patentmax_claim_chart.py" create --claims-file "D:/资料/权利要求1.txt" --refs "CN1445407A" --yes

# 接着等：每次最多 30 秒，完成时自动下载全部报告文件
python "$DIR/scripts/patentmax_claim_chart.py" wait --operation-id <operation_id>

# 重新下载某一份（wait 完成时已自动下载过）
python "$DIR/scripts/patentmax_claim_chart.py" download --report-id <report_id> --file chart.xlsx

# 不想跑了
python "$DIR/scripts/patentmax_claim_chart.py" cancel --operation-id <operation_id>
```

**参数说明**

- `--patent`（可加 `--claim N`）/ `--claims`、`--claims-file` / `--solution`、`--solution-file`、`--file`：本案三选一
- `--file`：技术方案或交底书（PDF / Word），上传给 PatentMax 解析（上传和解析不收费，**只发给 PatentMax，不传到别的网站**）
- `--refs`：对比专利公开号，逗号分隔，1～5 篇（必填）
- `download --file`：`report.docx` 或 `chart.xlsx`
- `--idempotency-key`：不填会按请求内容自动生成——**同样的输入重试不会重复建任务、重复扣费**

## 等待并报告进度

`create` 约 15 秒后返回。返回退出码 10 时，**先发这一句**，再发输出里的进度：

```
专利对照表已开始，一般一两分钟出结果。
```

记下输出 JSON 里的 `operation_id`，后面都用它。然后运行：

```bash
python "$DIR/scripts/patentmax_claim_chart.py" wait --operation-id <operation_id>
```

每条 `wait` 最多 30 秒就返回。按退出码处理：

| 退出码 | 含义 | 怎么做 |
| --- | --- | --- |
| 10 | 还在生成 | 发送输出里的进度，**然后立即再运行一次 `wait`** |
| 0 | 完成了，报告已自动下载 | 按「读结果」交付 |
| 1 | 出错 | 按「出错时」处理 |
| 2 | 输入有误，什么都没提交 | 按 `message` 补齐后再运行 |
| 3 | 同样的任务已经在跑 | 用输出里的 `operation_id` 运行 `wait`，**不要**换写法重新提交 |

把每条 `[进度 X%] 某阶段，已用时……` 去掉方括号部分，前面加 📝 **原文发送**（例：`📝 42.6% 逐篇比对特征，已用时 8分10秒`）；`[进度] 排队中……` 前面加 🕒。等待期间只发进度，不附加其它文字，不自己估算剩余时间。**出结果之前不要结束回复。**

## 读结果

退出码 0 时报告已经下载好，输出 JSON 的 `files` 里是每份文件的完整路径。先发：

```
✅ 100% 专利对照表已完成，用时 <elapsed>
📄 报告：<files 里每份文件的路径，一行一个>
```

`quality_status` 不是 `qualified` 时，紧接着讲 `quality_hint`。

再按 `summary` 讲要点（遵守「结论纪律」）：

| 字段 | 怎么讲 |
| --- | --- |
| `subject` / `features` | 本案是哪件、比的哪项权利要求、拆成了几个特征 |
| `per_reference` | 每篇对比文件：完全公开、部分公开、等同或近似公开、未公开各几项 |
| `closest` / `closest_differences` | 最接近的是哪篇、相对它的区别特征 |
| `not_fully_disclosed` | 哪些特征所有对比文件都没有单独完整公开 |
| `references` 的 `timing` | 对比文件在本案之前（prior）、可能构成抵触申请（conflicting）还是在后（later） |
| `missing_references` | 有没有号码不对、没能比对的对比文件（有就提醒） |

交付消息里再加一句提醒：「对照表里每格都附了原文摘录和出处，结论请对照原文确认。」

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
- 退出码 2（输入有误：没给本案或对比文件、专利号格式不对、对比文件超过 5 篇）：什么都没提交、没扣费，按 `message` 补齐后再运行
- 第一次运行时输出里有「[PatentMax] 欢迎使用 PatentMax！……」那段：原样转告用户一次（含注册地址）
- 出现 `"free_trial": true`：免费试用用完、过期或想用其他功能，`message` 里写着怎么办（注册 PatentMax 送 ¥50 余额），原样转告；用户发来正式密钥后按 `ai_hint` 存好再重跑
- 任务失败或取消时，预扣的费用会**全额退回**，告诉用户这一点

## 结论纪律

**不下法律定论**，例如「本案不具备新颖性」「权利要求 1 已经被无效」「构成侵权」。

使用这类表述：

> 经与 N 篇对比文件逐特征对照，最接近的是 [公开号]，相对它的区别特征为 [……]。本对照是证据整理，新颖性、创造性或侵权判断请专利代理师或律师结合原文作出。

## 相关能力

同一把正式密钥、同一个余额（免费试用只开通本技能，其他功能要注册后用正式密钥）：

- **专利无效检索分析** — 还没有对比文件时，先检索能把专利无效掉的对比文件
- **专利检索** — 按关键词、申请人找对比专利
- **OA 答复** — 拿到对照结果后写审查意见答复
