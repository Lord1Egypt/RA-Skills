// Offline only. Keep the report independent of application code and third-party packages.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { extname, join } from "node:path";
import { parseArgs } from "node:util";

const metrics = ["people","submitted","positive","shipping","pickup","pending","total","additional"];
const quantities = metrics.slice(3);
const reportNames = {locked:"锁量清单 · 供核对",shipping:"邮寄进度",pickup:"自提进度"};
const orderLabels = new Map(Object.entries({
  submitted:"待安排", batched:"已交接", label_created:"已制单", in_transit:"运输中", out_for_delivery:"派送中",
  delivered:"已签收", pickup_ready:"待领取", picked_up:"已领取", awaiting_stock:"待库存", exception:"异常",
  returned:"已退回", intercepting:"拦截中", intercepted:"已拦截"
}));
function orderStatus(row) {
  const entries = Object.entries(row.statuses || {});
  check(entries.every(([,count])=>Number.isSafeInteger(count) && count>0)
    && entries.reduce((sum,[,count])=>sum+count,0)===row.total,"履约状态与份数不平。");
  return entries.map(([state,count])=>(orderLabels.get(state) || clean(state))+" "+count).join(" · ");
}
function statusTotals(groups) {
  const counts = {};
  for (const group of groups) {
    for (const [state, count] of Object.entries(group.statuses || {})) {
      counts[state] = (counts[state] || 0) + count;
    }
  }
  return counts;
}
function statusColor(state) {
  if (state === "delivered" || state === "picked_up") return "pick";
  if (state === "submitted" || state === "awaiting_stock") return "wait";
  if (["exception", "returned", "intercepting", "intercepted"].includes(state)) return "warn";
  return "ship";
}
const stageLabels = new Map(Object.entries({
  proposal:"筹备", voting:"投票", intent:"数量征集", contracting:"签约",
  final_collection:"收件信息收集", fulfillment:"发放", settlement:"结算", archived:"归档"
}));
function check(condition, message = "报表字段不完整，请重新查询并使用完整快照。") {
  if (!condition) throw new Error(message);
}
function clean(s) {
  check(typeof s === "string" && s.trim());
  return s.replace(/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/g, " ").trim();
}
function verify(row, member = false) {
  check(row && (member ? quantities : metrics).every(k => Number.isSafeInteger(row[k]) && row[k] >= 0));
  check(row.total === row.shipping + row.pickup + row.pending, "份数不平，请重新取数。");
  if (!member) check(row.positive <= row.people && row.submitted <= row.people);
}
function reconcile(rows, summary) {
  for (const key of metrics) {
    check(rows.reduce((n, r) => n + r[key], 0) === summary[key], "人数或份数与汇总不符，请重新取数。");
  }
}
function status(row) {
  if (row.pending) return "待补信息";
  if (row.total) return "明细已齐";
  if (row.additional) return "仅有待处理增补";
  return row.submitted ? "有记录，当前 0 份" : "未见记录";
}
function snapshot(input, includePeople, showUnreported) {
  check(!showUnreported || includePeople, "内部未报核对名单须同时指定 --people 和 --include-unreported。");
  const { project, asOf, scope, teams, totals, members } = input;
  check(project && scope && Array.isArray(teams));
  verify(totals);
  const names = new Map();
  const grouped = new Map();
  for (const team of teams) {
    verify(team);
    check(typeof team.code === "string" && !grouped.has(team.code), "团队编号缺失或重复。");
    grouped.set(team.code, []);
    names.set(team.name, (names.get(team.name) || 0) + 1);
  }
  reconcile(teams, totals);
  if (includePeople) {
    check(Array.isArray(members), "请用有逐人权限的 get_submission_breakdown 查询后再生成个人明细。");
    const seen = new Set();
    for (const member of members) {
      verify(member, true);
      check(typeof member.id === "string" && member.id && !seen.has(member.id), "组员编号缺失或重复。");
      check(typeof member.submitted === "boolean" && grouped.has(member.departmentCode));
      seen.add(member.id);
      grouped.get(member.departmentCode).push({
        ...member, name:clean(member.name), people:1, submitted:Number(member.submitted), positive:Number(member.total > 0)
      });
    }
  }
  const groups = teams.map(row => {
    const people = grouped.get(row.code);
    if (includePeople) reconcile(people, row);
    return {
      ...row, name:clean(row.name) + (names.get(row.name) > 1 ? " · " + clean(row.code) : ""),
      list:people.filter(p => showUnreported || p.submitted || p.total || p.additional).sort((a,b) => b.total - a.total || a.name.localeCompare(b.name, "zh-CN"))
    };
  }).sort((a,b) => b.total - a.total || a.name.localeCompare(b.name, "zh-CN"));
  check(typeof asOf === "string" && /(?:Z|[+-]\d{2}:\d{2})$/i.test(asOf) && Number.isFinite(Date.parse(asOf)));
  const timestamp = new Intl.DateTimeFormat("sv-SE", {
    timeZone:"Asia/Shanghai", year:"numeric", month:"2-digit", day:"2-digit",
    hour:"2-digit", minute:"2-digit", second:"2-digit", hourCycle:"h23"
  }).format(new Date(asOf)) + " 上海时间";
  const mode = input.reportType || "current";
  check(mode==="current" || Object.hasOwn(reportNames,mode));
  if (mode!=="current") {
    for (const row of [...teams,...(includePeople ? members : [])]) {
      check(row.additional===0,"专项报表不得混入未落单增补。");
      if (mode!=="locked") check(row.total===row[mode],"履约方式不符。");
    }
  }
  const stage = stageLabels.get(project.stage) || clean(project.stage);
  const title = (input.demo ? "模拟数据 · " : "") + clean(project.name);
  const range = [scope.teamOnly && "本人授权团队",scope.managerName && clean(scope.managerName) + "负责范围",scope.departmentName && clean(scope.departmentName),
    scope.departmentCode && "部门 " + clean(scope.departmentCode)].filter(Boolean).join(" · ") || "项目授权范围";
  const missing = groups.filter(t => t.people && !t.submitted && !t.total && !t.additional);
  const todo = missing.length ? "请核对 " + missing.length + " 个未见记录的团队是否有需求。" :
    groups.length ? "暂未发现整组无记录的团队。" : "当前范围没有在册团队，请核对筛选条件。";
  const notes = [
    "按当前组织的直属团队统计，正数人数只计当前需求大于零的员工。有记录且当前为零的员工不计入正数人数。",
    "邮寄、自提和待补合计为当前需求。待处理增补 " + totals.additional + " 份单列。未见记录不代表无需求。",
    showUnreported ? "含未见记录员工，仅限内部核对。未见记录不等于必须提交，请先确认是否有需求。" :
    includePeople ? "含个人明细，仅限对应授权人核对。仅列有记录、有需求或有待处理增补的员工。" : "仅含团队汇总。"
  ];
  const unreported = showUnreported ? groups.flatMap(g => g.list
    .filter(p=>!p.submitted && !p.total && !p.additional).map(p=>g.name + " · " + p.name)) : [];
  if (mode!=="current") {
    check(!showUnreported,"只有实时在册进度含未报人员。");
    const locked = mode==="locked";
    if (locked) check(Number.isFinite(Date.parse(project.quantityLockedAt)),"缺少锁量时间。");
    const time = locked ? new Date(project.quantityLockedAt).toLocaleString("zh-CN",{timeZone:"Asia/Shanghai",hour12:false}) : "";
    const guide = locked ? "请核对锁量时的份数。如有差异请反馈运营，本表不代替审批或最新履约清单。"
      : "仅统计有效明细，状态按份数列示。此表不用于仓配交接、领取核销或发信。";
    const caption = locked ? "锁量时间 "+time+"（上海时间） · 部门明细不含公共预留和锁量后的变动。" : "按当前费用部门统计，不含取消记录。";
    const order=locked && !scope.departmentCode && !scope.managerName && !scope.teamOnly && input.order;
    if(order)check([order.employee,order.reserve,order.total].every(n=>Number.isSafeInteger(n)&&n>=0) && order.employee===totals.total && order.total===order.employee+order.reserve,"下单总量与员工份数、运营预留不一致");
    return {order,title, range, stage:reportNames[mode], timestamp, mode, t:totals, groups, todo:guide, caption,
      missing:[], unreported:[], includePeople, notes:[caption,"一人涉及多个部门按提单人次统计。仅供对应授权范围核对，不得跨部门转发。"]};
  }
  return { title, range, stage, timestamp, t:totals, groups, todo, missing, notes, includePeople, unreported };
}

