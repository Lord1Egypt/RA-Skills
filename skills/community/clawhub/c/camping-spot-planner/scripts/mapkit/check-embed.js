#!/usr/bin/env node
// 校验嵌入 URL 是否可被 iframe 正常加载：HTTP 200、无 X-Frame-Options、无 frame-ancestors 限制、中文已编码。
// 用法：node check-embed.js <嵌入URL> [更多URL...] [--concurrency N]
// 多个 URL 并发实测（默认 6 路），输出顺序与入参一致。
// 全部通过退出码 0，任一失败退出码 1。

const argv = process.argv.slice(2);
let concurrency = 6;
const urls = [];
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === "--concurrency") concurrency = Math.max(1, Number(argv[++i]) || 6);
  else urls.push(argv[i]);
}

if (!urls.length) {
  console.error("用法：node check-embed.js <嵌入URL> [更多URL...] [--concurrency N]");
  process.exit(2);
}

async function checkOne(url) {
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
  return problems;
}

const results = new Array(urls.length);
let next = 0;
const workers = Array.from({ length: Math.min(concurrency, urls.length) }, async () => {
  while (next < urls.length) {
    const index = next++;
    results[index] = await checkOne(urls[index]);
  }
});
await Promise.all(workers);

let failed = 0;
for (let i = 0; i < urls.length; i++) {
  const problems = results[i];
  console.log(`${problems.length ? "FAIL" : "PASS"}  ${urls[i]}`);
  for (const p of problems) console.log(`     - ${p}`);
  if (problems.length) failed++;
}

process.exit(failed ? 1 : 0);
