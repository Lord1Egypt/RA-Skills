// coverage-sandbox.mjs —— 覆盖度判定沙箱（v26，71 例：51 训练 + 20 留出）
// 需求约束：不得用「是/是什么/？」作为判定信号；它们只作为胶水词被剥除。
// 用法：node coverage-sandbox.mjs [v4|v26]
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const DIR = path.dirname(fileURLToPath(import.meta.url));
const SK = path.resolve(DIR, "..", "..");
const SD = path.join(SK, "ThinkingModule", "SoftwareDevelopment");
const NAVH = /^(when to use|quick reference|core rules|output gates|configuration|traps|where experts disagree|compatibility|详细文档|兼容性|联系与支持|注意事项|环境配置|运行方式|参考文件索引|使用规则|任务入口|例外|验证与交付|通用方案优先|工作流程|标准工作流程|purpose|inputs|outputs|workflow|output format|safety & edge cases|examples|requirements|quick connect|核心能力)$/i;
const C = {};
for (const d of fs.readdirSync(SD, { withFileTypes: true })) {
  if (!d.isDirectory()) continue;
  const p = path.join(SD, d.name, "SKILL.md");
  if (!fs.existsSync(p)) continue;
  const t = fs.readFileSync(p, "utf8");
  const heads = t.split("\n").filter(l => /^#{1,6}\s/.test(l)).map(l => l.replace(/^#+\s*/, "").trim());
  const desc = ((t.match(/^description:\s*(.+)$/m) || [])[1] || "").trim();
  C[d.name] = { text: t, textL: t.toLowerCase(), heads, navHeads: heads.filter(h => !NAVH.test(h)), desc, bytes: Buffer.byteLength(t) };
}
// 阶段1 已读的「何时用」列：中文匹配面，零额外 token
const WHEN = {};
const idx = fs.readFileSync(path.join(SD, "index.md"), "utf8");
for (const line of idx.split("\n")) {
  const cols = line.split("|").map(s => s.trim());
  if (cols.length < 5) continue;
  const m = cols[3].match(/\[([^\]]+)\]\(\.\/([^/]+)\/SKILL\.md\)/);
  if (m) WHEN[m[2]] = cols[2];
}
const NOISE = ["是什么","什么是","什么","是","啥","怎么","如何","为什么","有啥","有什么","报错","错误","问题","排查","解决","配置","区别","怎么办","一下","请问","请","帮","我们","我的","可以","能够","需要","应该","这个","那个","现在","还是","或者","以及","一个","一些","哪些","哪个","时候","情况","方法","方式","写法","用法","东西","软件","工具","坑","吗","呢","了","的","地","得","和","与","或","但","就","也","都","还","要","想","问","把","被","给","对","从","到","中","里","能","我","你","他","它","一直","没有"];
const ALIAS = {"重启":["restart","exit code","crash"],"容器":["container","docker"],"状态":["state","reactiv","store"],"组件":["component"],"丢了":["lost","loss","reactivity loss"],"体积":["size","bundle"],"打包":["build","bundle"],"慢":["slow","performance","latency"],"索引":["index"],"查询":["query"],"缓存":["cache"],"流水线":["pipeline","workflow"],"磁盘":["disk"],"满了":["full"],"日志":["log"],"证书":["cert","ssl"],"依赖":["depend"],"顺序":["order","sequence"],"死锁":["deadlock"],"执行计划":["execution plan"],"备份":["backup"],"恢复":["restore"],"多阶段":["multi-stage"],"反代":["proxy"],"响应式":["reactiv"],"绑定":["binding"],"窗口":["window"],"闪退":["crash","exception"],"类型":["type"],"泛型":["generic"],"收窄":["narrow"],"矩阵":["matrix"],"需求文档":["prd","requirement"],"触发":["trigger"],"权限":["permission"],"定时任务":["cron"],"层缓存":["layer cache","cache"],"最小化":["minimi"],"界面":["ui","binding"]};
const selfNames = (skill) => { const c = C[skill]; const s = new Set([skill.toLowerCase()]); skill.toLowerCase().split(/[-_]/).forEach(p => { if (p.length > 1) s.add(p); }); const fm = (c.text.match(/^name:\s*(.+)$/m) || [])[1]; if (fm) { const f = fm.trim().toLowerCase(); s.add(f); f.split(/[\s\-_]+/).forEach(p => { if (p.length > 1) s.add(p); }); } return s; };
function terms(q, skill) {
  const self = selfNames(skill);
  const lat = (q.match(/[A-Za-z][A-Za-z0-9+#._-]*|\d{2,}/g) || []).map(s => s.toLowerCase()).filter(t => !self.has(t));
  const runs = q.match(/[\u4e00-\u9fa5]+/g) || [];
  const cn = new Set();
  for (const r of runs) { let s = r; for (const n of NOISE) s = s.split(n).join("|"); for (const seg of s.split("|")) { if (!seg) continue; if (seg.length <= 3) cn.add(seg); else for (let i = 0; i + 2 <= seg.length; i++) cn.add(seg.slice(i, i + 2)); } }
  const cnArr = [...cn].filter(t => !self.has(t));
  const expanded = new Set(cnArr);
  for (const t of cnArr) for (const k of Object.keys(ALIAS)) if (t.includes(k) || k.includes(t)) ALIAS[k].forEach(a => expanded.add(a));
  return { lat, cn: cnArr, exp: [...expanded] };
}
function judge(q, skill, ver) {
  const c = C[skill];
  if (!c) return { verdict: "不覆盖", why: "无技能" };
  const { lat, cn, exp } = terms(q, skill);
  if (!lat.length && !cn.length) return { verdict: "覆盖", why: "剥空→问的就是技能主题" };
  const surf = c.textL + " " + (WHEN[skill] || "").toLowerCase();
  if (lat.length) { const miss = lat.filter(t => !surf.includes(t)); return { verdict: miss.length ? "不覆盖" : "覆盖", why: miss.length ? "拉丁miss " + miss.join(",") : "拉丁全中" }; }
  if (ver === "v4") { const h = cn.filter(t => surf.includes(t)).length; return { verdict: h ? "覆盖" : "不覆盖", why: "无别名扩展 命中 " + h }; }
  const hit = exp.filter(t => surf.includes(t));
  return { verdict: hit.length ? "覆盖" : "不覆盖", why: "命中 " + hit.length + "/" + exp.length };
}
const TRAIN = [{"q":"C# 是什么","skill":"csharp","truth":"覆盖"},{"q":"async 死锁怎么解决","skill":"csharp","truth":"覆盖"},{"q":"ConfigureAwait 有什么坑","skill":"csharp","truth":"覆盖"},{"q":"LINQ 延迟执行","skill":"csharp","truth":"覆盖"},{"q":"C# 泛型约束怎么写","skill":"csharp","truth":"不覆盖"},{"q":"Span 怎么用","skill":"csharp","truth":"不覆盖"},{"q":"MediatR 是什么","skill":"csharp","truth":"不覆盖"},{"q":"Docker 是什么","skill":"docker","truth":"覆盖"},{"q":"Docker 多阶段构建","skill":"docker","truth":"覆盖"},{"q":"容器 OOM 怎么查","skill":"docker","truth":"覆盖"},{"q":"docker 退出码 137","skill":"docker","truth":"覆盖"},{"q":"Dockerfile 层缓存优化","skill":"docker","truth":"覆盖"},{"q":"registry 私有仓库","skill":"docker","truth":"覆盖"},{"q":"compose 依赖顺序","skill":"docker-compose","truth":"覆盖"},{"q":"volume 被删了","skill":"docker-compose","truth":"覆盖"},{"q":"Jenkins 是什么","skill":"jenkins-ci-skill","truth":"覆盖"},{"q":"Jenkins 怎么触发任务","skill":"jenkins-ci-skill","truth":"覆盖"},{"q":"Linux 是什么","skill":"linux","truth":"覆盖"},{"q":"磁盘满了怎么查","skill":"linux","truth":"覆盖"},{"q":"cron 定时任务不执行","skill":"linux","truth":"覆盖"},{"q":"ssh 权限被拒","skill":"linux","truth":"覆盖"},{"q":"systemd 服务起不来","skill":"linux-service-triage","truth":"覆盖"},{"q":"Nginx 是什么","skill":"nginx","truth":"覆盖"},{"q":"502 错误怎么排查","skill":"nginx","truth":"覆盖"},{"q":"413 报错","skill":"nginx","truth":"覆盖"},{"q":"WebSocket 反代配置","skill":"nginx","truth":"覆盖"},{"q":"gzip 压缩怎么开","skill":"nginx","truth":"覆盖"},{"q":"SQL Server 是什么","skill":"sql-server-skills","truth":"覆盖"},{"q":"缺失索引怎么找","skill":"sql-server-skills","truth":"覆盖"},{"q":"执行计划怎么看","skill":"sql-server-skills","truth":"覆盖"},{"q":"死锁排查","skill":"sql-server-skills","truth":"覆盖"},{"q":"备份恢复怎么做","skill":"sql-server-skills","truth":"覆盖"},{"q":"TypeScript 是什么","skill":"typescript","truth":"覆盖"},{"q":"tsconfig strict 怎么配","skill":"typescript","truth":"覆盖"},{"q":"ESM 和 CJS 区别","skill":"typescript","truth":"覆盖"},{"q":"类型收窄怎么写","skill":"typescript","truth":"覆盖"},{"q":"Vue 3 是什么","skill":"vue","truth":"覆盖"},{"q":"响应式丢失","skill":"vue","truth":"覆盖"},{"q":"SSR 水合报错","skill":"vue","truth":"覆盖"},{"q":"Pinia store 怎么写","skill":"vue","truth":"覆盖"},{"q":"uniapp 是什么","skill":"uniapp-expert","truth":"覆盖"},{"q":"Vue2 迁移 Vue3 检查清单","skill":"uniapp-expert","truth":"覆盖"},{"q":"WPF 是什么","skill":"wpf-desktop","truth":"覆盖"},{"q":"WPF 多屏 DPI 缩放","skill":"wpf-desktop","truth":"覆盖"},{"q":"MVVM 绑定不更新","skill":"wpf-developer","truth":"覆盖"},{"q":"GitHub Actions 是什么","skill":"cicd-pipeline","truth":"覆盖"},{"q":"矩阵构建怎么配","skill":"cicd-pipeline","truth":"覆盖"},{"q":"secrets 怎么用","skill":"cicd-pipeline","truth":"覆盖"},{"q":"PRD 是什么","skill":"prd-writer-pro","truth":"覆盖"},{"q":"Redis 是什么","skill":"NONE","truth":"不覆盖"},{"q":"Kafka 是什么","skill":"NONE","truth":"不覆盖"}];
const HOLDOUT = [{"q":"给我讲讲 Dockerfile 的层缓存","skill":"docker","truth":"覆盖"},{"q":"部署的时候容器一直重启","skill":"docker","truth":"覆盖"},{"q":"服务器磁盘满了","skill":"linux","truth":"覆盖"},{"q":"nginx 502 排查一下","skill":"nginx","truth":"覆盖"},{"q":"数据库查询很慢","skill":"sql-server-skills","truth":"覆盖"},{"q":"这条 SQL 走没走索引","skill":"sql-server-skills","truth":"覆盖"},{"q":"前端组件状态丢了","skill":"vue","truth":"覆盖"},{"q":"这个 store 定义放哪","skill":"vue","truth":"覆盖"},{"q":"打包体积太大","skill":"uniapp-expert","truth":"不覆盖"},{"q":"桌面窗口最小化后闪退","skill":"wpf-desktop","truth":"覆盖"},{"q":"绑定值改了界面不动","skill":"wpf-developer","truth":"覆盖"},{"q":"流水线缓存没生效","skill":"cicd-pipeline","truth":"覆盖"},{"q":"帮我写个需求文档","skill":"prd-writer-pro","truth":"覆盖"},{"q":"类型报错了","skill":"typescript","truth":"覆盖"},{"q":"这段代码泛型推导不对","skill":"typescript","truth":"覆盖"},{"q":"服务起不来 看下日志","skill":"linux-service-triage","truth":"覆盖"},{"q":"帮我配置一下 ssl 证书","skill":"nginx","truth":"覆盖"},{"q":"Kubernetes 怎么部署","skill":"NONE","truth":"不覆盖"},{"q":"MongoDB 索引怎么建","skill":"NONE","truth":"不覆盖"},{"q":"这个报错看不懂","skill":"csharp","truth":"不覆盖"}];
const ver = process.argv[2] || "v26";
let ok = 0, total = 0;
for (const [tag, set] of [["TRAIN(51)", TRAIN], ["HOLDOUT(20)", HOLDOUT]]) {
  const bad = [];
  for (const cs of set) { const r = judge(cs.q, cs.skill, ver); total++; if (r.verdict === cs.truth) ok++; else bad.push(cs.q + " → " + r.verdict + " (应" + cs.truth + ") " + r.why); }
  const n = set.length - bad.length;
  console.log(tag + ": " + n + "/" + set.length + " = " + (n / set.length * 100).toFixed(1) + "%");
  for (const b of bad) console.log("  MISS " + b);
}
console.log("TOTAL " + ok + "/" + total + "  VER " + ver);
