#!/usr/bin/env node
// check-constraint.mjs —— ThinkingConstraint 预算 + 附属文件 + 索引可达性校验
// 规则靠脚本，不靠人记。任何 ERR 均退出码 1（硬失败）。
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const DIR = path.dirname(fileURLToPath(import.meta.url));
const SKILLS = path.resolve(DIR, "..", "..");
const F = path.join(DIR, "SKILL.md");
const INDEX = path.join(SKILLS, "control", "constraint.registry.yaml");
const ENDPOINT = path.join(SKILLS, "entry.yaml");
const LIMITS = { totalBytes: 3500, items: 9, recordRows: 2, itemBytes: 900 };
const COMPANIONS = ["chain-read.template.ts", "check-constraint.mjs", "iterations-archive.md", "chain-exec.md", "coverage-rule.md", "coverage-sandbox.mjs"];
const errs = [], warns = [];
const t = fs.readFileSync(F, "utf8");
const total = Buffer.byteLength(t, "utf8");
if (total > LIMITS.totalBytes) errs.push(`SKILL.md ${total}B > ${LIMITS.totalBytes}B 上限（每轮固定税过高）`);
const body = t.split("## 迭代记录")[0];
const items = body.split(/\n(?=\d+\. \*\*)/).filter(s => /^\d+\. \*\*/.test(s));
if (items.length > LIMITS.items) errs.push(`条目数 ${items.length} > ${LIMITS.items}`);
for (const it of items) {
  const n = (it.match(/^(\d+)\./) || [])[1];
  const b = Buffer.byteLength(it, "utf8");
  if (b > LIMITS.itemBytes) errs.push(`第 ${n} 条 ${b}B > ${LIMITS.itemBytes}B：铁律超长，应拆到骨架/分册`);
}
// 形态断言：第 5 条的「零额外读 + 路径只从上游解析」必须留在正文里，删掉即硬失败
const item5 = items.find(s => s.trim().startsWith("5. ")) || "";
if (!item5.includes("chain-exec.md")) errs.push("第 5 条缺少分册指针「chain-exec.md」：执行形态必须外置");
for (const must of ["零读操作", "禁探测目录树", "两跳上限", "CHAIN 回执", "任何用户句子"]) {
  if (!item5.includes(must)) errs.push(`第 5 条缺少摘要关键词「${must}」`);
}
// 第 6 条必须把判定外置到 §7，删掉指针或改回「关键词计数」即硬失败
const item6 = items.find(s => s.trim().startsWith("6. ")) || "";
if (!item6.includes("chain-exec.md")) errs.push("第 6 条缺少分册指针「chain-exec.md」：覆盖度判定必须外置");
if (!item6.includes("§7")) errs.push("第 6 条缺少「§7」段号引用");
if (!item6.includes("主题词")) errs.push("第 6 条缺少「主题词」判定关键词");
if (item6.includes("判定用标题索引+关键词计数")) errs.push("第 6 条仍保留旧规则「标题索引+关键词计数」：已废止");
const item9 = items.find(s => s.trim().startsWith("9. ")) || "";
if (!item9.includes("首个用户句子是否已走链")) errs.push("第 9 条缺少自检项「首个句子是否已走链」：扩域规则可能被回退");

