// chain-read.template.ts —— 技能链读取固定骨架
// 用法：阶段1 原样执行（不改 STAGE1）；阶段2 只填 HIT（路径必须从上游 index.md 解析）。
// 禁止为了「读这个模板」单开一次调用——同轮读入即可。结尾必须 inspect，勿用 console。
const fs = await import("node:fs");
const SK = (process.env.DSH_HOME || "<DSH_HOME>") + "\\skills\\";
const STAGE1 = [
  "ThinkingEndpoint/index.md",
  "GeneralConstraintsEndPonit/ThinkingConstraint/SKILL.md",
  "GeneralConstraintsEndPonit/ThinkingConstraint/chain-exec.md", // 执行形态分册：不读就不知道阶段1/阶段2 怎么切
  "ThinkingModule/SoftwareDevelopment/index.md",
];
const HIT: string[] = []; // 例："ThinkingModule/SoftwareDevelopment/sql-server-skills/SKILL.md"
const KW = ["是什么", "定义", "概念", "概述", "简介", "架构", "入门"];
const out: string[] = [];
// 逐文件输出、逐文件限量：禁止一个总 slice 截断多文件结果
for (const rel of STAGE1) {
  const p = SK + rel;
  try {
    const t = fs.readFileSync(p, "utf8");
    out.push(`### ${rel}  bytes=${Buffer.byteLength(t)}`);
    out.push(t.length > 6000 ? t.slice(0, 6000) + `\n...[TRUNC ${t.length - 6000} chars]` : t);
  } catch (e: any) { out.push(`### ${rel}  ERR ${e.message}`); }
}
for (const rel of HIT) {
  const p = SK + rel;
  try {
    const t = fs.readFileSync(p, "utf8");
    const heads = t.split("\n").filter(l => /^#{1,4} /.test(l)).join(" | ");
    out.push(`### ${rel}  bytes=${Buffer.byteLength(t)}`);
    out.push(`HEADINGS: ${heads}`);
    out.push(`KWCOUNT: ${KW.map(k => k + "=" + (t.split(k).length - 1)).join(", ")}`);
    out.push(`BODY_HEAD: ${t.replace(/\r/g, "").split("\n").filter(l => l.trim() && !l.startsWith("#") && !l.startsWith("---")).slice(0, 3).join(" ").slice(0, 400)}`);
  } catch (e: any) { out.push(`### ${rel}  ERR ${e.message}`); }
}
inspect(out.join("\n"));
