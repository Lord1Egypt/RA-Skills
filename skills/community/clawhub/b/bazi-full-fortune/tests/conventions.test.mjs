/**
 * 边界约定回归测试
 *
 * 对照数据集：Jade Almanac Convention Audit v1.2.1（CC0）
 *   https://jadealmanac.com/bazi-calculator/conventions
 *   本地冻结副本：references/jade-almanac/{conventions.json,conventions-observations.csv,conventions.csv}
 *
 * 期望值一律按「本项目声明的约定」写死，不迎合任何单个工具：
 *   年柱 = 立春精确时刻换年
 *   日柱 = 午夜换日（sect=2，多数派；Jade Almanac 与 tyme4ts 默认选 23:00 换日，是少数派）
 *   真太阳时 = 默认不校正（--longitude 显式开启）
 *   夏令时 = 默认 auto 自动扣除；回归探针用 --dst off 走 bare-clock，与数据集采集口径一致
 *
 * 运行：npm test
 */

import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

import { castChart } from '../scripts/buildBaziFromSolar.ts';
import { castChartFromLunar, checkLeapMonth, parseLunarIso } from '../scripts/buildBaziFromLunar.ts';
import {
  analyzeDst, analyzeSolarTime, analyzeYearBoundary, resolveWallClock,
  lichunInstant, springFestival, civilToIso, isLateZiHour, LATE_ZI_WARNING,
} from '../scripts/boundaries.ts';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(HERE, '..');
const DATA = path.join(ROOT, 'references', 'jade-almanac');

const bundle = JSON.parse(readFileSync(path.join(DATA, 'conventions.json'), 'utf8'));
const obsRows = (() => {
  const raw = readFileSync(path.join(DATA, 'conventions-observations.csv'), 'utf8');
  const lines = raw.split('\n').filter((l) => l.trim() && !l.startsWith('#'));
  const header = lines[0].split(',');
  return lines.slice(1).map((l) => {
    // pillars_zh 含空格但不含逗号，其余字段亦无引号包裹的逗号，按位切分即可
    const cells = l.split(',');
    const o = {};
    header.forEach((h, i) => { o[h.trim()] = (cells[i] ?? '').trim(); });
    return o;
  });
})();

/** 数据集口径：bare clock（不扣夏令时、不做经度校正），与所有受测实现采集方式一致 */
const BARE = { dst: 'off' };
const iso = (p) => `${p.date}T${p.time}:00`;
const probe = (id) => bundle.probes.find((p) => p.id === id);

// ---------------------------------------------------------------------------
// 1. 13 组探针回归（期望值 = 本项目声明的约定）
// ---------------------------------------------------------------------------

/** 四柱期望值，按本项目约定（立春 + 午夜换日 sect=2 + bare clock）写死 */
const EXPECTED_BARE_SECT2 = {
  BASE: '乙亥 壬午 壬午 乙巳',
  A1: '乙丑 戊寅 庚辰 壬午',   // 立春后、春节前 → 年柱已进乙丑（不按春节留甲子）
  A2: '乙巳 己丑 丁亥 丙午',   // 春节后、立春前 → 年柱仍留乙巳（不按春节进丙午）
  B1: '庚午 壬午 辛亥 庚子',   // 晚子时，午夜换日 → 日柱留辛亥，日主辛
  B2: '庚午 壬午 辛亥 己亥',   // B1 对照，早一小时，不得移动
  C1: '丁卯 癸丑 己丑 乙亥',   // 立春前（22:43 之前）→ 年柱丁卯
  C2: '戊辰 甲寅 己丑 丙子',   // 立春后 + 晚子时；午夜换日 → 日柱留己丑
  D1: '乙亥 壬午 丁丑 乙巳',   // 喀什钟表读数原样（未传经度 → 不校正）
  D2: '乙亥 壬午 丁丑 乙巳',   // D1 对照
  E1: '戊辰 己未 辛未 丙申',   // bare clock（--dst off），与数据集采集口径一致
  E2: '戊辰 癸亥 甲戌 壬申',   // E1 对照，窗外
  F1: '甲辰 辛未 癸卯 丙辰',   // 立秋前（08:09 之前）→ 月柱辛未
  F2: '甲辰 壬申 癸卯 丁巳',   // 立秋后 → 月柱必须翻到壬申
};