const h = value => String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const md = value => h(value).replace(/[\\`*_{}[\]()#+.!|~\-]/g, "\\$&");
function tableData(model, people) {
  const rows = [];
  if (model.mode) {
    const locked = model.mode==="locked";
    for (const group of model.groups) {
      for (const item of people ? group.list : [group]) {
        rows.push([group.name,people ? item.name : item.positive,item.total,
          ...(locked ? [item.shipping,item.pickup,item.pending] : [orderStatus(item)])]);
      }
    }
    return [["部门",people?"提单人":"提单人次","合计",...(locked?["邮寄","自提","待补"]:["状态 · 份数"])],...rows];
  }
  for (const group of model.groups) {
    if (people) {
      for (const p of group.list) rows.push([group.name, p.name, p.total, p.shipping, p.pickup, p.pending, p.additional, status(p)]);
    } else rows.push([group.name, group.positive, group.total, group.shipping, group.pickup, group.pending, group.additional, status(group)]);
  }
  return [["直属团队", people ? "姓名" : "正数人数", "合计", "邮寄", "自提", "待补", "增补另计", "进度"], ...rows];
}
function markdown(model) {
  const { title, range, stage, timestamp, t, todo, missing, notes } = model;
  const breakdown = model.mode && model.mode !== "locked"
    ? "状态分布：" + (orderStatus({ statuses: statusTotals(model.groups), total: t.total }) || "暂无明细")
    : "邮寄 " + t.shipping + " 份 / 自提 " + t.pickup + " 份 / 待补 " + t.pending + " 份";
  const lines = ["# " + md(title), "", [range,stage,timestamp].map(md).join(" · "), "",
    model.mode ? "**合计 "+t.total+" 份** · "+t.positive+" 提单人次" :
      "**当前 " + t.total + " 份** · " + t.positive + " 人有需求 · " + t.submitted + " 人有记录",
    "", breakdown, "", todo, ...(missing.length ? [missing.map(g => md(g.name)).join("、")] : [])];
  if (model.unreported.length) lines.push("", "**内部核对 · 未见记录 " + model.unreported.length + " 人**", model.unreported.map(md).join("、"));
  for (const personal of (model.includePeople ? [false,true] : [false])) {
    const [head,...rows] = tableData(model,personal);
    lines.push("", personal ? "## 个人明细" : "## 团队进度", "",
      "| " + head.join(" | ") + " |", "| " + head.map((label,index)=>index<2?"---":"---:").join(" | ") + " |",
      ...rows.map(row => "| " + row.map(md).join(" | ") + " |"));
  }
  return [...lines,"",...notes,""].join("\n");
}
function csvCell(value) {
  if (typeof value === "number") return String(value);
  // Treat formula markers following whitespace or invisible format characters as text.
  const text = /^[\s\p{Cf}]*[=+@\-＝＋＠－]/u.test(value) ? "'" + value : value;
  return '"' + text.replaceAll('"','""') + '"';
}
function csv(model) {
  const {title, range, stage, timestamp} = model;
  const [head,...rows] = tableData(model,model.includePeople);
  return "\ufeff" + [["项目","范围","阶段","取数时点",...head],...rows.map(row =>
    [title,range,stage,timestamp,...row])].map(row => row.map(csvCell).join(",")).join("\r\n") + "\r\n";
}

const styles = `
*{box-sizing:border-box}
body{margin:0;background:#f1f5f8;color:#173042;font:15px/1.6 system-ui,"PingFang SC","Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
main{max-width:850px;margin:32px auto;background:#fff;border-radius:20px;box-shadow:0 12px 50px #122e4712}
header{background:#102e47;color:#fff;padding:30px 36px 26px;border-radius:20px 20px 0 0}
.flex{display:flex;align-items:baseline;gap:6px 12px;flex-wrap:wrap;justify-content:space-between}
.small,footer{font-size:13px;color:#516779}header .small{color:#c6d9e7}header .kicker{color:#88ead0;letter-spacing:2px;font-weight:600}
h1{font-size:25px;line-height:1.35;letter-spacing:.5px;margin:17px 0 4px}h2{font-size:18px;margin:26px 0 10px}
.hero{font-size:46px;color:white;font-weight:700;letter-spacing:-1px;line-height:1.25}
.key{margin:22px 0 4px}.key>span{display:inline-block}
section{padding:22px 36px 24px}p{margin:4px 0}
.graph{height:9px;display:flex;border-radius:8px;overflow:hidden;background:#e6edf2}
.ship{background:#286ccb}.pick{background:#009b82}.wait{background:#e5a041}.warn{background:#d45252}
.legend{display:flex;flex-wrap:wrap;gap:4px 18px;font-size:14px;margin:10px 0 20px}
.legend i{display:inline-block;border-radius:50%;width:9px;height:9px;margin-right:5px}
aside{background:#eff6fc;color:#255581;padding:12px 16px;border-radius:10px}
aside strong{display:block;color:#193e60}
article{border-top:1px solid #e1e9ee;padding:12px 0;break-inside:avoid}
.unit{display:flex;gap:6px 12px;flex-wrap:wrap;align-items:center}
.unit b{font-size:16px}.amount{font-weight:700;font-size:18px;margin-left:auto}
.badge{font-size:12px;border-radius:6px;padding:2px 8px;background:#def6ee;color:#006953}
.amber{color:#8e5013;background:#fff1d9}.neutral{color:#445669;background:#edf2f6}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{border-bottom:1px solid #e1e9ee;text-align:right;padding:8px 4px}
th:first-child,td:first-child,th:nth-child(2),td:nth-child(2){text-align:left}
th{font-size:13px;color:#50697c;font-weight:600}
.overview td:nth-child(3){font-weight:700;color:#125899}
.overview td:nth-child(1){width:34%}
.overview tr:nth-child(even){background:#f5f8fb}
.mini{height:5px;border-radius:4px;background:#dfeafa;margin:4px 0}
.mini i{display:block;height:100%;border-radius:4px;background:#2875c9}
.overview th{background:#e8f0f7;color:#234661}
.overview tfoot td{background:#eaf2fa;font-weight:700;color:#12395a;border-top:2px solid #bfd3e6}
.share{font-size:11px;color:#516779;margin-left:6px;font-weight:500}
.overview thead{display:table-header-group}
footer{padding-top:16px;border-top:1px solid #dde7ef;margin-top:18px}
@media(max-width:620px){
body{font-size:14px}main{margin:0;border-radius:0}header,section{padding:19px 16px;border-radius:0}
.overview thead{display:none}.overview td:nth-child(1){width:auto}
h1{font-size:22px}.hero{font-size:40px}.legend{gap:4px 10px;font-size:13px}
table,tbody{display:block}thead{display:none}tr{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));border-top:1px solid #dfe8ef;padding:8px 0;break-inside:avoid}
td{padding:2px 1px;text-align:left;border:0}td:nth-child(1){grid-column:span 2;color:#50697c}td:nth-child(2){grid-column:span 3;font-weight:650}
td:nth-child(n+3)::before{display:block;color:#536879;font-size:11px;content:attr(data-label)}
td:last-child{grid-column:1/-1;color:#586c7a;font-size:12px}td:last-child::before{display:none}
}
@media print{
@page{size:A4;margin:13mm}body{background:white;font-size:12px}main{margin:0;box-shadow:none;max-width:none}
.overview{print-color-adjust:exact}thead{display:table-header-group}
header{background:white;color:#16344b;padding:0 0 10px}header .small,header .kicker,.hero{color:#14354e}
section{padding:0}.hero{font-size:30px}h1{font-size:20px;margin-top:8px}.key{margin-top:8px}
h2{break-after:avoid;font-size:15px;margin:12px 0 6px}aside,tr,footer{break-inside:avoid}
article{padding:6px 0}.unit b,.amount{font-size:14px}.small,footer,th,td{font-size:11px}
th,td{padding:5px 3px}.legend{margin:6px 0 10px}.graph,.legend{break-after:avoid}
aside{padding:7px 10px}footer{margin-top:10px;padding-top:6px}.graph,.legend i{print-color-adjust:exact}
}`;
function distributionTables(model) {
  const max = model.groups[0]?.total || 1;
  const locked = model.mode === "locked";
  return [false,...(model.includePeople?[true]:[])].map(personal=>{
    const [head,...rows] = tableData(model,personal);
    const body = rows.map(row=>{
      const share = !personal && locked && model.t.total ? '<span class="share">'+(Math.round(row[2]*1000/model.t.total)/10)+'%</span>' : "";
      const bar = personal ? "" : '<div class="mini"><i style="width:'+Math.round(100*row[2]/max)+'%"></i></div>';
      return "<tr>"+row.map((value,index)=>'<td data-label="'+head[index]+'">'+h(value)+(index===0?share+bar:"")+"</td>").join("")+"</tr>";
    }).join("");
    const footCells = !personal && rows.length
      ? ["合计", model.t.positive, model.t.total,
          ...(locked ? [model.t.shipping, model.t.pickup, model.t.pending]
            : [orderStatus({ statuses: statusTotals(model.groups), total: model.t.total }) || "—"])]
      : null;
    const foot = footCells ? '<tfoot><tr>'+footCells.map((value,index)=>'<td data-label="'+head[index]+'">'+h(value)+'</td>').join("")+'</tr></tfoot>' : "";
    return '<h2>'+(personal?"提单明细":"部门总表 · "+rows.length+" 个部门")+'</h2><table class="overview"><thead><tr>'+
      head.map(label=>"<th>"+label+"</th>").join("")+"</tr></thead><tbody>"+body+"</tbody>"+foot+"</table>";
  }).join("");
}
function html(model) {
  const { title,range,stage,timestamp,t,groups,missing,todo,notes } = model;
  const reminder = model.unreported.length ? "<p><strong>内部核对 · 未见记录 " + model.unreported.length + " 人</strong>"
    + model.unreported.map(h).join("、") + "。请先核实是否有需求。</p>" : "";
  const bars = model.mode && model.mode !== "locked"
    ? Object.entries(statusTotals(groups)).map(([state, count]) => [statusColor(state), orderLabels.get(state) || clean(state), count])
    : [["ship","邮寄",t.shipping],["pick","自提",t.pickup],["wait","待补",t.pending]];
  const [head,...rows] = model.includePeople && !model.mode ? tableData(model,true) : [[]];
  const table = rows.length ? `<h2>个人明细</h2><table><thead><tr>${head.map(c=>"<th>"+c+"</th>").join("")}</tr></thead>
  <tbody>${rows.map(row=>"<tr>"+row.map((v,i)=>'<td data-label="'+head[i]+'">'+h(v)+"</td>").join("")+"</tr>").join("")}</tbody></table>` : "";
  return `<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>${h(title)} · 团队进度</title><style>${styles}</style></head>
<body><main><header><div class="flex small"><span class="kicker">${model.mode?h(stage):"礼品需求进度"}</span><span>${h(timestamp)}</span></div>
<h1>${h(title)}</h1><div class="small">${h(range)}　/　${model.order?"运营内部 · 下单总表":model.mode ? (groups.length>1 ? "运营内部 · 请按部门分发" : "仅供本部门核对") : h(stage)}</div>
${model.caption ? '<p class="small">'+h(model.caption)+'</p>' : ""}
<div class="flex key"><span>${model.order?"下单总量 ":""}<span class="hero">${model.order?model.order.total:t.total}</span> 份</span><span>${model.mode?t.positive+" 提单人次":t.positive+" 人有需求　"+t.submitted+" 人有记录"}</span></div>
${model.order?'<p>员工需求 '+model.order.employee+' 份 ＋ 运营预留 '+model.order.reserve+' 份</p>':""}
</header><section><div class="graph" aria-hidden="true">${bars.map(([cls,,n])=>'<i class="'+cls+'" style="width:'+(t.total ? n*100/t.total : 0)+'%"></i>').join("")}</div>
<div class="legend">${bars.map(([cls,label,n])=>'<span><i class="'+cls+'"></i>'+label+" <b>"+n+"</b> 份</span>").join("")}</div>
<aside><strong>${h(todo)}</strong>${missing.map(g=>h(g.name)).join("、")}${!model.mode && t.pending ? "<p>"+t.total+" 份中有 "+t.pending+" 份待补收件信息或选择自提。</p>" : ""}${reminder}</aside>
${model.mode?distributionTables(model):`
<div class="flex"><h2>团队进度</h2><span class="small">${groups.length} 个直属团队 · ${t.people} 人在册</span></div>
${groups.map(g=>`<article><div class="unit"><b>${h(g.name)}</b><span class="badge ${g.pending || g.additional || !g.submitted && !g.total ? "amber" : !g.total ? "neutral" : ""}">${status(g)}</span><span class="amount">${g.total} 份</span></div>
<div class="flex small"><span>${g.people} 人在册 · ${g.positive} 人有需求 · ${g.submitted} 人有记录</span><span>邮寄 ${g.shipping}　自提 ${g.pickup}　待补 ${g.pending}${g.additional ? "　增补另计 "+g.additional : ""}</span></div></article>`).join("")}
${table}`}<footer>${notes.filter(note=>note!==model.caption).map(note=>"<p>"+h(note)+"</p>").join("")}</footer></section></main></body></html>\n`;
}

// Explicit, offline, scoped to one current report and one reference project.
export function mapReference(data,map){
  const prior=data.reference;
  check(prior && prior.project.id===map.from && map.to===data.project.id && map.from!==map.to &&
    Array.isArray(map.rows) && map.rows.length>0,"映射项目不符或缺少行");
  const source=new Map(), targets=new Map(data.teams.map(t=>[t.code,t.name]));
  const identity=(code,name)=>JSON.stringify([code,name]);
  for(const row of prior.departments){
    const id=identity(row.code,row.name);
    check(!source.has(id) && Number.isSafeInteger(row.completed) && row.completed>=0,"参考部门重复或数值无效");
    source.set(id,row);
  }
  const consumed=new Map(),out=new Map(),pairs=new Set();
  function add(code,name,completed){
    const next=(out.get(code)?.completed||0)+completed;
    check(Number.isSafeInteger(next),"映射数量过大");
    out.set(code,{code,name,completed:next});
  }
  for(const row of map.rows){
    const id=identity(row.oldCode,row.oldName);
    const pair=identity(id,row.code);
    check(row.oldCode && row.oldCode!=="UNASSIGNED" && source.has(id) && targets.has(row.code) &&
      row.code!=="UNASSIGNED" && targets.get(row.code)===row.name && !pairs.has(pair) &&
      Number.isSafeInteger(row.completed) && row.completed>=0,"来源、目标、重复行或数量异常，不生成报告");
    pairs.add(pair);
    consumed.set(id,(consumed.get(id)||0)+row.completed);
    add(row.code,row.name,row.completed);
  }
  for(const [id,row] of source){
    if(consumed.has(id))check(consumed.get(id)===row.completed,"拆分数量与往期记录不一致");
    else if(targets.has(row.code) && targets.get(row.code)===row.name && row.code!=="UNASSIGNED")
      add(row.code,row.name,row.completed);
  }
  return {...prior,mapped:true,departments:[...out.values()]};
}

function quantitySheet(model,source) {
  const {title,range,timestamp,t,groups,includePeople}=model;
  const reference=source.reference;
  const previous=new Map();
  if (reference) {
    check(reference.project?.id && reference.project.id!==source.project.id &&
      Array.isArray(reference.departments),"请指定不同的参考项目");
    for (const row of reference.departments) {
      check(Number.isSafeInteger(row.completed)&&row.completed>=0);
      if (row.code && row.code!=="UNASSIGNED") previous.set(row.code,previous.has(row.code)?null:row);
    }
  }
  const sections=new Map();
  for(const g of groups) {
    const key=g.groupCode || "";
    if (!sections.has(key)) sections.set(key,{name:g.groupName||"直属团队",rows:[]});
    const prev=previous.get(g.code);
    const same=prev && prev.name===g.name;
    sections.get(key).rows.push({...g,ref:same?prev.completed:null});
  }
  const ordinal=s=>s.replace(/[一二三四五六七八九十]+/g,part=>{
    const digit=c=>"零一二三四五六七八九".indexOf(c);
    if(!/^(?:[一二三四五六七八九]?十[一二三四五六七八九]?|[一二三四五六七八九])$/.test(part))return part;
    const [a,b]=part.split("十");
    return String(b===undefined?digit(a):(a?digit(a):1)*10+(b?digit(b):0));
  });
  const byName=(a,b)=>ordinal(a.name).localeCompare(ordinal(b.name),"zh-CN",{numeric:true});
  const sorted=[...sections.values()].sort(byName);
  const comparable=sorted.flatMap(s=>s.rows).filter(g=>g.ref!==null);
  const showRef=comparable.length>0;
  const flag=g=>g.ref>0 && !g.submitted && !g.total && g.review?.state!=="none" && !["summary","excluded"].includes(g.review?.mode);
  const flagged=comparable.filter(flag);
  const columns=showRef?4:3;
  const renderRow=g=>{
    const people=g.list.filter(p=>p.submitted || p.total);
    const review=g.review;
    const note={verified:"数量无误",none:"本组无需求",changed:"变化后待核",waiting:"仍待补充",adjust:"需要调整"}[review?.state];
    const empty=review?.state==="none"?"":({summary:"仅汇总",excluded:"不参与",optional:"尚无提报（按需）"}[review?.mode]||"尚无提报");
    const content=people.length?people.map(p=>`<span>${h(p.name)} <b>${p.total}</b></span>`).join(" "):
      g.total || g.submitted ? `${g.submitted} 人有记录` : `<small>${empty}</small>`;
    return `<tr><td>${h(g.direct?"本级直属":g.name)}</td><td>${content}${note?" <i>"+note+"</i>":flag(g)?" <i>请核实</i>":""}</td>
      <td>${g.total}</td>${showRef?"<td>"+(g.ref??"—")+"</td>":""}</tr>`;
  };
  const section=s=>{
    const rows=s.rows.sort((a,b)=>Number(a.direct)-Number(b.direct)||byName(a,b));
    const sum=k=>rows.reduce((n,r)=>n+r[k],0);
    return `<tbody class="${rows.length<=7?"unit":""}"><tr class="group"><td>${h(s.name)}</td><td>${sum("submitted")} 人有记录</td>
      <td>${sum("total")}</td>${showRef?"<td>"+(rows.every(r=>r.ref!==null)?sum("ref"):"—")+"</td>":""}</tr>
      ${rows.map(renderRow).join("")}</tbody>`;
  };
  return `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';base-uri 'none'">
    <title>${h(title)} · 数量核对</title><style>
    @page{size:A4;margin:13mm 12mm 16mm} *{box-sizing:border-box;print-color-adjust:exact;-webkit-print-color-adjust:exact}
    body{margin:0;color:#15304a;font:13px/1.5 "PingFang SC","Microsoft YaHei",sans-serif}main{max-width:820px;margin:auto;padding:20px}
    header{background:#102e46;color:white;padding:19px 24px;border-radius:8px}h1{font-size:21px;margin:6px 0}
    header div{color:#c3dce8}header strong{display:inline-block;font-size:30px;margin:6px 6px 0 0}
    aside{margin:12px 0;padding:10px 14px;border-radius:6px;background:#edf5fb}
    table{width:100%;border-collapse:collapse;table-layout:fixed;font-variant-numeric:tabular-nums}
    td,th{text-align:left;padding:7px 8px;overflow-wrap:anywhere;border-bottom:1px solid #e1e9f1}
    th{background:#e2edf5}td:first-child,th:first-child{width:25%}td:nth-child(n+3),th:nth-child(n+3){text-align:right;width:13%;font-weight:650}
    .group,.total{font-weight:650;background:#eff5fb;break-after:avoid}.group td:first-child{border-left:3px solid #226494}
    .total{background:#dcebf6;break-before:avoid}tr,.unit{break-inside:avoid}
    span,i{display:inline-block;background:#f0f5fa;padding:1px 5px;border-radius:4px;margin:1px;max-width:100%}b{color:#085790}
    i{font-style:normal;color:#945115;background:#fff2df}footer{margin-top:12px;font-size:11px;color:#516679}
    @media print{main{padding:0}body{font-size:11px}td,th{padding:4px 6px}header{padding:13px 18px}}
    </style></head><body><main>
    <header><div>礼品数量核对　/　${source.window==="review"?"征集已截止":"征集中"} · 未锁量</div>
    <h1>${h(title)}</h1><div>${h(range)}　·　${h(timestamp)}</div>
    <strong>${t.total}</strong>份　　${t.positive} 人有需求　·　${t.submitted} 人有记录</header>
    <aside>${flagged.length?flagged.length+" 个部门往期有签收或领取，本期尚无提报，请优先核实。":"请核对人员与份数，有差异请反馈。"} 尚无提报不代表漏报。${t.additional?"另有 "+t.additional+" 份增补未计入。":""}</aside>
    <table><thead><tr><th>部门 / 团队</th><th>${includePeople?"提报人及份数":"提报记录"}</th><th>本期</th>${showRef?"<th>往期完成</th>":""}</tr></thead>
    ${sorted.map(section).join("")}<tbody><tr class="total"><td>本范围合计</td><td>${t.submitted} 人有记录</td><td>${t.total}</td>${columns===4?"<td>—</td>":""}</tr></tbody></table>
    <footer>按当前在职员工直属部门归集，分组小计含下属行。仅供授权范围内核对。
    ${reference?"参考 "+h(reference.project.name)+"，按费用部门记录的已签收及已领取份数，未匹配不作零处理。"+(showRef?(reference.mapped?"已按指定组织映射归集，供参考。":"仅列部门编码及名称一致的行，不作同比。"):"无可靠匹配，未列历史数。"):""}</footer></main></body></html>`;
}

export function wecomSummary(data) {
  const model = snapshot(data, false, false);
  const { title, range, timestamp, mode, t, missing, groups } = model;
  if (data.quantityReview && !mode) return `【数量核对】${title}（${range}，截至 ${timestamp}）共 ${t.total} 份，${t.positive} 人有需求。请核对附件人员和数量，如有调整请回复姓名及最终份数，谢谢！`;
  if (mode === "locked") {
    return `【锁量清单核对】${title}（${range}）已锁量，本次共 ${t.total} 份（邮寄 ${t.shipping} / 自提 ${t.pickup} / 待补 ${t.pending}），详见附件大表。请核对，有差异请及时反馈运营。`;
  }
  if (mode === "shipping" || mode === "pickup") {
    const label = mode === "shipping" ? "邮寄" : "自提";
    const statusText = orderStatus({ statuses: statusTotals(groups), total: t.total }) || "暂无明细";
    return `【${label}进度同步】${title}（${range}，截至 ${timestamp}）当前有效${label}共 ${t.total} 份（${statusText}），详见附件进度表。`;
  }
  const missingPart = missing.length ? ` 未见记录团队：${missing.map(g => g.name).join("、")}，请帮忙核对是否有需求。` : "";
  const pendingPart = t.pending ? ` 其中 ${t.pending} 份待补收件信息，请对应团队跟进。` : "";
  return `【礼品数量进度】${title}（${range}，截至 ${timestamp}）当前共提报 ${t.total} 份（邮寄 ${t.shipping} / 自提 ${t.pickup} / 待补 ${t.pending}），${t.positive} 人有需求。${missingPart}${pendingPart} 详见附件，谢谢！`;
}

function stockReport(s) {
  const {sites:{supplier:a,office:b},totals:t}=s;
  const valid=n=>Number.isSafeInteger(n)&&n>=0;
  check(s.active && s.balanced && s.quotaBalanced && [s.quota,s.reserve,s.pending,s.remaining,t.transit,t.issued,t.lost,t.received].every(valid)
    && [a,b].every(x=>[x.onHand,x.held,x.required,x.free,x.reserved,x.shortage].every(valid)
      && x.onHand===x.held+x.free+x.reserved && x.required===x.reserved+x.shortage)
    && s.physical===a.onHand+b.onHand && a.onHand===t.supplier && b.onHand===t.office
    && s.remaining===a.required+b.required+s.pending && s.physical+t.transit+t.issued+t.lost===t.received+t.adjustment
    && s.gap===s.physical+t.transit-a.held-b.held-s.remaining
    && t.transit===s.transfers.reduce((n,r)=>n+r.remaining,0),"未开账或库存未核平，暂停导出。");
  const row=(name,x)=>'<tr><th>'+name+'</th>'+[x.onHand,x.held,x.required,x.reserved,x.free,x.shortage].map(n=>'<td>'+n+'</td>').join('')+'</tr>';
  const date=new Date(s.asOf).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',hour12:false});
  return `<!doctype html><html lang="zh"><meta charset="utf-8"><title>库存对账</title>
  <style>@page{size:A4;margin:16mm 13mm 19mm}*{box-sizing:border-box}body{margin:0;color:#16304c;font:14px/1.7 system-ui,sans-serif}
  main{padding:30px;max-width:850px;margin:auto}header{background:#123854;color:white;padding:25px;border-radius:12px}
  h1{font-size:26px;margin:9px 0}h2{font-size:18px;margin:30px 0 10px}section{display:flex;justify-content:space-between;margin:20px 0;background:#eff5fa;padding:18px}
  b{font-size:26px;display:block}table{width:100%;border-collapse:collapse;text-align:right}th:first-child{text-align:left}
  th,td{padding:10px 6px;border-bottom:1px solid #dae4ed}td:nth-child(6){color:#087161;font-weight:700}p{color:#496177}
  aside{border-left:4px solid #ca8720;background:#fff7e8;padding:14px;margin:18px 0}footer{margin-top:30px;font-size:12px;color:#607890}
  @media print{main{padding:0}}</style><main><header>礼品运营　 /　 双仓实物对账<h1>${h(s.projectName)}</h1>${h(date)}　上海时间　 ·　 内部核对　 /　 单位为份</header>
  <section>${[['采购总量',s.quota],['两仓实存',s.physical],['调拨在途',t.transit],['净出库',t.issued],['运营预留额度',s.reserve]].map(([l,n])=>'<div>'+l+'<b>'+n+'</b></div>').join('')}</section>
  <h2>各仓还可以动用多少</h2><table><tr><th>仓库</th><th>实存</th><th>冻结</th><th>待履约</th><th>占用</th><th>可用</th><th>缺口</th></tr>
  ${row("供应商",a)}${row("公司仓",b)}</table>
  <p>新邮寄默认由${s.defaultSite==='office'?'公司':'供应商'}仓发货。自提从公司仓领取。仓内可用尚未扣除未分仓的待补需求。</p>
  <h2>全项目待履约 ${s.remaining} 份，含待补 ${s.pending} 份</h2>
  扣除冻结及全部待履约需求，计入调拨在途后${s.gap<0?'还缺':'结余'} ${Math.abs(s.gap)} 份。运营预留是可分配额度，不能与仓内可用相加。
  ${s.alerts.length?'<aside>'+s.alerts.map(h).join('　·　')+'</aside>':''}
  ${s.transfers.length?'<h2>待收调拨 · '+s.transfers.length+' 批</h2>'+s.transfers.slice(0,5).map(r=>'#'+h(r.id)+'　调出 '+h(r.sent)+' 份，待收 '+h(r.remaining)+' 份').join('<br>')+(s.transfers.length>5?'（仅列前五批）':''):''}
  <h2>实物核对</h2>累计入账 ${t.received} ＋ 盘点净差 ${t.adjustment} ＝ 实存 ${s.physical} ＋ 调拨在途 ${t.transit} ＋ 净出库 ${t.issued} ＋ 损失 ${t.lost}
  <footer>按实际交寄或核销计出库，退库冲减净出库。调拨到货须按实收登记。本表仅供核对，未生成发货批次。</footer></main></html>`;
}

const yuan = cents => "¥" + (Number(cents) / 100).toLocaleString("zh-CN", {minimumFractionDigits: 2, maximumFractionDigits: 2});
const text = value => value === undefined || value === null || value === "" ? "—" : clean(String(value));
/** 结算单：单个部门输出完整结算单（费用构成 + 明细），多个部门输出汇总表。金额与运营端逐分一致，来自 get_settlement。 */
function settlementCheck(data) {
  check(data.reportType === "settlement" && Array.isArray(data.departments) && data.totals, "结算快照不完整，请重新查询。");
  for (const d of data.departments) {
    check(Number.isSafeInteger(d.totalCents) && Number.isSafeInteger(d.shippingQuantity) && Number.isSafeInteger(d.pickupQuantity), "结算金额或份数异常。");
    const parts = Object.values(d.costs || {}).reduce((sum, item) => sum + item.cents, 0);
    check(parts === d.totalCents, "部门费用分项与合计不平，请重新取数。");
    if (d.details) {
      const detail = d.details.reduce((sum, item) => sum + item.totalCents, 0) + (d.unlinkedCents || 0)
        + ["carton", "vendorCourier", "fixed"].reduce((sum, key) => sum + (d.costs[key]?.cents || 0), 0);
      check(detail === d.totalCents, "明细与部门合计不平，请重新取数。");
    }
  }
}
function settlementHtml(data) {
  settlementCheck(data);
  const date = new Intl.DateTimeFormat("zh-CN", {timeZone: "Asia/Shanghai", year: "numeric", month: "2-digit", day: "2-digit"}).format(new Date(data.asOf));
  const single = data.departments.length === 1 ? data.departments[0] : null;
  const leaders = d => d.leaders.map(p => text(p.name)).join("、");
  const head = `<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>${h(single ? text(single.name) : text(data.project.name))} 结算单</title>
  <style>@page{size:A4;margin:14mm 13mm 18mm}*{box-sizing:border-box}body{margin:0;color:#1d1d1f;font:13px/1.6 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif}
  main{padding:28px;max-width:820px;margin:auto}.brand{color:#0058b0;font-weight:600}h1{font-size:24px;margin:6px 0 2px}.sub{color:#6e6e73}
  .cards{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:18px 0}.cards div{background:#f5f5f7;padding:12px 14px}.cards small{color:#6e6e73;display:block}.cards b{font-size:20px}
  h2{font-size:15px;margin:22px 0 8px}table{width:100%;border-collapse:collapse}th{background:#f5f5f7;color:#6e6e73;font-weight:600;text-align:left}th,td{padding:7px 8px;border-bottom:1px solid #e5e5ea;vertical-align:top}
  .num{text-align:right;font-variant-numeric:tabular-nums}.total td{border-top:1.5px solid #1d1d1f;font-weight:700;font-size:14px}.muted{color:#86868b}footer{margin-top:22px;font-size:11px;color:#86868b}
  tr{break-inside:avoid}thead{display:table-header-group}@media print{main{padding:0}}</style><main>`;
  if (single) {
    const d = single;
    const rows = Object.values(d.costs).map(item => `<tr><td>${h(text(item.label))}</td><td class="num">${yuan(item.cents)}</td></tr>`).join("");
    const details = d.details ? `<h2>发放明细（${d.details.length} 笔）</h2><table><thead><tr><th>申请人</th><th>方式</th><th>收件人</th><th>收件公司</th><th>城市</th><th class="num">份数</th><th class="num">金额</th></tr></thead><tbody>
      ${d.details.map(r => `<tr${r.counted ? "" : ' class="muted"'}><td>${h(text(r.owner))}</td><td>${h(text(r.method))}${r.counted ? "" : "·仅费用"}</td><td>${r.method === "自提" ? "本人领取" : h(text(r.recipient))}</td><td>${h(text(r.company))}</td><td>${h(text(r.city))}</td><td class="num">${r.quantity}</td><td class="num">${yuan(r.totalCents)}</td></tr>`).join("")}
      ${d.unlinkedCents ? `<tr><td>—</td><td>部门费用</td><td colspan="3">不对应单笔需求的费用</td><td></td><td class="num">${yuan(d.unlinkedCents)}</td></tr>` : ""}</tbody></table>` : "";
    return `${head}<div class="brand">礼品结算单</div><h1>${h(text(d.name))}</h1><div class="sub">${h(text(data.project.name))}${d.leaders.length ? " · 部门负责人 " + h(leaders(d)) : ""} · 出具日期 ${h(date)}</div>
      <div class="cards"><div><small>费用合计</small><b>${yuan(d.totalCents)}</b></div><div><small>寄出</small><b>${d.shippingQuantity} 份</b></div><div><small>自提</small><b>${d.pickupQuantity} 份</b></div></div>
      <h2>费用构成</h2><table><tbody>${rows}<tr class="total"><td>合计</td><td class="num">${yuan(d.totalCents)}</td></tr></tbody></table>${details}
      <footer>金额含礼盒与逐单物流费用；纸箱费按寄出＋自提份数、快递发票费按寄出份数、公共费用按份数分摊到部门，已计入合计。数据与运营中心「费用结算」一致。</footer></main></html>`;
  }
  const t = data.totals;
  return `${head}<div class="brand">礼品结算 · 部门汇总</div><h1>${h(text(data.project.name))}</h1><div class="sub">出具日期 ${h(date)} · ${t.departments} 个部门</div>
    <div class="cards"><div><small>费用合计</small><b>${yuan(t.totalCents)}</b></div><div><small>寄出</small><b>${t.shippingQuantity} 份</b></div><div><small>自提</small><b>${t.pickupQuantity} 份</b></div></div>
    <table><thead><tr><th>部门</th><th>负责人</th><th class="num">寄出</th><th class="num">自提</th><th class="num">合计</th></tr></thead><tbody>
    ${data.departments.map(d => `<tr><td>${h(text(d.name))}</td><td>${h(leaders(d) || "未找到")}</td><td class="num">${d.shippingQuantity}</td><td class="num">${d.pickupQuantity}</td><td class="num">${yuan(d.totalCents)}</td></tr>`).join("")}
    <tr class="total"><td>合计</td><td></td><td class="num">${t.shippingQuantity}</td><td class="num">${t.pickupQuantity}</td><td class="num">${yuan(t.totalCents)}</td></tr></tbody></table>
    <footer>每个部门的结算单可用 --split 分别输出。数据与运营中心「费用结算」一致。</footer></main></html>`;
}
function settlementCsv(data) {
  settlementCheck(data);
  const rows = [["部门", "负责人", "寄出", "自提", "合计（元）"].map(csvCell).join(",")];
  for (const d of data.departments) rows.push([text(d.name), d.leaders.map(p => text(p.name)).join("；"), d.shippingQuantity, d.pickupQuantity, d.totalCents / 100].map(csvCell).join(","));
  return "\uFEFF" + rows.join("\r\n");
}

export function renderReport(data, format = "html", includePeople = false, showUnreported = false) {
  if(data?.reportType==="stock"){
    check(format==="html"&&!includePeople&&!showUnreported,"库存仅可生成内部汇总。");
    return stockReport(data);
  }
  if(data?.reportType==="settlement"){
    check(!showUnreported,"结算单不含未报名单。");
    check(format==="html"||format==="csv","结算单可输出 .pdf、.png、.html 或 .csv。");
    return format==="csv" ? settlementCsv(data) : settlementHtml(data);
  }
  const render = new Map([["html", html], ["md", markdown], ["csv", csv]]).get(format);
  check(render, "输出文件扩展名只能为 .html、.md 或 .csv。");
  const model=snapshot(data, includePeople, showUnreported);
  if (data.quantityReview && format==="html" && !model.mode && !showUnreported) return quantitySheet(model,data);
  return render(model);
}

async function openBrowser() {
  const { chromium } = await import("playwright").catch(() => {
    throw new Error("图片或 PDF 需要本机 Playwright 和 Google Chrome。也可改为输出 .html。");
  });
  return chromium.launch({channel:"chrome",headless:true});
}

export async function exportReports(data, values) {
  const format = extname(values.out).slice(1).toLowerCase();
  const print = format==="png" || format==="pdf";
  const render = report=>renderReport(report,print?"html":format,Boolean(values.people),Boolean(values["include-unreported"]));
  const main = render(data);
  check(!values.split || !values["include-unreported"],"内部未报名单不可批量分发。");
  const browser = print ? await openBrowser() : null;
  try {
    const page = await browser?.newPage({offline:true,javaScriptEnabled:false,viewport:{width:850,height:800},deviceScaleFactor:1.5});
    async function save(path,content) {
      let output = content;
      if (page) {
        await page.setContent(content);
        if (format==="pdf") output = await page.pdf({format:"A4",preferCSSPageSize:true,printBackground:true,
          displayHeaderFooter:true,headerTemplate:"<div></div>",
          footerTemplate:'<div style="width:100%;text-align:center;font-size:9px;color:#657586"><span class="pageNumber"></span> / <span class="totalPages"></span></div>'});
        else {
          const height = (await page.locator("main").boundingBox()).height;
          check(height < 15000,"报告过长，请按团队拆分或改用 PDF。");
          output = await page.screenshot({fullPage:true,type:"png"});
        }
      }
      writeFileSync(path,output,{flag:"wx",mode:0o600});
    }
    if (values.split) mkdirSync(values.split,{mode:0o700});
    await save(values.out,main);
    if (values.split && data.reportType==="settlement") {
      for (const [index,d] of data.departments.entries()) {
        const part = {...data,departments:[d],totals:{departments:1,shippingQuantity:d.shippingQuantity,pickupQuantity:d.pickupQuantity,totalCents:d.totalCents}};
        const label = clean(d.name).replace(/[^\p{L}\p{N}_-]/gu,"_").slice(0,40);
        await save(join(values.split,String(index+1).padStart(3,"0")+"-"+label+"-结算单."+format),render(part));
      }
    } else if (values.split) {
      for (const [index,team] of data.teams.entries()) {
        const scope = {teamOnly:data.scope.teamOnly,departmentCode:team.code,departmentName:team.name};
        const part = {...data,order:undefined,scope,teams:[team],totals:team,members:data.members?.filter(row=>row.departmentCode===team.code)};
        const label = clean(team.name).replace(/[^\p{L}\p{N}_-]/gu,"_").slice(0,40);
        const filename = String(index+1).padStart(3,"0")+"-"+label+"."+format;
        await save(join(values.split,filename),render(part));
      }
    }
  } finally { await browser?.close(); }
}

if (import.meta.main) {
  try {
    const { values } = parseArgs({options: {input:{type:"string"},out:{type:"string"},split:{type:"string"},people:{type:"boolean"},"include-unreported":{type:"boolean"}}});
    check(values.input && values.out, "用法：node report.mjs --input 文件或- --out 进度.html [--people]");
    const data = JSON.parse(readFileSync(values.input === "-" ? 0 : values.input,"utf8"));
    await exportReports(data,values);
  } catch (error) {
    console.error(error instanceof SyntaxError ? "无法解析 JSON 快照。" :
      error.code === "EEXIST" ? "输出文件已存在，请换一个新文件名。" :
      error.code || error instanceof TypeError ? "报表参数、输入或输出异常。" : error.message);
    process.exitCode = 1;
  }
}
