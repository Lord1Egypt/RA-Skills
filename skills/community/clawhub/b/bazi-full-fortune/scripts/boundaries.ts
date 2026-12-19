/**
 * 边界情况处理 — 参照 Jade Almanac Convention Audit v1.2.1 的四个约定轴
 * https://jadealmanac.com/bazi-calculator/conventions
 *
 * 四个轴（数据集 axes）：
 *   1. year_boundary    年柱从立春还是春节起算
 *   2. day_rollover     日柱在 23:00 还是午夜换日（晚子时）
 *   3. true_solar_time  是否按出生地经度校正真太阳时
 *   4. daylight_saving  是否扣掉夏令时（这一轴是「记录」不是「观点」）
 *   附带 zi_hour_stem   23:00–24:00 的时干取当日还是次日日干
 *
 * 本模块只做「检测 + 校正 + 如实报告」，不替用户选定有争议的约定。
 * 闰月不在该数据集的四个轴内，本模块不涉及闰月规则（见 SKILL.md 第 7 节）。
 */

import { SolarTerm, LunarMonth, LunarYear, SolarDay } from 'tyme4ts';

export interface CivilParts {
  year: number;
  month: number;
  day: number;
  hour: number;
  minute: number;
  second: number;
}

export type DstMode = 'auto' | 'off' | 'on';
export type Seam = 'none' | 'ambiguous' | 'nonexistent';

/** 默认时区：本项目 CLI  historically 假定输入为北京时间（UTC+8）的钟表读数 */
export const DEFAULT_ZONE = 'Asia/Shanghai';

// ---------------------------------------------------------------------------
// 时区偏移：直接用运行时 IANA tzdata（Node Intl），不硬编码历史夏令时表。
// 这样中国 1986–1991 与欧美现行夏令时都能自动判断，且随 tzdata 更新。
// ---------------------------------------------------------------------------

/** 某 UTC 瞬间在指定 IANA 时区的偏移（分钟，东正西负） */
export function zoneOffsetMinutes(zone: string, utcMs: number): number {
  const dtf = new Intl.DateTimeFormat('en-US', { timeZone: zone, timeZoneName: 'longOffset' });
  const part = dtf.formatToParts(new Date(utcMs)).find((p) => p.type === 'timeZoneName');
  const raw = part ? part.value : 'GMT';
  if (raw === 'GMT' || raw === 'UTC') return 0;
  const m = /GMT([+-])(\d{1,2}):(\d{2})/.exec(raw);
  if (!m) throw new Error(`无法解析时区偏移：${zone} → ${raw}`);
  return (m[1] === '-' ? -1 : 1) * (Number(m[2]) * 60 + Number(m[3]));
}

/** 该时区当年的「标准时」偏移 = 1月/7月采样取较小者（夏令时只会把钟拨快） */
export function standardOffsetMinutes(zone: string, year: number): number {
  const jan = zoneOffsetMinutes(zone, Date.UTC(year, 0, 15, 12));
  const jul = zoneOffsetMinutes(zone, Date.UTC(year, 6, 15, 12));
  return Math.min(jan, jul);
}

/** 把 civil parts 当作「无时区的日历读数」压成毫秒，仅用于日历运算 */
function civilToMs(p: CivilParts): number {
  return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second);
}

function msToCivil(ms: number): CivilParts {
  const d = new Date(ms);
  return {
    year: d.getUTCFullYear(),
    month: d.getUTCMonth() + 1,
    day: d.getUTCDate(),
    hour: d.getUTCHours(),
    minute: d.getUTCMinutes(),
    second: d.getUTCSeconds(),
  };
}

/** civil parts 平移 deltaMinutes（可跨日/跨月/跨年），纯日历运算不受本机时区影响 */
export function shiftCivil(p: CivilParts, deltaMinutes: number): CivilParts {
  return msToCivil(civilToMs(p) + deltaMinutes * 60_000);
}