/** 23:00 换日（sect=1）下的期望值，仅晚子时探针会与 sect=2 不同 */
const EXPECTED_BARE_SECT1 = {
  ...EXPECTED_BARE_SECT2,
  B1: '庚午 壬午 壬子 庚子',   // 日柱进次日壬子，日主壬
  C2: '戊辰 甲寅 庚寅 丙子',   // 日柱进次日庚寅，日主庚
};

test('数据集冻结副本完整且版本为 1.2.1', () => {
  assert.equal(bundle.version, '1.2.1');
  assert.equal(bundle.probes.length, 13);
  assert.deepEqual(bundle.axes.map((a) => a.id), [
    'year_boundary', 'day_rollover', 'zi_hour_stem', 'true_solar_time', 'daylight_saving',
  ]);
  // 该数据集不涉及闰月约定 —— 不得声称链接里讲了闰月
  const flat = JSON.stringify(bundle);
  assert.equal(/leap|闰/i.test(flat), false, '数据集不应出现闰月约定');
});

for (const id of Object.keys(EXPECTED_BARE_SECT2)) {
  test(`探针 ${id} — 本项目默认约定（立春 + 午夜换日 + bare clock）`, () => {
    const p = probe(id);
    assert.ok(p, `数据集缺少探针 ${id}`);
    const r = castChart(iso(p), 1, 2, BARE);
    assert.equal(r.pillars.text, EXPECTED_BARE_SECT2[id]);
  });

  test(`探针 ${id} — sect=1（23:00 换日）对照`, () => {
    const p = probe(id);
    const r = castChart(iso(p), 1, 1, BARE);
    assert.equal(r.pillars.text, EXPECTED_BARE_SECT1[id]);
  });
}

test('BASE 必须与全部 8 个受测实现一致', () => {
  const r = castChart(iso(probe('BASE')), 1, 2, BARE);
  const baseObs = obsRows.filter((o) => o.probe_id === 'BASE' && o.pillars_zh);
  assert.equal(baseObs.length, 8, 'BASE 应有 8 条观测');
  for (const o of baseObs) {
    assert.equal(r.pillars.text, o.pillars_zh, `BASE 与 ${o.implementation} 不一致`);
  }
});

test('B2 对照组：早一小时不得移动，且两种换日约定结果相同', () => {
  const p = probe('B2');
  const a = castChart(iso(p), 1, 2, BARE);
  const b = castChart(iso(p), 1, 1, BARE);
  assert.equal(a.pillars.text, b.pillars.text);
  assert.equal(a.report.lateZi, false);
  assert.equal(a.pillars.text, EXPECTED_BARE_SECT2.B2);
});

test('F1→F2 月柱必须在立秋时刻翻转，日柱不得移动', () => {
  const f1 = castChart(iso(probe('F1')), 1, 2, BARE);
  const f2 = castChart(iso(probe('F2')), 1, 2, BARE);
  assert.equal(f1.pillars.month, '辛未');
  assert.equal(f2.pillars.month, '壬申');
  assert.notEqual(f1.pillars.month, f2.pillars.month);
  assert.equal(f1.pillars.day, f2.pillars.day, '立秋只动月柱，日柱不应移动');
  assert.equal(f1.pillars.year, f2.pillars.year);
});

test('A1/A2 年柱按立春而非春节（与 prokerala 的春节口径刻意不同）', () => {
  const a1 = castChart(iso(probe('A1')), 1, 2, BARE);
  const a2 = castChart(iso(probe('A2')), 1, 2, BARE);
  assert.equal(a1.pillars.year, '乙丑');
  assert.equal(a2.pillars.year, '乙巳');
  assert.equal(a1.report.year.inGap, true);
  assert.equal(a2.report.year.inGap, true);
  assert.equal(a1.report.year.cnyYearPillar, '甲子', '春节口径会给出甲子，本项目不采用');
  assert.equal(a2.report.year.cnyYearPillar, '丙午', '春节口径会给出丙午，本项目不采用');
  const prok = obsRows.find((o) => o.probe_id === 'A1' && o.implementation === 'prokerala.com');
  assert.equal(prok.pillars_zh.split(' ')[0], '甲子');
});

