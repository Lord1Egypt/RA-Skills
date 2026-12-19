/**
 * 农历排盘入口（含闰月守卫 + 边界情况处理）
 *
 * 闰月说明（本项目既有约定，保留不变）：
 *   tyme4ts 用「负月号」表示闰月，如 -5 = 闰五月。这是库本身的约定，
 *   SKILL.md 第 7 节早已记载（LunarDay.fromYmd(1998, -5, 13)）。
 *   但 cantian-tymext 的 buildBaziFromLunar({lunarTime}) 走 new Date(string)，
 *   无法表达负月号 —— 所以「农历 CLI 不支持闰月」指的是字符串格式，不是底层库。
 *
 * 本入口的做法：自己解析负月号 → 用 LunarHour.fromYmdHms 转成阳历 →
 * 复用阳历入口 castChart 的同一条边界处理链（夏令时/真太阳时/立春/晚子时）。
 * 不新增任何闰月推算规则；闰月归属完全交给 tyme4ts 历法数据。
 *
 * 用法：
 *   node scripts/buildBaziFromLunar.ts "1998-05-13T10:30:00" 1 2     # 正五月
 *   node scripts/buildBaziFromLunar.ts "1998--5-13T10:30:00" 1 2     # 闰五月（负月号）
 *   node scripts/buildBaziFromLunar.ts "1998-05-13T10:30:00" 1 --leap # 等价于 -5
 */

import { LunarHour, LunarYear } from 'tyme4ts';
import { parseSolarArgs } from './util.ts';
import { castChart, type CastOptions, type CastResult } from './buildBaziFromSolar.ts';

export interface LunarParts {
  year: number;
  /** 负数 = 闰月（tyme4ts 约定） */
  month: number;
  day: number;
  hour: number;
  minute: number;
  second: number;
  isLeap: boolean;
}

/** 解析农历读数，支持负月号；不支持的写法直接报错，不静默猜 */
export function parseLunarIso(input: string, forceLeap = false): LunarParts {
  const s = String(input).trim().replace(' ', 'T');
  const m = /^(\d{4})-(-?\d{1,2})-(\d{1,2})(?:T(\d{1,2}):(\d{1,2})(?::(\d{1,2}))?)?$/.exec(s);
  if (!m) {
    throw new Error(`农历时间格式无效：${input}（应为 YYYY-MM-DDTHH:MM:SS，闰月用负月号如 1998--5-13）`);
  }
  let month = Number(m[2]);
  const day = Number(m[3]);
  if (forceLeap) {
    if (month < 0) throw new Error(`--leap 与负月号不能同时使用：${input}`);
    month = -month;
  }
  const abs = Math.abs(month);
  if (abs < 1 || abs > 12 || day < 1 || day > 30) {
    throw new Error(`农历日期超出范围：${input}（月 1-12，日 1-30）`);
  }
  const p: LunarParts = {
    year: Number(m[1]), month, day,
    hour: m[4] === undefined ? 0 : Number(m[4]),
    minute: m[5] === undefined ? 0 : Number(m[5]),
    second: m[6] === undefined ? 0 : Number(m[6]),
    isLeap: month < 0,
  };
  if (p.hour > 23 || p.minute > 59 || p.second > 59) throw new Error(`农历时刻超出范围：${input}`);
  return p;
}

export interface LeapCheck {
  /** 该农历年闰几月（0 = 无闰月） */
  leapMonth: number;
  notes: string[];
  /** 输入为正月但该年存在同号闰月 → 归属需用户确认 */
  ambiguous: boolean;
}

/**
 * 闰月守卫。只做「校验 + 如实提示」，不替用户决定归属，也不编造闰月规则。
 *  - 传了负月号但该年没有这个闰月 → 报错（历法上不存在）
 *  - 传了正月号但该年有同号闰月   → 提示歧义，让用户确认（避免静默排错盘）
 */
