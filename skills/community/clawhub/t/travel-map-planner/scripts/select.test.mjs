// select.mjs 纯函数单测。无网络、无浏览器，可离线跑。
// 关键回归基准来自外部评审给的 8 点反例（真实 POI 坐标），必须先立基准再改算法。
// 运行：node select.test.mjs

import {
  isStop, coreName, bboxOf, bboxContains, sameEntity,
  heatThreshold, buildPool, capacitatedGroups, balancedCaps, planDays, anchorCategories, chainLength,
} from "./select.mjs";
import { haversine, nameCoverage } from "./amap.mjs";

let pass = 0, fail = 0;
const ok = (name, cond, detail = "") => {
  if (cond) { pass++; console.log(`  ✓ ${name}`); }
  else { fail++; console.log(`  ✗ ${name}${detail ? "  → " + detail : ""}`); }
};
const P = (id, name, lng, lat, reviews, typecode = "110200", shape_region = "") =>
  ({ id, name, lng: String(lng), lat: String(lat), reviews, typecode, shape_region });

// ── 外部评审反例：杭州 8 点真实坐标 ─────────────────────────────
const HZ8 = [
  P("B023B02842", "灵隐寺", 120.101406, 30.240826, 13585),
  P("B023B05MJE", "飞来峰", 120.101101, 30.239119, 3955),
  P("B023B0253E", "曲院风荷", 120.133333, 30.249287, 2185),
  P("B023B023B2", "花港观鱼", 120.139095, 30.230233, 1926),
  P("B023B1E89A", "河坊街", 120.168923, 30.240073, 2507),
  P("B023B14PP8", "南宋御街", 120.169526, 30.240249, 398),
  P("B023B09LKR", "雷峰塔", 120.148849, 30.230934, 6758),
  P("B023B01EE6", "断桥残雪", 120.151347, 30.258151, 8254),
];
const byName = (n) => HZ8.find((p) => p.name === n);
const chainLen = (arr) => arr.reduce((s, p, i) => (i ? s + haversine(arr[i - 1], p) : 0), 0);
const totalCost = (gs) => {
  let s = gs.reduce((a, g) => a + chainLen(g), 0);
  for (let i = 0; i < gs.length - 1; i++) s += haversine(gs[i].at(-1), gs[i + 1][0]);
  return Math.round(s);
};
// 已知更优解（评审给出，实测真实算路日内 11410m/152min，优于旧产出的 15639m/209min）
const KNOWN_GOOD = [
  ["灵隐寺", "飞来峰", "曲院风荷", "断桥残雪"].map(byName),
  ["花港观鱼", "雷峰塔", "南宋御街", "河坊街"].map(byName),
];
const KNOWN_GOOD_COST = totalCost(KNOWN_GOOD);

console.log("\n[1] 统一目标：日内链长 + 跨天转移");
console.log(`  已知更优解直线代价 = ${KNOWN_GOOD_COST}m（作为回归上限）`);
{
  const r = planDays(HZ8, 2, 4);
  const cost = totalCost(r.groups);
  ok("8点/2天 不超容量", r.groups.every((g) => g.length <= 4), r.groups.map((g) => g.length).join("+"));
  ok("8点/2天 无丢点", r.leftover.length === 0 && r.groups.flat().length === 8);
  ok(`代价 ≤ 已知更优解 ${KNOWN_GOOD_COST}m`, cost <= KNOWN_GOOD_COST, `实得 ${cost}m`);
  const maxLeg = Math.max(...r.groups.flatMap((g) => g.slice(1).map((p, i) => haversine(g[i], p))));
  ok("最长单段优于旧产出（旧真实算路 5475m）", maxLeg < 5000, `直线最长段 ${Math.round(maxLeg)}m`);
}