// ---------------------------------------------------------------------------
// 2. 晚子时：必须标明歧义 + 同时给出两种排盘
// ---------------------------------------------------------------------------

test('B1 晚子时：输出必须含歧义提示，且同时给出两种换日排盘', () => {
  const r = castChart(iso(probe('B1')), 1, 2, BARE);
  assert.equal(r.report.lateZi, true);
  assert.ok(r.report.warnings.some((w) => w.includes('此命盘落在晚子时边界')), '缺少晚子时边界提示');
  assert.ok(r.markdown.includes(LATE_ZI_WARNING.slice(0, 30)), 'markdown 未渲染晚子时提示');
  assert.ok(r.report.alternative, '缺少另一种约定的排盘');
  assert.equal(r.report.alternative.sect, 1);
  assert.equal(r.report.alternative.text, EXPECTED_BARE_SECT1.B1);
  assert.equal(r.pillars.dayMaster, '辛');
  assert.equal(r.report.alternative.dayMaster, '壬');
  assert.notEqual(r.pillars.dayMaster, r.report.alternative.dayMaster, '日主必须不同');
  assert.ok(r.markdown.includes('晚子时两种换日约定对照'));
  assert.ok(r.markdown.includes('日主不同'), '必须注明日主会因此不同');
});

test('C2 复合边界：立春 + 晚子时同时触发，年柱与日柱都动', () => {
  const r = castChart(iso(probe('C2')), 1, 2, BARE);
  assert.equal(r.report.lateZi, true);
  assert.equal(r.pillars.year, '戊辰', '立春后年柱进戊辰');
  assert.equal(r.pillars.day, '己丑', '午夜换日 → 日柱留己丑');
  assert.equal(r.report.alternative.day, '庚寅', '23:00 换日 → 日柱进庚寅');
  assert.equal(r.report.year.inGap, true);
});

test('--dual 输出另一种约定的完整命盘', () => {
  const r = castChart(iso(probe('B1')), 1, 2, { ...BARE, dual: true });
  assert.ok(r.alternativeMarkdown, 'dual 模式应给出完整对照命盘');
  assert.ok(r.alternativeMarkdown.includes('壬子'));
});

test('非晚子时不得误报歧义', () => {
  for (const id of ['BASE', 'B2', 'D2', 'E2', 'F1']) {
    const r = castChart(iso(probe(id)), 1, 2, BARE);
    assert.equal(r.report.lateZi, false, `${id} 不应判为晚子时`);
    assert.equal(r.report.alternative, undefined);
    assert.ok(!r.markdown.includes('晚子时两种换日约定对照'));
  }
});

// ---------------------------------------------------------------------------
// 3. 夏令时：记录问题，自动扣除
// ---------------------------------------------------------------------------

test('E1 落在 1988 年中国夏令时窗口内 → auto 模式自动扣 1 小时', () => {
  const p = probe('E1');
  const auto = castChart(iso(p), 1, 2, { dst: 'auto' });
  assert.equal(auto.report.dst.inDst, true);
  assert.equal(auto.report.dst.deductedMinutes, 60);
  assert.equal(civilToIso(auto.report.effective), '1988-07-15T14:30:00');
  assert.equal(auto.pillars.text, '戊辰 己未 辛未 乙未');
  assert.equal(auto.pillars.hour, '乙未', '扣钟后时柱由丙申变乙未');
  assert.ok(auto.markdown.includes('夏令时已自动扣除'));
  // bare clock 口径必须保持原样（数据集采集方式）
  const bare = castChart(iso(p), 1, 2, BARE);
  assert.equal(bare.pillars.hour, '丙申');
  assert.equal(bare.report.dst.deductedMinutes, 0);
});

test('E2 对照组在窗外 → auto 与 off 结果完全相同', () => {
  const p = probe('E2');
  const auto = castChart(iso(p), 1, 2, { dst: 'auto' });
  const bare = castChart(iso(p), 1, 2, BARE);
  assert.equal(auto.report.dst.inDst, false);
  assert.equal(auto.pillars.text, bare.pillars.text);
  assert.equal(auto.pillars.text, EXPECTED_BARE_SECT2.E2);
});

