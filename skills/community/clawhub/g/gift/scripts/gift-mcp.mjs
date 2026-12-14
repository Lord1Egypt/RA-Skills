#!/usr/bin/env node
import { createInterface } from "node:readline";
import { parseArgs } from "node:util";

const key = process.env.GIFT_MCP_KEY?.trim();
const endpoint = process.env.GIFT_MCP_URL?.trim();
function fail(text) { throw new Error(text); }
function target() {
  let url;
  try { url = new URL(endpoint); } catch { fail("请配置 GIFT_MCP_URL"); }
  if ((url.protocol !== "https:" && !(url.protocol === "http:" && ["localhost","127.0.0.1","[::1]"].includes(url.hostname)))
    || url.search || url.hash || url.username || url.password || !url.pathname.endsWith("/mcp")) fail("请使用可信的 HTTPS /mcp 地址，禁止在 URL 中携带密钥");
  if (!/^gift_[a-z0-9_-]{43}$/i.test(key || "")) fail("请在受信任的凭据配置中设置 GIFT_MCP_KEY");
  return url;
}
async function post(message) {
  const url = target();
  const response = await fetch(url, {
    method: "POST", redirect: "error", signal: AbortSignal.timeout(30000),
    headers: { Authorization: "Bearer " + key, "Content-Type":"application/json", Accept:"application/json, text/event-stream" },
    body: JSON.stringify(message)
  }).catch(() => fail("连接未完成，请先核对网络、地址与待办记录，勿重复提交"));
  if (!response.ok) fail("HTTP " + response.status + " · 请核对密钥、权限及服务状态");
  if (response.status === 202) return null;
  const data = await response.json().catch(() => fail("未收到有效的 MCP 响应"));
  if (data?.jsonrpc !== "2.0" || data.id !== message.id) fail("MCP 响应编号不一致");
  return data;
}

const write = data => process.stdout.write(JSON.stringify(data).replaceAll(key, "[redacted]") + "\n");
async function main() {
  let [name, raw = "{}"] = process.argv.slice(2);
  if (!name || name === "--help") {
    console.log("gift-mcp.mjs tools/list | TOOL '[JSON]' | --stdio | report --project ID --out 总表.pdf [--basis locked] [--split 分送目录] [--manager 姓名] [--department 部门名] [--people]");
    return;
  }
  target();
  if (name === "--stdio") {
    const lines = createInterface({input:process.stdin,crlfDelay:Infinity});
    for await (const line of lines) {
      let input;
      try {
        input = JSON.parse(line);
        const data = await post(input);
        if (data && input?.id != null) write(data);
      } catch {
        if (input?.id != null) write({jsonrpc:"2.0",id:input.id,error:{code:-32603,message:"连接失败，请核对服务与授权"}});
      }
    }
    return;
  }
  let args;
  let report;
  if (name==="report") {
    const string = {type:"string"};
    report = parseArgs({args:process.argv.slice(3),options:{out:string,project:string,split:string,manager:string,
      department:string,code:string,basis:string,people:{type:"boolean"}}}).values;
    if (!report.out || !report.project) fail("请指定 --project 项目标识和 --out 新文件名");
    name = report.people ? "get_submission_breakdown" : "get_team_progress";
    args = {managerName:report.manager,departmentName:report.department,departmentCode:report.code,basis:report.basis};
  } else {
    try { args = JSON.parse(raw); } catch { fail("参数须为 JSON 对象"); }
  }
  const init = await post({jsonrpc:"2.0",id:1,method:"initialize",params:{protocolVersion:"2025-11-25",
    capabilities:{},clientInfo:{name:"gift-operations-cli",version:"1.0.0"}}});
  if (!init?.result?.capabilities?.tools) fail("服务未提供工具");
  await post({jsonrpc:"2.0",method:"notifications/initialized"});
  const catalog = await post({jsonrpc:"2.0",id:2,method:"tools/list",params:{}});
  if (name === "tools/list") return write(catalog.result);
  if (!catalog?.result?.tools?.some(t=>t.name===name)) fail("此授权未开放指定工具，请检查 tools/list");
  if (report) {
    const context = await post({jsonrpc:"2.0",id:3,method:"tools/call",params:{name:"get_context",arguments:{}}});
    if (context.result?.structuredContent?.project?.id!==report.project) fail("授权项目不匹配，未导出");
  }
  const response = await post({jsonrpc:"2.0",id:4,method:"tools/call",params:{name,arguments:args}});
  if (!response?.result || response.result.isError) fail(response?.error?.message || response?.result?.content?.[0]?.text || "操作未完成，请先核对现状");
  const data = response.result.structuredContent;
  if (!report) return write(data);
  if (data.project.id!==report.project || data.reportType!==(report.basis || "current")) fail("报表版本、项目或口径不符，未导出");
  const {exportReports, wecomSummary} = await import("./report.mjs");
  await exportReports(data,report);
  write({project:data.project.id,asOf:data.asOf,total:data.totals.total,departments:data.teams.length,
    file:report.out,split:report.split,wecomDraft:wecomSummary(data),notice:"仅生成本地文件，未发信或交接仓库。"});
}
main().catch(error => {
  console.error(String(error.message).replaceAll(key || "\0","[redacted]"));
  process.exitCode = 1;
});