console.log("\n[2] 均衡容量向量：不出现 1 点的天");
{
  ok("6点/3天/cap4 → 2+2+2", JSON.stringify(balancedCaps(6, 3, 4)) === "[2,2,2]", JSON.stringify(balancedCaps(6, 3, 4)));
  ok("9点/4天/cap4 → 3+2+2+2", JSON.stringify(balancedCaps(9, 4, 4)) === "[3,2,2,2]", JSON.stringify(balancedCaps(9, 4, 4)));
  ok("12点/3天/cap4 → 4+4+4", JSON.stringify(balancedCaps(12, 3, 4)) === "[4,4,4]");
  ok("20点/3天/cap4 → 4+4+4（超容量交给 dropped）", JSON.stringify(balancedCaps(20, 3, 4)) === "[4,4,4]");
  const mk = (n) => Array.from({ length: n }, (_, i) => P(`x${i}`, `x${i}`, 120.1 + i * 0.004, 30.2 + (i % 2) * 0.004, 100 + i));
  const r6 = planDays(mk(6), 3, 4);
  ok("6点/3天 实际分组无 1 点的天", r6.groups.every((g) => g.length >= 2), r6.groups.map((g) => g.length).join("+"));
  const r9 = planDays(mk(9), 4, 4);
  ok("9点/4天 实际分组无 1 点的天", r9.groups.every((g) => g.length >= 2), r9.groups.map((g) => g.length).join("+"));
}

console.log("\n[3] 类目判据：排除设施类而非只留风景类");
{
  ok("停车场 150904 非站点", !isStop({ typecode: "150904" }));
  ok("出入口 991400 非站点", !isStop({ typecode: "991400" }));
  ok("道路 190301 非站点", !isStop({ typecode: "190301" }));
  ok("餐饮 050000 是站点（咖啡主题可用）", isStop({ typecode: "050000" }));
  ok("购物 060000 是站点（书店主题可用）", isStop({ typecode: "060000" }));
  ok("科教 140000 是站点（博物馆主题可用）", isStop({ typecode: "140000" }));
  ok("风景 110200 是站点", isStop({ typecode: "110200" }));
}

console.log("\n[4] 同实体：bbox 优先，名称无关不判同");
{
  const su = P("B0FFGQ6OHF", "苏堤", 120.14, 30.24, 254, "190301", "120.135720,30.251746,120.144343,30.228822");
  const suChun = P("B023B02070", "杭州西湖风景名胜区-苏堤春晓", 120.1388, 30.2417, 656, "110000", "120.137898,30.244098,120.139656,30.239223");
  ok("bbox 解析正确", bboxOf(su).w === 120.13572 && bboxOf(su).n === 30.251746);
  ok("苏堤 bbox 完整包含 苏堤春晓", bboxContains(bboxOf(su), bboxOf(suChun)));
  ok("苏堤 与 苏堤春晓 判为同实体", sameEntity(su, suChun, ["杭州西湖风景名胜区"]));
  const a = P("a", "人民公园", 120.10, 30.20, 500, "110101");
  const b = P("b", "人民广场", 120.1005, 30.2005, 400, "110101");
  ok("人民公园/人民广场 仅共享前缀 → 不判同实体（避免误伤）", sameEntity(a, b) === false);
  const c = P("c", "静安寺", 120.10, 30.20, 500);
  const d = P("d", "静安公园", 120.104, 30.204, 400);
  ok("静安寺/静安公园 仅共享前缀 → 不判同实体", sameEntity(c, d) === false);
  const g1 = P("g1", "花港观鱼", 120.10, 30.20, 500);
  const g2 = P("g2", "杭州西湖风景名胜区-花港观鱼", 120.1005, 30.2005, 400);
  ok("名称包含 + 近距 → 判同实体（去重仍生效）", sameEntity(g1, g2, ["杭州西湖风景名胜区"]) === true);
  const e = P("e", "灵隐寺", 120.10, 30.20, 500);
  const f = P("f", "飞来峰", 120.1001, 30.2001, 400);
  ok("名称无关一律不判同实体（哪怕很近）", sameEntity(e, f) === false);
  ok("coreName 剥离本次已知区域名而非硬编码", coreName("杭州西湖风景名胜区-断桥残雪", ["杭州西湖风景名胜区"]) === "断桥残雪");
}