export function civilToIso(p: CivilParts): string {
  const z = (n: number, w = 2) => String(n).padStart(w, '0');
  return `${z(p.year, 4)}-${z(p.month)}-${z(p.day)}T${z(p.hour)}:${z(p.minute)}:${z(p.second)}`;
}

/**
 * 求「钟表读数」对应的真实 UTC 偏移，并识别夏令时接缝：
 *   ambiguous   该钟点走过两次（秋拨回，重复的一小时）
 *   nonexistent 该钟点从未存在（春拨快，跳过的一小时）
 * 接缝一律如实标记，不静默选一边（对齐 Jade Almanac 1.2.0 起的做法）。
 */
export function resolveWallClock(
  zone: string,
  p: CivilParts,
): { offsetMinutes: number; seam: Seam; utcMs: number } {
  const W = civilToMs(p);
  const DAY = 86_400_000;
  const oEarly = zoneOffsetMinutes(zone, W - DAY);
  const oLate = zoneOffsetMinutes(zone, W + DAY);

  const utcA = W - oEarly * 60_000;
  const utcB = W - oLate * 60_000;
  const validA = zoneOffsetMinutes(zone, utcA) === oEarly;
  const validB = zoneOffsetMinutes(zone, utcB) === oLate;

  if (validA && validB && utcA !== utcB) {
    // 两个瞬间都合法 → 重复钟点。取较早者（夏令时侧）作为主值，但标记歧义。
    const utcMs = Math.min(utcA, utcB);
    return { offsetMinutes: zoneOffsetMinutes(zone, utcMs), seam: 'ambiguous', utcMs };
  }
  if (!validA && !validB) {
    // 两个候选都不合法 → 钟点被跳过。用前一日偏移回推，标记不存在。
    const utcMs = W - oEarly * 60_000;
    return { offsetMinutes: oEarly, seam: 'nonexistent', utcMs };
  }
  const utcMs = validA ? utcA : utcB;
  return { offsetMinutes: zoneOffsetMinutes(zone, utcMs), seam: 'none', utcMs };
}

export interface DstResult {
  zone: string;
  mode: DstMode;
  /** 是否判定该钟表读数处于夏令时 */
  inDst: boolean;
  /** 实际扣掉的分钟数（0 = 未扣） */
  deductedMinutes: number;
  standardOffset: number;
  observedOffset: number;
  seam: Seam;
  /** 扣减后的 civil parts（未扣时等于输入） */
  corrected: CivilParts;
  /** 需要人类介入时为 true（无法自动判断 / 接缝） */
  needsUserAction: boolean;
  notes: string[];
}

/**
 * 夏令时处理。
 *   auto（默认）：能用 tzdata 判定就自动扣，并把扣减量如实打印；
 *   off         ：完全按钟表读数排盘（与 Jade Almanac 数据集的 bare-clock 口径一致，回归探针用这个）；
 *   on          ：强制扣 1 小时（用于已知夏令时但 tzdata 覆盖不到的地区/年份）。
 * 判定不了时不猜，明确提示用户手动扣。
 */
