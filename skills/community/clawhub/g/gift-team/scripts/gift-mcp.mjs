#!/usr/bin/env node
import { createInterface } from "node:readline";
import { parseArgs } from "node:util";

let key = process.env.GIFT_MCP_KEY?.trim();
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
    console.log("gift-mcp.mjs team-device /绝对路径/私密文件 | tools/list | TOOL '[JSON]' | --stdio | report --project ID --out 总表.pdf [--basis locked|stock|settlement] [--split 分送目录] [--manager 姓名] [--co-manager 共管姓名] [--reference 历史项目ID] [--mapping 本地映射.json] [--department 部门名] [--people]");
    return;
  }
  if(name==="team-device"){
    const {randomBytes,createHash}=await import("node:crypto");
    const {writeFileSync}=await import("node:fs");
    const {isAbsolute}=await import("node:path");
    if(!isAbsolute(raw) || process.platform==="win32")fail("在本人 Mac/Linux 上指定仓库外私密文件的绝对路径");
    const token="gift_"+randomBytes(32).toString("base64url");
    writeFileSync(raw,token+"\n",{flag:"wx",mode:0o600});
    console.log("仅限本人设备，在员工端核对并登记以下只读申请指纹（不是密钥）");
    console.log(createHash("sha256").update(token).digest("hex"));
    return;
  }
  if(process.env.GIFT_MCP_KEY_FILE){
    if(key)fail("请只配置一种密钥来源，避免误用其他设备授权");
    const {openSync,closeSync,constants,fstatSync,readFileSync}=await import("node:fs");
    const {isAbsolute}=await import("node:path");
    const file=process.env.GIFT_MCP_KEY_FILE;
    if(!isAbsolute(file) || !constants.O_NOFOLLOW || !process.getuid)fail("请在本人 Mac/Linux 使用私密文件绝对路径");
    const fd=openSync(file,constants.O_RDONLY|constants.O_NOFOLLOW|constants.O_NONBLOCK);
    try{
      const info=fstatSync(fd);
      if(!info.isFile() || info.uid!==process.getuid() || (info.mode&0o077)!==0 || info.size>128)fail("密钥文件须仅本人可读");
      key=readFileSync(fd,"utf8").trim();
    } finally { closeSync(fd); }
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
    report = parseArgs({args:process.argv.slice(3),options:{out:string,project:string,split:string,manager:string,"co-manager":string,
      reference:string,mapping:string,department:string,code:string,"order-total":string,basis:string,people:{type:"boolean"}}}).values;
    if (!report.out || !report.project) fail("请指定 --project 项目标识和 --out 新文件名");
    name = report.people ? "get_submission_breakdown" : "get_team_progress";
    args = {managerName:report.manager,coManagerName:report["co-manager"],departmentName:report.department,departmentCode:report.code,basis:report.basis};
    if(report.basis==="stock"){
      if(Object.keys(report).some(k=>!["basis","project","out"].includes(k))||!/[.](pdf|png|html)$/i.test(report.out))fail("库存仅支持全项目 PDF、PNG 或 HTML 汇总");
      name="get_stock";args={};
    }
    if(report.basis==="settlement"){
      if(Object.keys(report).some(k=>!["basis","project","out","split","manager","department","code","people"].includes(k))||!/[.](pdf|png|html|csv)$/i.test(report.out))
        fail("结算单支持 PDF、PNG、HTML 或 CSV，可按 --manager、--department、--code 筛选，--split 每个部门一份，--people 含发放明细");
      name="get_settlement";args={managerName:report.manager,departmentName:report.department,departmentCode:report.code,includeDetails:Boolean(report.people)};
      for(const k of Object.keys(args))if(args[k]===undefined)delete args[k];
    }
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
  if(report.basis==="stock"){
    if(data.project!==report.project)fail("库存项目不符");
    const {exportReports}=await import("./report.mjs");
    await exportReports({...data,reportType:"stock"},report);
    return write({file:report.out,asOf:data.asOf,physical:data.physical,transit:data.totals.transit,gap:data.gap,alerts:data.alerts});
  }
  if(report.basis==="settlement"){
    if(data.project?.id!==report.project||data.reportType!=="settlement")fail("结算项目不符，未导出");
    if(!data.readiness?.ready)fail(`结算未就绪：${data.readiness?.unassignedDemandCount?`${data.readiness.unassignedDemandCount} 条需求未补费用部门`:"供应商费用尚未完成分摊"}，请先在运营中心处理`);
    if(!data.departments.length)fail("所选范围没有结算数据");
    const {exportReports}=await import("./report.mjs");
    await exportReports({...data,people:undefined},{...report,people:false});
    return write({project:data.project.id,asOf:data.asOf,departments:data.departments.length,total:data.totals.total,file:report.out,split:report.split,
      notice:"仅生成本地文件。给部门长发结算邮件请在运营中心「费用结算」确认发送。"});
  }
  if (data.project.id!==report.project || data.reportType!==(report.basis || "current")) fail("报表版本、项目或口径不符，未导出");
  if(report["order-total"]!==undefined){
    const target=report["order-total"];
    if(!/^[1-9]\d*$/.test(target) || report.basis!=="locked" || report.split || report.people || report.reference ||
       !/\.pdf$/i.test(report.out) || data.order?.total!==Number(target) || data.order.employee!==data.totals.total ||
       data.order.employee+data.order.reserve!==data.order.total) fail("缺少全项目锁量快照或下单总量不符，未导出");
  }
  if(report.mapping && !report.reference) fail("组织映射需要指定参考项目");
  if (report.reference) {
    if (!data.quantityReview || !/\.(?:pdf|html|png)$/i.test(report.out)) fail("历史参考仅支持新版数量核对 PDF、HTML 或 PNG");
    const result=await post({jsonrpc:"2.0",id:5,method:"tools/call",params:{name:"get_history_summary",arguments:{projectId:report.reference}}});
    const history=result.result?.structuredContent;
    if (history?.project?.id!==report.reference) fail("参考项目未授权或取数失败，未生成");
    data.reference=history;
    if(report.mapping){
      const {readFileSync}=await import("node:fs");
      const {mapReference}=await import("./report.mjs");
      data.reference=mapReference(data,JSON.parse(readFileSync(report.mapping,"utf8")));
    }
  }
  const {exportReports, wecomSummary} = await import("./report.mjs");
  await exportReports(data,report);
  write({project:data.project.id,asOf:data.asOf,order:data.order,total:data.totals.total,departments:data.teams.length,
    file:report.out,split:report.split,wecomDraft:wecomSummary(data),notice:"仅生成本地文件，未发信或交接仓库。"});
}
main().catch(error => {
  console.error(String(error.message).replaceAll(key || "\0","[redacted]"));
  process.exitCode = 1;
});
