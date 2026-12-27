// 技能自描述：一次输出环境、可用命令、内容层 schema 与必 FAIL 规则。
// 目的是让 Agent 不必读源码、不必摸软链与 argv——实测南宁单为此花掉 127 秒 ＋ 17 条命令 ＋ 2 个探针。
// 只输出「必 FAIL 的结构性规则」，不输出高歧义 WARN 词表：
// 后者会诱导 Agent 为过闸绕词，实测曾把官方称号「国家级夜间文化和旅游消费集聚区」删成失真。
import { realpathSync, existsSync, readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = join(HERE, "..");

export function describe() {
  return {
    skillRoot: realpathSync(ROOT),
    node: process.version,
    howToRun: `用绝对路径执行：node ${join(realpathSync(ROOT), "scripts", "<脚本>.mjs")} <参数>；--out 必须指向当前任务工作区，切勿写入技能安装目录；不要先切换目录再用相对路径调用脚本`,
    commands: {
      "amap.mjs doctor [--city X]": "通道预检（3–5秒）：探测 getDistrict / poiInfo / poiTips / 算路四个纯 HTTP 接口，输出 mode（T0 / T1a / offline）与下一步参数指引（零浏览器、免 Key）",
      "amap.mjs city <城市>": "城市 → adcode 与中心点",
      'amap.mjs search "词1@2" "词2@2" --city X --json': "批量策展核实，一次查完",
      'amap.mjs leg <A> <B> | leg "A>B" "C>D" --city X': "单段/多段全方式真实对照 ＋ contentKey",
      "trip.mjs --city X --days N --points … --emit-content-stub --out DIR": "多日：一轮出 data/html/md ＋ 内容层骨架（零浏览器）",
      "citywalk.mjs --city X --points … --emit-content-stub --out DIR": "单日：同上",
      "trip.mjs … --content <内容层.json> --out DIR": "补完内容层后出终版，末尾自动跑静态自检",
      "trip.mjs … --hubs \"站1;站2\" --lodging \"地铁站\" --emit-content-stub": "同一轮预填返程与住宿锚点（只填 _measured，mode 留空由你核验后选）",
      "trip.mjs … --plan-only [--content <骨架.json>]": "多日：只看分组与链序，0 产物、零算路请求；对输入顺序完全不变，未改点集/门点时只跑 1 次。改了 gate 或点集带 --content 预览新站序（JSON 附 expectedLegKeys 与失效的 orphanLegKeys）",
      "static-check.mjs --content <content.json> [data.json]": "0.1 秒单扫内容层（不读 html/md）：输出 issues/arrowIssues/warns/notes 与 STATIC-OK(0)/STATIC-FAIL(1)",
    },
    contentSchema: {
      overview: { lead: "string 行程整体导语", points: "[{label,text}] 要点" },
      "points[poiId]": {
        intro: "string 人文来历（须附 sources）",
        why: "string 为什么排它（须附 sources）",
        officialTags: "string[] 只能来自高德详情页实测；拿不到就留空并标注未核实",
        tags: "string[] 自撰看点词，页面单独标注",
        sources: "[{title,url}] 可核验来源，红线：不可省",
        stayMinutes: "number 建议停留",
        insideMeters: "number 景区内部步行量估算（接口无此数据，需自行估）",
        bestTime: "string 最佳时段",
        constraints: "[{kind,text,source,checkedAt,…}] 硬约束：闭馆日/预约/停止入园/门票/禁行",
        gate: "{entry:{lng,lat,name},exits:[…]} 单向景区门点；不给则脚本自动取接口 entrances/exits。偏移大且属步行簇想回落中心点时，用 _gateHint.center 同时填 gate.entry 与 gate.exits——只填 entry 会残留接口旧出口",
        photo: 'string 图片 URL；写 "" 可合法隐藏坏图（目视确认拍的不是本体时），不要手改产物',
      },
      "legs[起点POI>终点POI]": {
        mode: "留空＝按距离自动选；填了才标「推荐」且必须给 reason",
        reason: "string 推荐理由（须联网核验现实禁行/单向/停运）",
        sources: "[{title,url}]",
        forbidModes: 'string[] 可选，本段「其它方式」对照里过滤掉的现实禁行方式（如 ["ride"]，枚举 walk/ride/bus/car/motor）',
        modeLabel: "string 可选，覆盖该段主方式的展示标签（如「轮渡」；mode 留空也生效），同时该段不计入 walkMetersOf 步行步数",
        _measured: "机器实测的各方式距离时长票价，可直接引用（注意 depart/measuredAt 时效）",
      },
      meals: "[{slot,minutes,area,text,afterId?}] slot 取 早餐/午餐/晚餐/夜宵",
      lodging: "[{area,anchorPoi,why}] anchorPoi 必须是真实交通节点名（地铁站/枢纽），不要给片区质心",
      returnTrip: "[{to,mode,minutes,note,checkedAt}]",
      checklist: "[{text,source,checkedAt}]",
      planB: "[{when,swap,why}]",
      budget: "[{item,low,high,unit?,note,source?,checkedAt?}] low/high 为区间上下界，unit 默认元",
      cityTransit: "{lines:[{line,use,exit?,source?,checkedAt?}],note?} 市内地铁与接驳",
    },
    mealSlotClock: { 早餐: "08:00", 午餐: "11:30", 晚餐: "17:30", 夜宵: "21:00" },
    contentWordingRules: {
      scannedFields: "overview.lead、overview.points[].text、points[].why/intro/bestTime、planB[].when/swap/why、meals[].text、lodging[].why、returnTrip[].note、checklist[].text（未列字段一律不扫词表）",
      failVsExit: "FAIL 指 staticReport 判 STATIC-FAIL（终跑产物照写、exit 0、stderr 打 ✗，须修完重跑；static-check.mjs 独立 CLI 判 FAIL 时 exit 1）。真正 exit≠0 不产出的硬阻断只有：①半成品门禁 exit 2（--allow-partial 豁免）②entry 约束缺相距 >50m 的 gate.entry/exits exit 1 ③content 文件缺失/JSON 损坏",
      rows: [
        { rule: "天序词：Day N（不分大小写）、第N天/第N站、第X天/第X站（一二三四五六七八九十）", scope: "全部已扫字段", level: "issues → STATIC-FAIL", exempt: "已扫字段无豁免" },
        { rule: "相对天数词：次日、隔天、前一天、头一天、最后一天", scope: "overview.lead、overview.points[].text、why、intro、bestTime", level: "issues → STATIC-FAIL", exempt: "planB.*、meals[].text、lodging[].why、returnTrip[].note、checklist[].text 豁免（可写「次日」）" },
        { rule: "时段词：上午/下午/傍晚/清晨/晚上/夜间/黄昏", scope: "overview.lead、overview.points[].text、why、intro", level: "warns（仅 WARN，不判 FAIL）", exempt: "bestTime 及第 2 行豁免字段不查" },
        { rule: "位置词：起点/终点/首站/末站/开头/收尾/压轴/后半段/前半段", scope: "全部已扫字段", level: "warns（仅 WARN，不判 FAIL）", exempt: "已扫字段内无豁免；「第八市场」不含上述词不触发" },
        { rule: "承接句式：从…走到这里/此处、看完…接着、逛完…去、离开…后、上一站/下一站、再往…走", scope: "全部已扫字段", level: "warns（仅 WARN，不判 FAIL）", exempt: "已扫字段内均只 WARN（官方称号「第一批…」等不阻断）" },
        { rule: "文本内 X→Y 或 X->Y（X/Y 为 2–12 字非空白标点片段）且命中本次站点名，但非本次相邻有向边", scope: "全部已扫字段（站点标签非空时）", level: "arrowIssues → STATIC-FAIL", exempt: "单扫未传 data.json（无站序边集合）时不查" },
      ],
    },
    degraded: {
      when: "www.amap.com 部分或全部接口返回非 JSON 风控页 / doctor mode 非 T0",
      autoChain: "T0（getDistrict + poiInfo + 算路接口）→ 按接口路径熔断后自动走 T1a（纯 HTTP 免 Key：城市解析 /ssr/api/getDistrict，POI 检索 /service/poiTips）→ 仍不通则走外部坐标/路线文件",
      t1aNotes: [
        "T1a 仍属 www.amap.com 纯 HTTP 免 Key，保持全程零浏览器，请求路径互不误伤熔断",
        "poiTips 只保留 x/y 为有限非零数且 poiid 以 B0 开头的具名点（自动滤掉无坐标泛类目词）；--theme 检索词用 ${area||city} ${theme}",
        "poiTips 不含实景图与评论热度：无图点留空并在页面如实标注，自动跳过热度门限并在 selectionNote 写明未获取评论热度、未按热度排序",
      ],
      workflow: [
        "先运行 amap.mjs doctor --city <城市>（3–5秒，看 mode 与 channels，勿反复全量重跑 trip/citywalk）",
        "doctor mode 为 T0 或 T1a 且算路可用时，直接按默认 --points / --area --theme 参数跑官方脚本（自动降级 T1a）",
        "若 doctor mode 为 offline（或 POI 接口全挂）：用 web_search 查景点公开坐标写 --places-file（必填 coordSystem 与 coordSource），坐标来源与统一 GCJ-02 转换由脚本处理",
        "算路接口不可用时的距离耗时：优先把检索到的真实路线数值写入 routes 或 --route-data（附 source 链接）；只有显式传 --allow-estimate 才启用几何估算并满屏标「估算」",
      ],
      placesFileSchema: {
        coordSystem: "顶层默认坐标系，必填 gcj02 / wgs84 / bd09（脚本统一转 GCJ-02，缺了直接报错）",
        coordSource: "坐标公开出处（链接或明确来源说明，必填）",
        city: "{ name, adcode?, lng?, lat?, coordSystem? } 可选；不给则由点位坐标均值推算",
        points: "[{ name, label?, lng, lat, id?, address?, photo?(https), coordSystem?, coordSource? }]",
        routes: "可选 [{ from, to, mode(walk/ride/bus/car), meters, minutes, fare?, source }]（T2 外部实查路线，from/to 写点名或 label）",
      },
      flags: {
        "places-file": "外部坐标与候选 JSON 路径；传了即跳过城市解析与 POI 检索，其余参数（--points/--area/--theme/--max-points/--max-km/--per-day）照常生效",
        "route-data": "可选外部路线 JSON（数组或 {routes:[…]}），与坐标文件内 routes 合并",
        "days auto": "仅用于单轮不可追问或用户要求先出方案的环境：按 ceil(点位数/perDay) 推算天数（夹 1–7，候选为空默认 2），抬头与 data.daysBasis 显式标注",
        "allow-estimate": "显式布尔开关：默认关闭绝不静默估算；开启后估算段在 data 标 estimated:true/source:geometric-estimate，HTML/MD 每段、抬头、体力行与边界均标「估算」并附导航链接说明",
      },
      staticCheckCli: "全量：node <skillRoot>/scripts/static-check.mjs <html> <data.json> [content.json] [--md <md>]；单扫内容层：node <skillRoot>/scripts/static-check.mjs --content <content.json> [data.json]（均 STATIC-OK 退出 0，STATIC-FAIL 退出 1）",
      rules: [
        "本地脚本只允许修改内容层 JSON；任何情况下禁止自写脚本拼装 .md/.html/.data.json 三件套",
        "缺城市/地点必须请用户补充；仅缺天数且单轮不可追问时用 --days auto 并在交付中说明",
        "坐标必须填 coordSystem 与 coordSource，禁止把未核实的估算坐标声称来自官方机构",
      ],
    },
    hardRules: [
      "已扫字段禁写天序词 Day N / 第N天 / 第N站（判 STATIC-FAIL）；上一站/下一站与起点/终点等位置词只报 WARN 不判 FAIL（详见 contentWordingRules.rows）",
      "相对天数词（次日/隔天/前一天/头一天/最后一天）在 overview/why/intro/bestTime 判 STATIC-FAIL，在 planB/meals/lodging/returnTrip/checklist 豁免",
      "文本里的 X→Y 必须是本次真实相邻边，写反或臆造判 STATIC-FAIL（arrowIssues）",
      "legs 键必须是本次真实相邻段，否则成孤儿键静默失效并判 STATIC-FAIL；改 gate 后先用 --plan-only --content 拿 expectedLegKeys 对齐",
      "面向用户的正文不得出现 --xxx 之类 CLI 参数",
      "产物 .html/.md/.data.json 只读，严禁手改或由自写脚本拼装；要改就改内容层或传 --places-file 后用官方脚本重生成",
    ],
    notScriptable: [
      "开放时间/门票/闭馆：高德纯 HTTP 接口的 price/deepinfo/traffic/poiclosed 实测恒为空，必须联网核验",
      "intro/why 的人文撰写与 sources 可核验来源：技能诚信红线，不可省",
      "insideMeters：接口无此数据；用 shape_region bbox 代理实测误差 0.7–6.3 倍，不可用",
      "策展（选哪几个经典点）：世界知识",
    ],
    boundaries: [
      "默认流全程零浏览器；静态自检输出 STATIC-OK（仅静态规则，未验浏览器渲染），不等于全量 PASS",
      "规划器对输入顺序完全不变（改 --points 顺序无用）；未改点集/门点时 --plan-only 只跑 1 次，改了 gate/点集用 --plan-only --content 预览，不要 import 内部模块穷举",
      "用户点名的点绝不替换、绝不跳过；超容量的点显式列入 dropped",
    ],
  };
}

const argv = process.argv.slice(2);
const isCli = (() => {
  if (!process.argv[1]) return false;
  try { return import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href; } catch { return false; }
})();
if (isCli) {
  const d = describe();
  if (argv.includes("--env-only")) {
    console.log(JSON.stringify({ skillRoot: d.skillRoot, node: d.node, howToRun: d.howToRun, scriptsPresent: ["amap.mjs", "trip.mjs", "citywalk.mjs", "static-check.mjs"].filter((f) => existsSync(join(HERE, f))) }, null, 2));
  } else {
    console.log(JSON.stringify(d, null, 2));
  }
}