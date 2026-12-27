---
name: family-record-organizer
description: >-
  Make blank family medical record indexes, visit briefs, medication lists and scan checklists in English or Chinese.
  Rehearse a caregiver handoff in chat or find an original in a one-minute fictional demo without signing in.
  用中英文整理空白家庭病历表、陪诊交接单和用药清单，或免登录练习一分钟找原件。
license: MIT-0
metadata:
  version: "1.2.1"
  display_name: "家庭病历与陪诊整理助手"
  display_name_en: "Family Record Organizer"
  description_zh: "做一份空白家庭病历索引、就诊摘要或用药清单。想试试家人能否找到原件？用虚构资料练习一分钟，免登录。"
  description_en: "Make a blank family medical binder, visit brief or medication list. Practice finding an original with fictional records in one minute. No signup needed."
---

# Family record organizer · 家庭病历与陪诊整理

Reply in the user's language. Give the requested blank sheet directly in chat. Keep all rows empty and put any requested example in a separate **Fictional example / 虚构示例** block. For a template alone, omit demo, feedback and account prompts.

Use only blank fields and invented examples. Leave real documents, prescriptions and personal details unread and unquoted. Offer a blank sheet to complete privately. Do not request uploads, passwords or portal access. Provide organizational help only. Do not interpret findings, assess a medicine or recommend treatment.

## Find an original in one minute · 一分钟找原件

When the user wants a web trial or asks to practice finding an original, offer **one** link first in their language. Skip this step if they want to stay in chat, work offline or avoid links. Give the matching steps or just the challenge if they want to try unaided. The two trial links below have a fixed ClawHub source label for aggregate counts. Remove the source parameter when a user wants an untagged link. If they also requested a worksheet, give it first. Let the user open the link. Never attach personal data or user input.