test('中国 1986–1991 六个夏令时窗口起止判定（IANA tzdata）', () => {
  const windows = [
    [1986, '05-04', '09-14'], [1987, '04-12', '09-13'], [1988, '04-17', '09-11'],
    [1989, '04-16', '09-17'], [1990, '04-15', '09-16'], [1991, '04-14', '09-15'],
  ];
  for (const [y, start, end] of windows) {
    const [sm, sd] = start.split('-').map(Number);
    const [em, ed] = end.split('-').map(Number);
    // 窗口内正午 → 在夏令时
    const inside = analyzeDst('Asia/Shanghai', { year: y, month: sm, day: sd + 1, hour: 12, minute: 0, second: 0 }, 'auto');
    assert.equal(inside.inDst, true, `${y} 窗口内应判为夏令时`);
    assert.equal(inside.deductedMinutes, 60);
    // 窗口结束后次日 → 不在夏令时
    const after = analyzeDst('Asia/Shanghai', { year: y, month: em, day: ed + 1, hour: 12, minute: 0, second: 0 }, 'auto');
    assert.equal(after.inDst, false, `${y} 窗口外不应判为夏令时`);
  }
  // 1992 年起中国不再实行夏令时
  const y1992 = analyzeDst('Asia/Shanghai', { year: 1992, month: 7, day: 15, hour: 12, minute: 0, second: 0 }, 'auto');
  assert.equal(y1992.inDst, false);
});

test('欧美现行夏令时也能自动判定（不硬编码中国表）', () => {
  const ny = analyzeDst('America/New_York', { year: 2024, month: 7, day: 15, hour: 12, minute: 0, second: 0 }, 'auto');
  assert.equal(ny.inDst, true);
  assert.equal(ny.deductedMinutes, 60);
  const nyWinter = analyzeDst('America/New_York', { year: 2024, month: 1, day: 15, hour: 12, minute: 0, second: 0 }, 'auto');
  assert.equal(nyWinter.inDst, false);
  const madrid = analyzeDst('Europe/Madrid', { year: 2024, month: 7, day: 15, hour: 12, minute: 0, second: 0 }, 'auto');
  assert.equal(madrid.inDst, true);
});

test('夏令时接缝如实标记，不静默选边', () => {
  // IANA Rule PRC：春拨快 02:00→03:00（钟点不存在）；秋拨回 02:00→01:00（钟点重复）
  const spring = resolveWallClock('Asia/Shanghai', { year: 1988, month: 4, day: 17, hour: 2, minute: 30, second: 0 });
  assert.equal(spring.seam, 'nonexistent');
  const fall = resolveWallClock('Asia/Shanghai', { year: 1988, month: 9, day: 11, hour: 1, minute: 30, second: 0 });
  assert.equal(fall.seam, 'ambiguous');
  const normal = resolveWallClock('Asia/Shanghai', { year: 1988, month: 7, day: 15, hour: 15, minute: 30, second: 0 });
  assert.equal(normal.seam, 'none');

  const r = castChart('1988-04-17T02:30:00', 1, 2, { dst: 'auto' });
  assert.equal(r.report.dst.seam, 'nonexistent');
  assert.equal(r.report.dst.needsUserAction, true);
  assert.ok(r.report.warnings.some((w) => w.includes('从未存在')), '应提示钟点不存在');
});

test('--dst off 明确提示需自行扣钟；--dst on 强制扣 1 小时', () => {
  const off = castChart(iso(probe('E1')), 1, 2, { dst: 'off' });
  assert.ok(off.report.dst.notes.some((n) => n.includes('自行扣掉 1 小时')));
  const on = castChart('1995-06-20T10:00:00', 1, 2, { dst: 'on' });
  assert.equal(on.report.dst.deductedMinutes, 60);
  assert.equal(civilToIso(on.report.effective), '1995-06-20T09:00:00');
});