export function analyzeDst(zone: string, p: CivilParts, mode: DstMode = 'auto'): DstResult {
  const notes: string[] = [];
  const std = standardOffsetMinutes(zone, p.year);

  if (mode === 'off') {
    return {
      zone, mode, inDst: false, deductedMinutes: 0, standardOffset: std, observedOffset: std,
      seam: 'none', corrected: p, needsUserAction: false,
      notes: ['夏令时校正已显式关闭（--dst off）：按钟表读数原样排盘。若出生地当时实行夏令时，需自行扣掉 1 小时。'],
    };
  }

  if (mode === 'on') {
    notes.push('已按 --dst on 强制扣掉 1 小时（用户声明出生时处于夏令时）。');
    return {
      zone, mode, inDst: true, deductedMinutes: 60, standardOffset: std, observedOffset: std + 60,
      seam: 'none', corrected: shiftCivil(p, -60), needsUserAction: false, notes,
    };
  }

  // auto
  let wall: { offsetMinutes: number; seam: Seam; utcMs: number };
  try {
    wall = resolveWallClock(zone, p);
  } catch (err) {
    notes.push(`无法用时区 ${zone} 判定夏令时（${(err as Error).message}）。请自行确认出生时是否实行夏令时：是则手动扣掉 1 小时后再排盘，或传 --dst on。`);
    return {
      zone, mode, inDst: false, deductedMinutes: 0, standardOffset: std, observedOffset: std,
      seam: 'none', corrected: p, needsUserAction: true, notes,
    };
  }

  const delta = wall.offsetMinutes - std;
  const inDst = delta > 0;

  if (wall.seam === 'ambiguous') {
    notes.push(`⚠️ 夏令时接缝：${civilToIso(p)} 在 ${zone} 是「走过两次」的钟点（秋拨回重复的一小时）。已按较早瞬间（夏令时侧）处理，但真实归属需用户确认；如属拨回后的标准时，请传 --dst off 重排。`);
  } else if (wall.seam === 'nonexistent') {
    notes.push(`⚠️ 夏令时接缝：${civilToIso(p)} 在 ${zone} 是「从未存在」的钟点（春拨快跳过的一小时）。出生记录可能有误，已按前一日偏移回推，请向用户核实原始钟表时间。`);
  }

  if (inDst) {
    notes.push(`夏令时已自动扣除：${zone} 在 ${p.year} 年标准时为 UTC${formatOffset(std)}，该时刻实际为 UTC${formatOffset(wall.offsetMinutes)}，判定处于夏令时，已扣掉 ${delta} 分钟（${civilToIso(p)} → ${civilToIso(shiftCivil(p, -delta))}）。`);
  }

  return {
    zone, mode, inDst, deductedMinutes: inDst ? delta : 0,
    standardOffset: std, observedOffset: wall.offsetMinutes, seam: wall.seam,
    corrected: inDst ? shiftCivil(p, -delta) : p,
    needsUserAction: wall.seam !== 'none',
    notes,
  };
}

export function formatOffset(minutes: number): string {
  const sign = minutes < 0 ? '-' : '+';
  const a = Math.abs(minutes);
  return `${sign}${String(Math.floor(a / 60)).padStart(2, '0')}:${String(a % 60).padStart(2, '0')}`;
}

// ---------------------------------------------------------------------------
// 真太阳时（经度校正 + 可选均时差）
// ---------------------------------------------------------------------------

/**
 * 均时差（Equation of Time）近似式，NOAA 常用简化公式，精度约 ±30 秒。
 * 只作为 --eot 显式开启时的附加项，默认不启用，避免把近似值当精确值。
 */
export function equationOfTimeMinutes(p: CivilParts): number {
  const start = Date.UTC(p.year, 0, 1);
  const n = Math.floor((civilToMs(p) - start) / 86_400_000) + 1; // day of year
  const B = (2 * Math.PI * (n - 81)) / 364;
  return 9.87 * Math.sin(2 * B) - 7.53 * Math.cos(B) - 1.5 * Math.sin(B);
}

export interface SolarTimeResult {
  applied: boolean;
  longitude?: number;
  centralMeridian: number;
  longitudeMinutes: number;
  eotMinutes: number;
  totalMinutes: number;
  corrected: CivilParts;
  notes: string[];
}

/**
 * 真太阳时校正（opt-in）。
 * 未传经度 → 完全按钟表读数，行为与改造前一致（对齐 tyme4ts / lunar-javascript 的 Not offered）。
 * 传了经度 → 平太阳时校正 = (经度 − 时区中央经线) × 4 分钟；--eot 再叠加均时差。
 */