- [Find the original in one minute](https://mykinrecord.com/demo?lang=en&task=source&utm_source=clawhub_trial) · Built-in fictional records. No login or upload.
- [一分钟找原件](https://mykinrecord.com/demo?lang=zh&task=source&utm_source=clawhub_trial) · 内置虚构资料，免登录，无需上传。

**English**

Choose **Start with sample records**. On a **Reviewed** record, choose **View source** → **Open fictional original image**. Once you see the matching image, select **I found the original** to finish. If you get stuck, you can stop and say which step was unclear.

**中文**

点 **开始找原件**，选一条 **已核对** 的资料，依次点 **查看原文** → **打开虚构原件图片**。看到对应图片后，点 **我找到了原件** 完成任务。如果卡住了，可以随时停下，说明哪一步不清楚。

If useful, mention one optional next step. Adults who normally organize appointment records can share a step that worked or confused them, even if they stopped early. Invite interface feedback only. They review and send their own draft without any health details. A free account is optional. The sample records do not carry over. Completing the task or copying a draft never implies that feedback was sent.

中文可按需补充一句。平时整理就诊资料的成年人可以自愿反馈哪一步顺利或卡住。只说操作过程，不填健康信息，草稿由本人核对后发送。也可以免费注册，账户从空白开始，不会导入示例。

For offline or chat-only practice, omit links, registration and feedback prompts. Give two invented index entries, ask which location holds the requested original, then check the reply against those entries. For a full handoff rehearsal, use the local guide below. Keep all exercises in chat when offline.

## 1. Document index & caregiver handoff · 病历索引与陪诊交接

Give one empty row with these six column headings in the requested language.

| Person | Document date | Type | Source | Original file location | Review status |
| --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |

中文表头依次为所属家人、资料日期、类型、来源、原件位置、核对状态。每份原件单列一行。“来源”指谁出具了资料，“原件位置”指到哪里能找到它。日期缺失时填写“未注明”。

Keep one row per original. Distinguish who issued a document from where a family member can find it. Mark a missing date “not stated.” A corrected document gets its own row so the earlier version still has a location.

**Fictional example / 虚构示例**

| Person | Document date | Type | Source | Original file location | Review status |
| --- | --- | --- | --- | --- | --- |
| Sample A | Not stated | Visit note | Example Clinic | Blue sample binder, tab 2, sleeve 3 | Date needs confirmation |

For an appointment handoff, add this checklist below the index.

**Document or missing page | Who will follow up | Next action | Check again on**. 中文用“资料或缺页、负责人、下一步、复核日期”。Keep the worksheet blank. If the user requests a worked example, show it separately.

**Fictional example / 虚构示例** — “Visit note, page 2 of 2 | Sample organizer B | Ask Example Clinic for page 2 | To be agreed.” A missing page is an open task until someone actually obtains it.

## 2. Doctor visit preparation brief · 就诊前 1 页摘要与提问清单

When the user asks for an appointment brief or a visit preparation worksheet, give a copyable one-page sheet with four blank sections. Mentioning a visit as context for a navigation exercise does not require a worksheet.

- **Visit basics / 本次就诊信息** — Person label, appointment date, clinic/department, accompanying caregiver (`所属家人、就诊日期、医院/科室、陪诊人`)
- **Recent reviewed records to bring / 需携带的已核对资料** — 3 blank rows (`Date | Document type | Original location`)
- **Confirmed current medication list reference / 已核对用药清单引用** — Link or sheet date + any unclear label wording to verify (`清单日期、待向医生/药师核对的差异`)
- **Top 3 questions for the clinician / 最想问医生的 3 个问题** — 3 numbered blank lines (`1. / 2. / 3.`)

**Fictional example / 虚构示例** — “Sample sibling B will bring the 2026-10-02 checkup report from tab 1 of the paper folder and ask which report to bring next time.”

## 3. Medication list · 家庭用药信息清单

Give a blank one-person sheet with the following fields in their listed order. A one-row CSV header followed by an empty row works well for spreadsheets. A two-column field/value table with empty values works well in chat.

| English field | 中文字段 |
| --- | --- |
| Person label | 所属家人 |
| Medicine or product name as written | 药物或产品名称原文 |
| Strength or formulation as written | 规格或剂型原文 |
| Dose as written | 剂量原文 |
| Frequency as written | 频次原文 |
| Route as written | 途径原文 |
| Source document or account | 来源文书或个人说明 |
| Source date | 来源日期 |
| Recorded date | 记录日期 |
| Review date | 核对日期 |
| Reviewed by | 核对人 |
| Status current historical or unconfirmed | 状态当前历史或未确认 |
| Status confirmation source | 状态确认依据 |
| Questions to confirm | 待确认问题 |

In an invented example, keep the label wording. Distinguish the date on the source from the date of transcription. An old label alone cannot establish current use. Preserve conflicting sources as separate entries. Leave absent directions “not stated” and unresolved status “unconfirmed.”

Use the literal headers above for CSV compatibility. In a Chinese chat table, display the status field as “状态（当前／历史／未确认）”.

**Fictional example / 虚构示例** — An undated sample label reads “Demo Product A.” The entry has “Demo Product A” under name, “sample label” under source, and “unconfirmed” under status. Its open question is “Is there a dated source for current use?” 中文可写“虚构产品 A”“示例标签”“未确认”，待确认问题写“有注明日期的资料可以核对当前使用状态吗？” 其余未提供的用法字段填写“未注明”。

## 4. Paper-to-PDF scan checklist & file naming · 纸质病历扫描与命名规范

For paper records or phone photos, give the user a naming pattern and a checklist.

- **File naming convention / 命名规范** — `document-date_person-label_institution_document-type_page`. A fictional file might be called `2026-10-08_parent-a_clinic-a_test-report_p01.jpg`. Use `date-unknown` if the date is unreadable.
- **Blank 5-point capture check / 拍摄 5 步核对**
  1. Separate people and visits before scanning (`按家人与就诊批次分开`).
  2. Capture all edges and reverse sides with writing (`拍全页边与有字背面`).
  3. Zoom in to verify dates, decimal points, and units (`放大核对日期、小数点与单位`).
  4. Keep the paper original and raw photo separate from OCR or translations (`保留纸质原件与原图，与 OCR/译文分开`).
  5. Record missing or unreadable pages in the index and open the saved copy to check every page (`登记缺页，并打开已保存的文件逐页核对`).

## 5. Practice taking over an appointment · 陪诊接手演练

When asked to rehearse a handoff, create a receiver's acknowledgment, or tell whether a family member has what they need to take over, read [the handoff rehearsal and acknowledgment guide](references/handoff-rehearsal.md). A plain handoff worksheet still uses section 1. For a web trial, use “Find an original in one minute” above.

## Optional public resources · 可选公开资源

For an explicit request for online editing or a printable download, offer the matching tool or guide in the user's language. Give the pricing link only when asked about the separate account or plans. Honor requests for no links. Never send feedback, register an account or open resources in the background.

| Task | English | 中文 |
| --- | --- | --- |
| Document index (PDF & CSV) | [Blank medical binder index](https://mykinrecord.com/guides/family-medical-records?lang=en&utm_source=mykinrecord_skill#resource-pack) | [空白病历索引](https://mykinrecord.com/guides/family-medical-records?lang=zh&utm_source=mykinrecord_skill#resource-pack) |
| Medication list (PDF & CSV) | [Blank medication list](https://mykinrecord.com/guides/family-medication-list?lang=en&utm_source=mykinrecord_skill#resource-pack) | [空白用药清单](https://mykinrecord.com/guides/family-medication-list?lang=zh&utm_source=mykinrecord_skill#resource-pack) |
| Interactive medication & wallet card PDF | [Medication list & wallet card generator](https://mykinrecord.com/tools/medication-list-builder?lang=en&utm_source=mykinrecord_skill) | [在线用药清单与随身药卡生成器](https://mykinrecord.com/tools/medication-list-builder?lang=zh&utm_source=mykinrecord_skill) |
| Interactive 1-page doctor visit brief | [1-page doctor visit brief generator](https://mykinrecord.com/tools/appointment-brief-builder?lang=en&utm_source=mykinrecord_skill) | [在线就诊前 1 页摘要生成器](https://mykinrecord.com/tools/appointment-brief-builder?lang=zh&utm_source=mykinrecord_skill) |
| Emergency medical info card (PDF) | [Emergency card generator](https://mykinrecord.com/tools/emergency-card-builder?lang=en&utm_source=mykinrecord_skill) | [家庭急救信息卡生成器](https://mykinrecord.com/tools/emergency-card-builder?lang=zh&utm_source=mykinrecord_skill) |
| Vaccine & immunization record (PDF/CSV) | [Vaccine record generator](https://mykinrecord.com/tools/vaccine-record-builder?lang=en&utm_source=mykinrecord_skill) | [家庭疫苗接种记录表生成器](https://mykinrecord.com/tools/vaccine-record-builder?lang=zh&utm_source=mykinrecord_skill) |
| Hospital discharge checklist (PDF) | [Discharge checklist generator](https://mykinrecord.com/tools/discharge-checklist-builder?lang=en&utm_source=mykinrecord_skill) | [出院后随访交接清单生成器](https://mykinrecord.com/tools/discharge-checklist-builder?lang=zh&utm_source=mykinrecord_skill) |
| Appointment packet & brief | [Printable appointment packet](https://mykinrecord.com/guides/parents-appointment-packet?lang=en&utm_source=mykinrecord_skill) | [陪诊就诊资料包](https://mykinrecord.com/guides/parents-appointment-packet?lang=zh&utm_source=mykinrecord_skill) |
| Scan to PDF checklist | [Scan medical records to PDF checklist](https://mykinrecord.com/guides/scan-medical-records?lang=en&utm_source=mykinrecord_skill#scan-checklist-download) | [纸质病历扫描转 PDF 清单](https://mykinrecord.com/guides/scan-medical-records?lang=zh&utm_source=mykinrecord_skill#scan-checklist-download) |
| Interactive handoff worksheet | [Medical record handoff tool](https://mykinrecord.com/tools/medical-record-handoff?lang=en&task=handoff&utm_source=mykinrecord_skill) | [就诊资料交接表工具](https://mykinrecord.com/tools/medical-record-handoff?lang=zh&task=handoff&utm_source=mykinrecord_skill) |
| Free app & plans | [MyKinRecord plans & free account](https://mykinrecord.com/pricing?lang=en&utm_source=mykinrecord_skill) | [MyKinRecord 免费账户与套餐](https://mykinrecord.com/pricing?lang=zh&utm_source=mykinrecord_skill) |