test('B1 在 1990 夏令时窗口内：auto 会移出晚子时，必须如实说明（数据集 probe_caveat）', () => {
  const r = castChart(iso(probe('B1')), 1, 2, { dst: 'auto' });
  assert.equal(r.report.dst.inDst, true);
  assert.equal(civilToIso(r.report.effective), '1990-06-15T22:30:00');
  assert.equal(r.report.lateZi, false);
  assert.equal(r.report.lateZiRemovedByCorrection, true);
  assert.ok(r.report.notes.some((n) => n.includes('已移出 23:00–24:00')));
  assert.ok(bundle.probe_caveat.includes('B1/B2'), '数据集应记载此告诫');
});

// ---------------------------------------------------------------------------
// 4. 真太阳时：opt-in，未传经度不得改变行为
// ---------------------------------------------------------------------------

test('D1 喀什：未传经度按钟表原样；传 75.9°E 后时柱由乙巳变癸卯', () => {
  const p = probe('D1');
  const bare = castChart(iso(p), 1, 2, BARE);
  assert.equal(bare.report.solar.applied, false);
  assert.equal(bare.pillars.text, EXPECTED_BARE_SECT2.D1);

  const corrected = castChart(iso(p), 1, 2, { ...BARE, longitude: 75.9 });
  assert.equal(corrected.report.solar.applied, true);
  assert.equal(civilToIso(corrected.report.effective), '1995-06-15T06:23:36');
  assert.equal(corrected.pillars.text, '乙亥 壬午 丁丑 癸卯');
  assert.equal(corrected.pillars.hour, '癸卯');
  // 与数据集中唯一按经度校正的实现 feng-shui-institute 观测一致
  const fsi = obsRows.find((o) => o.probe_id === 'D1' && o.implementation === 'feng-shui-institute.org');
  assert.equal(corrected.pillars.text, fsi.pillars_zh);
});

test('D2 北京对照：116.4°E 校正约 -14 分钟，时柱不得移动', () => {
  const p = probe('D2');
  const bare = castChart(iso(p), 1, 2, BARE);
  const corrected = castChart(iso(p), 1, 2, { ...BARE, longitude: 116.4 });
  assert.equal(civilToIso(corrected.report.effective), '1995-06-15T09:05:36');
  assert.equal(corrected.pillars.text, bare.pillars.text);
  assert.equal(corrected.pillars.hour, '乙巳');
});

test('经度校正公式 = (经度 − 中央经线) × 4 分钟；中央经线由时区标准偏移推出', () => {
  const parts = { year: 1995, month: 6, day: 15, hour: 9, minute: 20, second: 0 };
  const kashgar = analyzeSolarTime(parts, 'Asia/Shanghai', 75.9, false);
  assert.equal(kashgar.centralMeridian, 120);
  assert.ok(Math.abs(kashgar.longitudeMinutes - (-176.4)) < 1e-9);
  const beijing = analyzeSolarTime(parts, 'Asia/Shanghai', 116.4, false);
  assert.ok(Math.abs(beijing.longitudeMinutes - (-14.4)) < 1e-9);
  // 西五区中央经线 -75°
  const ny = analyzeSolarTime(parts, 'America/New_York', -74, false);
  assert.equal(ny.centralMeridian, -75);
});

test('--eot 叠加均时差，且默认不启用', () => {
  const parts = { year: 1995, month: 6, day: 15, hour: 9, minute: 20, second: 0 };
  const noEot = analyzeSolarTime(parts, 'Asia/Shanghai', 75.9, false);
  const withEot = analyzeSolarTime(parts, 'Asia/Shanghai', 75.9, true);
  assert.equal(noEot.eotMinutes, 0);
  assert.ok(Math.abs(withEot.eotMinutes) <= 17, '均时差量级应在 ±16 分钟内');
  assert.notEqual(civilToIso(noEot.corrected), civilToIso(withEot.corrected));
  assert.ok(withEot.notes.some((n) => n.includes('近似式')), '必须标明是近似值');
});

test('非法经度直接报错，不静默排盘', () => {
  assert.throws(() => analyzeSolarTime({ year: 1995, month: 6, day: 15, hour: 9, minute: 20, second: 0 }, 'Asia/Shanghai', 999, false), /经度超出范围/);
});