export function checkLeapMonth(p: LunarParts): LeapCheck {
  const leapMonth = LunarYear.fromYear(p.year).getLeapMonth();
  const abs = Math.abs(p.month);
  const notes: string[] = [];
  let ambiguous = false;

  if (p.isLeap) {
    if (leapMonth !== abs) {
      throw new Error(
        `农历 ${p.year} 年没有闰${abs}月（该年闰月为：${leapMonth === 0 ? '无' : '闰' + leapMonth + '月'}）。请核对出生日期，不要强行排盘。`,
      );
    }
    notes.push(`闰月已明确：输入为农历 ${p.year} 年闰${abs}月${p.day}日（负月号 ${p.month}），该年确有闰${abs}月，按 tyme4ts 历法数据转换，未使用任何自定义闰月规则。`);
  } else if (leapMonth === abs) {
    ambiguous = true;
    notes.push(`⚠️ 闰月歧义：农历 ${p.year} 年有闰${abs}月，你传的是正${abs}月（月号 ${p.month}）。两者阳历日期相差约一个月，日柱可能完全不同（例：1998 年正五月十三 = 阳历 6/7 乙酉日，闰五月十三 = 阳历 7/6 甲寅日）。若实际出生在闰${abs}月，请改用负月号 -${abs} 或加 --leap 重排。`);
  } else {
    notes.push(`农历 ${p.year} 年${leapMonth === 0 ? '无闰月' : '闰' + leapMonth + '月'}，本次输入${abs}月不涉及闰月歧义。`);
  }
  return { leapMonth, notes, ambiguous };
}

/** 农历 → 阳历（tyme4ts 历法数据，含闰月） */
export function lunarToSolarIso(p: LunarParts): string {
  const lh = LunarHour.fromYmdHms(p.year, p.month, p.day, p.hour, p.minute, p.second);
  const st = lh.getSolarTime();
  const z = (n: number) => String(n).padStart(2, '0');
  return `${st.getYear()}-${z(st.getMonth())}-${z(st.getDay())}T${z(st.getHour())}:${z(st.getMinute())}:${z(st.getSecond())}`;
}

export interface LunarCastResult extends CastResult {
  lunar: LunarParts;
  solarIso: string;
  leap: LeapCheck;
}

/** 农历排盘：转阳历后走与阳历入口完全相同的边界处理链 */
export function castChartFromLunar(
  input: string,
  gender: 0 | 1 = 1,
  sect: 1 | 2 = 2,
  options: CastOptions & { leap?: boolean } = {},
): LunarCastResult {
  const lunar = parseLunarIso(input, options.leap ?? false);
  const leap = checkLeapMonth(lunar);
  const solarIso = lunarToSolarIso(lunar);

  const extraNotes = [
    `农历输入：${lunar.year}年${lunar.isLeap ? '闰' : ''}${Math.abs(lunar.month)}月${lunar.day}日 ${String(lunar.hour).padStart(2, '0')}:${String(lunar.minute).padStart(2, '0')} → 阳历 ${solarIso}（tyme4ts 转换）。`,
    ...leap.notes,
    ...(options.extraNotes ?? []),
  ];

  const result = castChart(solarIso, gender, sect, { ...options, extraNotes });
  return { ...result, lunar, solarIso, leap };
}

// --- CLI ---
const isMain = process.argv[1] && import.meta.url.endsWith(process.argv[1].split('/').pop() ?? '');
if (isMain) {
  try {
    const argv = process.argv.slice(2);
    const leap = argv.includes('--leap');
    const { time, gender, sect, options } = parseSolarArgs(
      leap ? process.argv.filter((a) => a !== '--leap') : process.argv,
    );
    const result = castChartFromLunar(time, gender, sect, { ...options, leap });
    if (options.json) {
      console.log(JSON.stringify({
        lunar: result.lunar, solarIso: result.solarIso,
        leap: { leapMonth: result.leap.leapMonth, ambiguous: result.leap.ambiguous },
        pillars: result.pillars,
        alternative: result.report.alternative ?? null,
        report: result.report,
      }, null, 2));
    } else {
      console.log(result.markdown);
      if (options.dual && result.alternativeMarkdown) {
        console.log('\n---\n\n## 另一种换日约定的完整命盘（供对照，非本次采用）\n');
        console.log(result.alternativeMarkdown);
      }
    }
  } catch (err) {
    console.error((err as Error).message);
    process.exit(1);
  }
}