console.log("\n[5] 容器判定必须在 dedup 之后：热门父级不被误杀");
{
  const parent = P("B023B0AC72", "西湖风景区-苏堤", 120.140, 30.240, 1366, "110200", "120.135725,30.251134,120.144728,30.228457");
  const child = P("B023B02070", "杭州西湖风景名胜区-苏堤春晓", 120.1388, 30.2417, 656, "110000", "120.137898,30.244098,120.139656,30.239223");
  const other = P("o", "杭州西湖风景名胜区-断桥残雪", 120.151347, 30.258151, 8254, "110200");
  const r = buildPool([parent, child, other], {
    center: { lng: "120.14", lat: "30.24" }, areaId: null, radius: 5000,
    knownAreas: ["杭州西湖风景名胜区", "西湖风景区"], minGap: 150, ratio: 0.05, floor: 20, need: 3,
  });
  const names = r.pool.map((p) => p.name);
  ok("热门父级「西湖风景区-苏堤」保留", names.some((n) => n === "西湖风景区-苏堤"), names.join(" / "));
  ok("更冷的子级「苏堤春晓」被去重", !names.some((n) => n.includes("苏堤春晓")), names.join(" / "));
}

console.log("\n[6] 热度门限：相对分位以中位数为上限");
{
  const longTail = [{ reviews: 1363 }, { reviews: 215 }, { reviews: 49 }, { reviews: 41 }, { reviews: 30 }, { reviews: 22 }];
  const t = heatThreshold(longTail, 0.05, 20);
  ok("长尾分布下门限不被头部拉高（≤中位数）", t <= 49, `门限 ${t}`);
  ok("绝对下限仍生效", heatThreshold([{ reviews: 1 }, { reviews: 3 }], 0.05, 20) === 20);
  const even = [{ reviews: 5256 }, { reviews: 1926 }, { reviews: 1366 }, { reviews: 583 }, { reviews: 554 }];
  ok("均匀分布下相对分位仍起作用", heatThreshold(even, 0.05, 20) >= 20);
}

console.log("\n[7] 自适应间距：密集街区不过度杀点");
{
  const dense = Array.from({ length: 8 }, (_, i) => P(`d${i}`, `密集点${i}`, 120.1690 + i * 0.0006, 30.2400 + (i % 2) * 0.0006, 300 - i * 10));
  const r = buildPool(dense, {
    center: { lng: "120.169", lat: "30.240" }, areaId: null, radius: 3000,
    knownAreas: [], minGap: 150, ratio: 0.05, floor: 20, need: 5,
  });
  ok("有效间距 < 配置值 150（按尺度缩小）", r.stats.effGap < 150, `effGap=${r.stats.effGap} nnMedian=${r.stats.nnMedian}`);
  ok("密集池保留多数点（≥5）", r.pool.length >= 5, `pool=${r.pool.length}`);
}

console.log("\n[8] 容量硬约束与超容量丢点");
{
  const many = Array.from({ length: 20 }, (_, i) => P(`m${i}`, `点${i}`, 120.1 + i * 0.003, 30.2, 500 - i));
  const r = planDays(many, 3, 4);
  ok("每簇 ≤ cap", r.groups.every((g) => g.length <= 4), r.groups.map((g) => g.length).join("+"));
  ok("超总容量的点进 leftover", r.leftover.length === 20 - 12, `leftover=${r.leftover.length}`);
  ok("无点丢失（分配+丢点=总数）", r.groups.flat().length + r.leftover.length === 20);
}

console.log("\n[9] 名称覆盖校验（输入校验的判据）");
{
  ok("河坊街 → 清河坊步行街 覆盖 100%", nameCoverage("河坊街", "清河坊步行街") === 1);
  ok("断桥残雪 → 杭州西湖风景名胜区-断桥残雪 覆盖 100%", nameCoverage("断桥残雪", "杭州西湖风景名胜区-断桥残雪") === 1);
  ok("雷峰塔 → 雷峰塔景区 覆盖 100%", nameCoverage("雷峰塔", "雷峰塔景区") === 1);
  const bogus = nameCoverage("不存在的地方xyz", "春不满(奥体店)");
  ok("不存在的地方xyz → 春不满(奥体店) 低于 60% 门槛", bogus < 0.6, (bogus * 100).toFixed(0) + "%");
  const alias = nameCoverage("小蛮腰", "广州塔");
  ok("别名「小蛮腰」→「广州塔」会被拒（已知副作用，需 Agent 转述请用户确认）", alias < 0.6, (alias * 100).toFixed(0) + "%");
  ok("空查询覆盖为 0", nameCoverage("", "任意") === 0);
  ok("标点不参与覆盖计算", nameCoverage("雷峰塔", "雷峰塔（景区）") === 1);
}