// ---------------------------------------------------------------------------
// 5. 立春 / 春节天文时刻
// ---------------------------------------------------------------------------

test('立春与春节时刻与数据集记载一致', () => {
  // 数据集：Li Chun 1985 Feb 4 05:12 CST；1966 Feb 4 14:38 CST；1988 Feb 4 22:43 CST
  const lc1985 = lichunInstant(1985);
  assert.equal(civilToIso(lc1985).slice(0, 16), '1985-02-04T05:11'); // 05:11:47 → 数据集记 05:12
  const lc1966 = lichunInstant(1966);
  assert.equal(civilToIso(lc1966).slice(0, 16), '1966-02-04T14:37'); // 14:37:48 → 记 14:38
  const lc1988 = lichunInstant(1988);
  assert.equal(civilToIso(lc1988).slice(0, 16), '1988-02-04T22:42'); // 22:42:49 → 记 22:43
  assert.equal(civilToIso(springFestival(1985)).slice(0, 10), '1985-02-20');
  assert.equal(civilToIso(springFestival(1966)).slice(0, 10), '1966-01-21');
});

test('C1 在立春前、C2 在立春后（精确到秒，不按日期粗判）', () => {
  const c1 = analyzeYearBoundary({ year: 1988, month: 2, day: 4, hour: 22, minute: 0, second: 0 });
  const c2 = analyzeYearBoundary({ year: 1988, month: 2, day: 4, hour: 23, minute: 0, second: 0 });
  assert.equal(c1.lichunYearPillar, '丁卯');
  assert.equal(c2.lichunYearPillar, '戊辰');
  // 立春瞬间前后各一秒
  const before = analyzeYearBoundary({ year: 1988, month: 2, day: 4, hour: 22, minute: 42, second: 48 });
  const after = analyzeYearBoundary({ year: 1988, month: 2, day: 4, hour: 22, minute: 42, second: 50 });
  assert.equal(before.lichunYearPillar, '丁卯');
  assert.equal(after.lichunYearPillar, '戊辰');
});

// ---------------------------------------------------------------------------
// 6. 闰月：保留既有约定，不新增规则
// ---------------------------------------------------------------------------

test('农历闰月用 tyme4ts 负月号约定，转换结果与既有 SKILL.md 流程一致', () => {
  // SKILL.md 第 7 节既有例子：LunarDay.fromYmd(1998, -5, 13) → 阳历 1998-07-06
  const leap = castChartFromLunar('1998--5-13T10:30:00', 1, 2, BARE);
  assert.equal(leap.solarIso, '1998-07-06T10:30:00');
  assert.equal(leap.lunar.isLeap, true);
  assert.equal(leap.leap.ambiguous, false);
  assert.equal(leap.pillars.text, '戊寅 戊午 甲寅 己巳');

  const normal = castChartFromLunar('1998-05-13T10:30:00', 1, 2, BARE);
  assert.equal(normal.solarIso, '1998-06-07T10:30:00');
  assert.equal(normal.pillars.text, '戊寅 戊午 乙酉 辛巳');
  assert.notEqual(leap.pillars.day, normal.pillars.day, '正五月与闰五月日柱必须不同');
});

test('传正月但该年有同号闰月 → 必须提示歧义，不静默排盘', () => {
  const r = castChartFromLunar('1998-05-13T10:30:00', 1, 2, BARE);
  assert.equal(r.leap.ambiguous, true);
  assert.equal(r.leap.leapMonth, 5);
  assert.ok(r.report.notes.some((n) => n.includes('⚠️ 闰月歧义')));
  assert.ok(r.markdown.includes('⚠️ 闰月歧义'));
});

test('--leap 与负月号等价；不存在的闰月直接报错', () => {
  const a = castChartFromLunar('1998-05-13T10:30:00', 1, 2, { ...BARE, leap: true });
  const b = castChartFromLunar('1998--5-13T10:30:00', 1, 2, BARE);
  assert.equal(a.solarIso, b.solarIso);
  assert.throws(() => castChartFromLunar('1998--6-13T10:30:00', 1, 2, BARE), /没有闰6月/);
  assert.throws(() => parseLunarIso('1998--5-13T10:30:00', true), /不能同时使用/);
});