export function analyzeSolarTime(
  p: CivilParts,
  zone: string,
  longitude?: number,
  useEot = false,
): SolarTimeResult {
  const std = standardOffsetMinutes(zone, p.year);
  const centralMeridian = (std / 60) * 15;
  const notes: string[] = [];

  if (longitude === undefined || Number.isNaN(longitude)) {
    return {
      applied: false, centralMeridian, longitudeMinutes: 0, eotMinutes: 0, totalMinutes: 0,
      corrected: p,
      notes: ['未提供出生地经度：按钟表读数原样排盘，不做真太阳时校正。中国全境用 UTC+8，西部（如喀什 75.9°E）与北京时间可差近 3 小时，时柱可能因此不同；需要校正请传 --longitude。'],
    };
  }
  if (longitude < -180 || longitude > 180) {
    throw new Error(`经度超出范围：${longitude}（应为 -180 ~ 180，东经为正）`);
  }

  const longitudeMinutes = (longitude - centralMeridian) * 4;
  const eotMinutes = useEot ? equationOfTimeMinutes(p) : 0;
  const totalMinutes = longitudeMinutes + eotMinutes;
  // 校正到秒级，避免整分钟截断在时辰边界上造成假翻转
  const corrected = msToCivil(civilToMs(p) + Math.round(totalMinutes * 60_000));

  notes.push(`真太阳时校正已启用：出生地经度 ${longitude}°，${zone} 中央经线 ${centralMeridian}°，经度差校正 ${longitudeMinutes >= 0 ? '+' : ''}${longitudeMinutes.toFixed(1)} 分钟。`);
  if (useEot) {
    notes.push(`均时差（--eot，NOAA 近似式，精度约 ±30 秒）：${eotMinutes >= 0 ? '+' : ''}${eotMinutes.toFixed(2)} 分钟。`);
  } else {
    notes.push('未启用均时差（--eot）：本次为平太阳时校正，未含 ±16 分钟量级的均时差项。');
  }
  notes.push(`合计校正 ${totalMinutes >= 0 ? '+' : ''}${totalMinutes.toFixed(1)} 分钟：${civilToIso(p)} → ${civilToIso(corrected)}。`);

  return {
    applied: true, longitude, centralMeridian, longitudeMinutes, eotMinutes, totalMinutes,
    corrected, notes,
  };
}

// ---------------------------------------------------------------------------
// 年柱边界：立春 vs 春节
// ---------------------------------------------------------------------------

export interface YearBoundaryResult {
  /** 本项目采用：立春精确时刻换年 */
  convention: 'lichun';
  lichunIso: string;
  lichunText: string;
  springFestivalIso: string;
  /** 出生时刻落在「春节已过、立春未到」或「立春已过、春节未到」的夹缝 */
  inGap: boolean;
  gapKind: 'after-lichun-before-cny' | 'after-cny-before-lichun' | 'none';
  lichunYearPillar: string;
  cnyYearPillar: string;
  lichunZodiac: string;
  cnyZodiac: string;
  notes: string[];
}

function solarTimeToParts(st: { getYear(): number; getMonth(): number; getDay(): number; getHour(): number; getMinute(): number; getSecond(): number }): CivilParts {
  return { year: st.getYear(), month: st.getMonth(), day: st.getDay(), hour: st.getHour(), minute: st.getMinute(), second: st.getSecond() };
}

/** 立春精确时刻（tyme4ts SolarTerm index 3），与 NAOJ 暦要項核对一致 */
export function lichunInstant(year: number): CivilParts {
  return solarTimeToParts(SolarTerm.fromIndex(year, 3).getJulianDay().getSolarTime());
}

/** 春节（农历正月初一）对应阳历 */
export function springFestival(year: number): CivilParts {
  const fd = LunarMonth.fromYm(year, 1).getFirstDay().getSolarDay();
  return { year: fd.getYear(), month: fd.getMonth(), day: fd.getDay(), hour: 0, minute: 0, second: 0 };
}