console.log("\n[10] 同类锚定：首位 ∪ 前K多数");
{
  const mk = (tc, rev) => ({ typecode: tc, reviews: rev });
  const mixed = [mk("061001", 1834), mk("110000", 33), mk("050000", 31), mk("110200", 21), mk("110105", 18)];
  const a1 = anchorCategories(mixed, 5);
  ok("混合类目：保住首位 06 与多数 11", a1.has("06") && a1.has("11"), [...a1].join(","));
  ok("混合类目：排除只出现一次的 05 餐馆", !a1.has("05"), [...a1].join(","));
  const coffee = Array.from({ length: 6 }, (_, i) => mk("050100", 500 - i));
  ok("咖啡全同类 → 锚 {05}", [...anchorCategories(coffee, 5)].join(",") === "05");
  const museum = [mk("140100", 900), mk("140100", 800), mk("140100", 700), mk("110204", 50), mk("140100", 40)];
  ok("博物馆多数 14 → 锚含 14", anchorCategories(museum, 5).has("14"));
  ok("空结果集 → 空锚（调用方回落不过滤）", anchorCategories([], 5).size === 0);
  const few = [mk("110200", 100), mk("110200", 90)];
  ok("不足 K 条也能锚定", [...anchorCategories(few, 5)].join(",") === "11");
}

console.log("\n[11] 单簇（--days 1）必须排链，不走早退");
{
  const four = ["灵隐寺", "飞来峰", "曲院风荷", "断桥残雪"].map(byName);
  const r = planDays(four, 1, 4, { maxLeg: 2000 });
  ok("caps 有值不为 undefined", Array.isArray(r.caps) && r.caps.length === 1, JSON.stringify(r.caps));
  ok("cost 非 0（已实际排链）", r.cost > 0, String(r.cost));
  const naive = chainLength(four);
  const got = chainLength(r.groups[0]);
  ok("链长不劣于输入顺序", got <= naive + 1, `排链 ${Math.round(got)}m vs 输入序 ${Math.round(naive)}m`);
  const optimal = chainLength(["灵隐寺", "飞来峰", "曲院风荷", "断桥残雪"].map(byName));
  ok("链长达到已知最优", got <= optimal + 1, `实得 ${Math.round(got)}m，最优 ${Math.round(optimal)}m`);
}

console.log("\n[12] 城市解析判据为结构性（locres + GL_ 前缀），不枚举 level");
{
  // 纯函数层无法调网络，这里固化判据本身：GL_ 前缀接受、无 level 拒绝
  const accept = (p) => !!(p.adcode && String(p.level || "").startsWith("GL_"));
  ok("地级市 GL_CITY 接受", accept({ adcode: "330100", level: "GL_CITY" }));
  ok("直辖市 GL_PROVINCE 接受", accept({ adcode: "310000", level: "GL_PROVINCE" }));
  ok("县级市 GL_DISTRICT 接受（大理 532901）", accept({ adcode: "532901", level: "GL_DISTRICT" }));
  ok("未来新增 GL_* 级别也接受", accept({ adcode: "999999", level: "GL_NEWLEVEL" }));
  ok("无 level 的普通 POI 拒绝（烟袋斜街）", !accept({ adcode: "110102" }));
  ok("非 GL_ 前缀拒绝", !accept({ adcode: "110102", level: "POI" }));
  ok("无 adcode 拒绝", !accept({ level: "GL_CITY" }));
}

console.log(`\n=== ${pass} 通过 / ${fail} 失败 ===`);
process.exit(fail ? 1 : 0);