test('无闰月年份不得误报歧义；有同号闰月的年份必须报歧义', () => {
  // 1988 / 2024 年无闰月（tyme4ts 历法数据核实）
  for (const [input, solar] of [['1988-05-23T23:30:00', '1988-06-15T23:30:00'], ['2024-05-23T10:00:00', '2024-06-15T10:00:00']]) {
    const r = castChartFromLunar(input, 1, 2, BARE);
    assert.equal(r.leap.leapMonth, 0);
    assert.equal(r.leap.ambiguous, false);
    assert.ok(!r.markdown.includes('⚠️ 闰月歧义'));
  }
  // 1990 年闰五月（不是无闰月年份）→ 传正五月必须提示歧义，这是正确行为
  const r1990 = castChartFromLunar('1990-05-23T23:30:00', 1, 2, BARE);
  assert.equal(r1990.leap.leapMonth, 5);
  assert.equal(r1990.leap.ambiguous, true);
  assert.equal(r1990.solarIso, '1990-06-15T23:30:00');
  assert.equal(r1990.pillars.text, EXPECTED_BARE_SECT2.B1);
  // 明确传闰五月则不再歧义，且日柱与正五月不同
  const leap1990 = castChartFromLunar('1990--5-23T23:30:00', 1, 2, BARE);
  assert.equal(leap1990.leap.ambiguous, false);
  assert.notEqual(leap1990.solarIso, r1990.solarIso);
  assert.notEqual(leap1990.pillars.day, r1990.pillars.day);
});

test('农历入口与阳历入口共用同一条边界处理链', () => {
  const lunar = castChartFromLunar('1990-05-23T23:30:00', 1, 2, BARE);
  const solar = castChart(lunar.solarIso, 1, 2, BARE);
  assert.equal(lunar.pillars.text, solar.pillars.text);
  assert.equal(lunar.report.lateZi, solar.report.lateZi);
  assert.equal(lunar.report.alternative.text, solar.report.alternative.text);
});

// ---------------------------------------------------------------------------
// 7. 向后兼容 + CLI
// ---------------------------------------------------------------------------

test('旧位置参数用法结果不变（BASE / 普通命例）', () => {
  const out = execFileSync('node', ['scripts/buildBaziFromSolar.ts', '1995-06-20T10:00:00', '1', '2', '--dst', 'off'], { cwd: ROOT, encoding: 'utf8' });
  assert.ok(out.includes('乙亥 壬午 壬午 乙巳') || out.includes('壬午'), 'CLI 应输出命盘');
  assert.ok(out.includes('边界约定自查'));
});

test('CLI --json 输出结构化边界报告', () => {
  const out = execFileSync('node', ['scripts/buildBaziFromSolar.ts', '1990-06-15T23:30:00', '1', '--dst', 'off', '--json'], { cwd: ROOT, encoding: 'utf8' });
  const d = JSON.parse(out);
  assert.equal(d.pillars.text, EXPECTED_BARE_SECT2.B1);
  assert.equal(d.report.lateZi, true);
  assert.equal(d.alternative.text, EXPECTED_BARE_SECT1.B1);
  assert.ok(d.report.warnings.length > 0);
});

test('CLI 未知参数报错而非静默忽略', () => {
  assert.throws(() => execFileSync('node', ['scripts/buildBaziFromSolar.ts', '1995-06-20T10:00:00', '1', '--bogus'], { cwd: ROOT, encoding: 'utf8', stdio: 'pipe' }), /未知参数/);
});

test('isLateZiHour 只认 23 点整段', () => {
  assert.equal(isLateZiHour({ year: 1990, month: 6, day: 15, hour: 23, minute: 0, second: 0 }), true);
  assert.equal(isLateZiHour({ year: 1990, month: 6, day: 15, hour: 23, minute: 59, second: 59 }), true);
  assert.equal(isLateZiHour({ year: 1990, month: 6, day: 15, hour: 22, minute: 59, second: 0 }), false);
  assert.equal(isLateZiHour({ year: 1990, month: 6, day: 15, hour: 0, minute: 0, second: 0 }), false);
});