const EXECF = path.join(DIR, "chain-exec.md");
if (fs.existsSync(EXECF)) {
  const ex = fs.readFileSync(EXECF, "utf8");
  const exB = Buffer.byteLength(ex, "utf8");
  if (exB > 4000) errs.push(`chain-exec.md ${exB}B > 4000B 上限：分册膨胀，细节应再拆或压缩`);
  // 首调四路径断言（2026-12-16 加固）：§3/§4 的三条路径字符串 + 「四份」同现要求必须留在 chain-exec.md，删掉即硬失败
  for (const must of ["零读操作", "相对链接", "全链", "不出现即判违规", "三份路径", "三份路径视为先验", "执行形态分册", "§2 例外", "覆盖度", "取自通用知识", "SKIP", "coverage-rule.md", "胶水词", "最多 2 次", "逐次列调用号", "8KB", "## 7 覆盖度判定", "skills\\entry.yaml", "control/constraint.yaml", "Router/index.yaml", "四份"]) {
    if (!ex.includes(must)) errs.push(`chain-exec.md 缺少形态关键词「${must}」`);
  }
} else errs.push("缺少分册 chain-exec.md");
// 细则外置后，守住 coverage-rule.md 的三路判定结构，被掏空即硬失败
const CRF = path.join(DIR, "coverage-rule.md");
if (!fs.existsSync(CRF)) errs.push("缺少覆盖度细则 coverage-rule.md");
else {
  const cr = fs.readFileSync(CRF, "utf8");
  for (const must of ["硬约束", "胶水词", "剥空", "何时用", "拉丁", "同义", "覆盖度：", "取自通用知识", "v26"]) {
    if (!cr.includes(must)) errs.push(`coverage-rule.md 缺少判定关键词「${must}」`);
  }
  if (cr.includes("定义型问句") || cr.includes("定义句")) errs.push("coverage-rule.md 出现 v13 旧分支「定义型问句/定义句」：判定不得依赖 是/是什么 信号");
}
const SBF = path.join(DIR, "coverage-sandbox.mjs");
if (!fs.existsSync(SBF)) errs.push("缺少覆盖度沙箱 coverage-sandbox.mjs");
const afterRec = t.split("## 迭代记录")[1] || "";
const recSec = afterRec.split(/\n## /)[0];
const rows = recSec.split("\n").filter(l => l.trim().startsWith("| 2026"));
// 位置断言：记录行必须落在「## 迭代记录」与下一个 ## 之间，落在文末或正文里即硬失败（只数行数会漏检）
const strayAfter = afterRec.split(/\n## /).slice(1).join("\n").split("\n").filter(l => l.trim().startsWith("| 2026"));
const strayBefore = body.split("\n").filter(l => l.trim().startsWith("| 2026"));
if (strayAfter.length) errs.push(`迭代记录行落在「## 迭代记录」之后的其他章节：${strayAfter.length} 行（位置错误）`);
if (strayBefore.length) errs.push(`迭代记录行出现在正文区：${strayBefore.length} 行（位置错误）`);
if (rows.length > LIMITS.recordRows) errs.push(`迭代记录 ${rows.length} 行 > ${LIMITS.recordRows}：请归档到 iterations-archive.md`);
// 附属文件：存在 + 被索引登记 + 被正文引用，缺一即硬失败
const idx = fs.existsSync(INDEX) ? fs.readFileSync(INDEX, "utf8") : "";
const ep = fs.existsSync(ENDPOINT) ? fs.readFileSync(ENDPOINT, "utf8") : "";
if (!fs.existsSync(INDEX)) errs.push("缺少附属登记真源 control/constraint.registry.yaml");
if (!fs.existsSync(ENDPOINT)) errs.push("缺少唯一物理门 skills/entry.yaml");
for (const n of COMPANIONS) {
  if (!fs.existsSync(path.join(DIR, n))) errs.push(`附属文件缺失：${n}`);
  if (idx && !idx.includes(n)) errs.push(`附属文件未登记到 control/constraint.registry.yaml：${n}`);
}
// 目录卫生：未登记文件（.bak 等备份记 WARN，其余记 ERR）
const KNOWN = new Set(["SKILL.md", ...COMPANIONS]);
for (const e of fs.readdirSync(DIR, { withFileTypes: true })) {
  if (!e.isFile() || KNOWN.has(e.name)) continue;
  if (/\.bak\d*$|-\d{8}[a-z]?$|~$|^\./.test(e.name)) warns.push(`目录内有未登记备份：${e.name}（建议移出技能目录）`);
  else errs.push(`目录内有未登记文件：${e.name}（附属文件必须登记索引）`);
}
if (!ep.includes("Mindware") && !ep.includes("chain-read.template.ts")) warns.push("entry.yaml 未提及 Mindware 责任链或 chain-read.template.ts（提示级）");
console.log(`SKILL.md=${total}B 条目=${items.length} 记录=${rows.length}行 附属=${COMPANIONS.length}项`);
for (const w of warns) console.log("WARN " + w);
for (const e of errs) console.log("ERR  " + e);
if (!errs.length) console.log("PASS");
process.exit(errs.length ? 1 : 0);
