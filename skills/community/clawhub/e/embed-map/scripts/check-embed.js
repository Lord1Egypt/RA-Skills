#!/usr/bin/env node
// 校验嵌入 URL 是否可被 iframe 正常加载：HTTP 200、无 X-Frame-Options、无 frame-ancestors 限制、中文已编码。
// 用法：node check-embed.js <嵌入URL> [更多URL...]
// 全部通过退出码 0，任一失败退出码 1。

const urls = process.argv.slice(2);
if (!urls.length) {
  console.error("用法：node check-embed.js <嵌入URL> [更多URL...]");
  process.exit(2);
}

let failed = 0;
for (const url of urls) {
  const problems = [];
  if (/[^\x00-\x7F]/.test(url)) {
    problems.push("URL 含未编码的非 ASCII 字符（高德嵌入会直接 HTTP 400，需百分号编码）");
  }
  try {
    const res = await fetch(url, { redirect: "follow", signal: AbortSignal.timeout(15000) });
    if (res.status !== 200) problems.push(`HTTP ${res.status}（期望 200）`);
    const xfo = res.headers.get("x-frame-options");
    if (xfo) problems.push(`X-Frame-Options: ${xfo}（浏览器会拒绝 iframe 加载）`);
    const csp = res.headers.get("content-security-policy") || "";
    const fa = csp.split(";").map((s) => s.trim()).find((d) => d.startsWith("frame-ancestors"));
    if (fa && !fa.includes("*")) problems.push(`CSP ${fa}（限制了可嵌入的站点）`);
  } catch (e) {
    problems.push(`请求失败：${e.message}`);
  }
  console.log(`${problems.length ? "FAIL" : "PASS"}  ${url}`);
  for (const p of problems) console.log(`     - ${p}`);
  if (problems.length) failed++;
}

process.exit(failed ? 1 : 0);