/**
 * 检测出生时刻是否落在立春与春节之间的夹缝。
 * 本项目年柱一律按立春（与 8 个受测实现中的 7 个一致）；此处只如实报告另一种口径会给出什么，
 * 不改变默认排盘结果。
 */
export function analyzeYearBoundary(p: CivilParts): YearBoundaryResult {
  const lc = lichunInstant(p.year);
  const sf = springFestival(p.year);
  const W = civilToMs(p);
  const lcMs = civilToMs(lc);
  const sfMs = civilToMs(sf);

  const sd = SolarDay.fromYmd(p.year, p.month, p.day);
  const ld = sd.getLunarDay();
  const lunarYear = ld.getLunarMonth().getLunarYear();
  const cnyYearPillar = lunarYear.getSixtyCycle().toString();
  const cnyZodiac = lunarYear.getSixtyCycle().getEarthBranch().getZodiac().toString();

  // 立春口径的年柱：立春前归上一年（LunarYear.fromYear(Y) 的干支即 Y 年干支）
  const beforeLichun = W < lcMs;
  const lichunYear = beforeLichun ? p.year - 1 : p.year;
  const lichunSixty = LunarYear.fromYear(lichunYear).getSixtyCycle();
  const lichunYearPillar = lichunSixty.toString();
  const lichunZodiac = lichunSixty.getEarthBranch().getZodiac().toString();

  let gapKind: YearBoundaryResult['gapKind'] = 'none';
  if (lcMs < sfMs && W >= lcMs && W < sfMs) gapKind = 'after-lichun-before-cny';
  else if (sfMs < lcMs && W >= sfMs && W < lcMs) gapKind = 'after-cny-before-lichun';

  const notes: string[] = [];
  if (gapKind !== 'none') {
    const desc = gapKind === 'after-lichun-before-cny'
      ? `已过立春（${civilToIso(lc)}）但还没到春节（${civilToIso(sf)}）`
      : `已过春节（${civilToIso(sf)}）但还没到立春（${civilToIso(lc)}）`;
    notes.push(`⚠️ 年柱边界：出生时刻${desc}，落在立春与春节的夹缝里。本项目按立春换年 → 年柱 ${lichunYearPillar}（生肖${lichunZodiac}）；若按春节换年 → 年柱 ${cnyYearPillar}（生肖${cnyZodiac}）。两种口径都是历法选择而非错误，民俗生肖多按春节，子平八字一律按立春。`);
  }

  return {
    convention: 'lichun',
    lichunIso: civilToIso(lc), lichunText: `${lc.year}年${lc.month}月${lc.day}日 ${String(lc.hour).padStart(2, '0')}:${String(lc.minute).padStart(2, '0')}:${String(lc.second).padStart(2, '0')}`,
    springFestivalIso: civilToIso(sf),
    inGap: gapKind !== 'none', gapKind,
    lichunYearPillar, cnyYearPillar, lichunZodiac, cnyZodiac, notes,
  };
}

// ---------------------------------------------------------------------------
// 晚子时（23:00–24:00）
// ---------------------------------------------------------------------------

export interface LateZiResult {
  isLateZi: boolean;
  /** sect=2：日柱留当日，时柱按次日日干起子时（传统晚子时，本项目默认） */
  sect2Pillars?: string;
  sect2DayMaster?: string;
  /** sect=1：23:00 即换日，日柱进次日 */
  sect1Pillars?: string;
  sect1DayMaster?: string;
  notes: string[];
}

export function isLateZiHour(p: CivilParts): boolean {
  return p.hour === 23;
}

/** 晚子时提示文案（即使拿不到两种排盘也必须输出这句） */
export const LATE_ZI_WARNING =
  '⚠️ 此命盘落在晚子时边界（23:00–24:00），结果取决于换日约定：按午夜换日（本项目默认 sect=2）日柱留当日，按 23:00 换日（sect=1）日柱进次日，日主会因此不同。这是流派约定分歧，不是计算错误，请用户自行判断采用哪种。';
