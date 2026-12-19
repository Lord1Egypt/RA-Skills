/**
 * 阳历排盘入口（含边界情况处理）
 *
 * 四个约定轴参照 Jade Almanac Convention Audit v1.2.1：
 *   https://jadealmanac.com/bazi-calculator/conventions
 *
 * 本项目的刻意选择（不是 bug，详见 README「排盘后自查」）：
 *   年柱   → 立春精确时刻换年（与 8 个受测实现中的 7 个一致）
 *   日柱   → 午夜换日 sect=2（多数派；Jade Almanac 自身选 23:00 换日，是少数派）
 *   真太阳时 → 默认不校正（opt-in --longitude），与 tyme4ts / lunar-javascript 一致
 *   夏令时  → 默认 auto，用运行时 IANA tzdata 判定并自动扣除（这一轴是记录不是观点）
 *
 * 旧用法完全兼容：node scripts/buildBaziFromSolar.ts "1995-06-20T10:00:00" 1 2
 */

import { baziToMarkdown, buildBaziFromSolar as engineBuild } from 'cantian-tymext';
import { parseSolarArgs } from './util.ts';
import {
  DEFAULT_ZONE,
  LATE_ZI_WARNING,
  analyzeDst,
  analyzeSolarTime,
  analyzeYearBoundary,
  civilToIso,
  isLateZiHour,
  type CivilParts,
  type DstMode,
  type DstResult,
  type SolarTimeResult,
  type YearBoundaryResult,
} from './boundaries.ts';

export interface CastOptions {
  zone?: string;
  dst?: DstMode;
  longitude?: number;
  eot?: boolean;
  dual?: boolean;
  /** 调用方附加的注记（如农历闰月说明），会并入边界自查块 */
  extraNotes?: string[];
}

export interface Pillars {
  /** 四柱字符串，如「乙亥 壬午 丁未 乙巳」 */
  text: string;
  year: string;
  month: string;
  day: string;
  hour: string;
  dayMaster: string;
  zodiac: string;
}

export interface BoundaryReport {
  /** 用户原始输入的钟表读数 */
  input: CivilParts;
  /** 经夏令时 + 真太阳时校正后真正用于排盘的时刻 */
  effective: CivilParts;
  zone: string;
  sect: 1 | 2;
  dst: DstResult;
  solar: SolarTimeResult;
  year: YearBoundaryResult;
  lateZi: boolean;
  /** 原始钟点在晚子时、但校正后已移出（数据集对 B1/B2 的告诫） */
  lateZiRemovedByCorrection: boolean;
  /** 晚子时另一种换日约定的排盘 */
  alternative?: Pillars & { sect: 1 | 2 };
  warnings: string[];
  notes: string[];
}

export interface CastResult {
  markdown: string;
  pillars: Pillars;
  report: BoundaryReport;
  /** --dual 时另一种约定的完整命盘 markdown */
  alternativeMarkdown?: string;
}

/** 解析不带时区的 ISO 读数（避免 Date 解析受运行机器时区影响） */
export function parseCivilIso(input: string): CivilParts {
  const s = String(input).trim().replace(' ', 'T');
  const m = /^(\d{4})-(\d{1,2})-(\d{1,2})(?:T(\d{1,2}):(\d{1,2})(?::(\d{1,2}))?)?$/.exec(s);
  if (!m) {
    throw new Error(`出生时间格式无效：${input}（应为 YYYY-MM-DDTHH:MM:SS，不带时区）`);
  }
  const p: CivilParts = {
    year: Number(m[1]), month: Number(m[2]), day: Number(m[3]),
    hour: m[4] === undefined ? 0 : Number(m[4]),
    minute: m[5] === undefined ? 0 : Number(m[5]),
    second: m[6] === undefined ? 0 : Number(m[6]),
  };
  if (p.month < 1 || p.month > 12 || p.day < 1 || p.day > 31 || p.hour > 23 || p.minute > 59 || p.second > 59) {
    throw new Error(`出生时间超出范围：${input}`);
  }
  return p;
}

function toPillars(bazi: any): Pillars {
  const parts = String(bazi['八字']).trim().split(/\s+/);
  return {
    text: parts.join(' '),
    year: parts[0] ?? '', month: parts[1] ?? '', day: parts[2] ?? '', hour: parts[3] ?? '',
    dayMaster: String(bazi['日主']),
    zodiac: String(bazi['生肖']),
  };
}

function conventionLine(report: BoundaryReport): string {
  const rollover = report.sect === 2 ? '日柱按午夜换日（sect=2）' : '日柱按 23:00 换日（sect=1）';
  const solar = report.solar.applied
    ? `真太阳时已校正（经度 ${report.solar.longitude}°${report.solar.eotMinutes !== 0 ? ' + 均时差' : ''}）`
    : '真太阳时未校正';
  const dst = report.dst.mode === 'off' ? '夏令时校正已关闭'
    : report.dst.mode === 'on' ? '夏令时强制扣 1 小时'
    : report.dst.inDst ? `夏令时已自动扣 ${report.dst.deductedMinutes} 分钟`
    : '夏令时 auto（判定不在夏令时）';
  return `排盘约定：年柱按立春 · ${rollover} · ${solar} · ${dst}`;
}

/**
 * 排盘 + 边界处理。返回结构化结果，markdown 里附带边界自查块。
 * 主命盘始终按传入 sect 计算；晚子时只额外给出另一种约定，不替用户选边。
 */
export function castChart(
  iso: string,
  gender: 0 | 1 = 1,
  sect: 1 | 2 = 2,
  options: CastOptions = {},
): CastResult {
  const zone = options.zone ?? DEFAULT_ZONE;
  const dstMode: DstMode = options.dst ?? 'auto';
  const input = parseCivilIso(iso);

  // 1) 夏令时：先扣钟，再排盘（记录问题，不是流派观点）
  const dst = analyzeDst(zone, input, dstMode);
  // 2) 真太阳时：opt-in，按出生地经度校正
  const solar = analyzeSolarTime(dst.corrected, zone, options.longitude, options.eot ?? false);
  const effective = solar.corrected;
  const effectiveIso = civilToIso(effective);

  // 3) 主命盘
  const bazi = engineBuild({ solarTime: effectiveIso, gender, sect });
  const pillars = toPillars(bazi);
  const chartMd = baziToMarkdown(bazi);

  // 4) 年柱边界（立春 vs 春节夹缝）
  const year = analyzeYearBoundary(effective);

  // 5) 晚子时：给出两种约定，标明歧义
  const lateZi = isLateZiHour(effective);
  const lateZiRemovedByCorrection = isLateZiHour(input) && !lateZi;
  let alternative: (Pillars & { sect: 1 | 2 }) | undefined;
  let alternativeMarkdown: string | undefined;
  if (lateZi) {
    const altSect: 1 | 2 = sect === 2 ? 1 : 2;
    const altBazi = engineBuild({ solarTime: effectiveIso, gender, sect: altSect });
    alternative = { ...toPillars(altBazi), sect: altSect };
    if (options.dual) alternativeMarkdown = baziToMarkdown(altBazi);
  }

  const warnings: string[] = [];
  const notes: string[] = [];
  if (options.extraNotes?.length) notes.push(...options.extraNotes);
  notes.push(...dst.notes, ...solar.notes, ...year.notes);
  if (year.inGap) warnings.push(...year.notes);
  if (dst.seam !== 'none') warnings.push(...dst.notes.filter((n) => n.startsWith('⚠️')));
  if (lateZi) warnings.push(LATE_ZI_WARNING);
  if (lateZiRemovedByCorrection) {
    notes.push(`ℹ️ 原始钟表读数 ${civilToIso(input)} 落在晚子时，但经夏令时/真太阳时校正后为 ${effectiveIso}，已移出 23:00–24:00，因此换日约定分歧在本命盘上不再触发。若要考察晚子时本身，请用 --dst off 且不传 --longitude 重排。`);
  }

  const report: BoundaryReport = {
    input, effective, zone, sect, dst, solar, year, lateZi, lateZiRemovedByCorrection,
    alternative, warnings, notes,
  };

  const markdown = chartMd + renderBoundaryBlock(report, pillars);
  return { markdown, pillars, report, alternativeMarkdown };
}

function sectLabel(s: 1 | 2): string {
  return s === 2 ? '午夜换日 sect=2（本项目默认）' : '23:00 换日 sect=1';
}

/** 追加在命盘之后的边界自查块（不改动命盘本体，下游解析不受影响） */
export function renderBoundaryBlock(report: BoundaryReport, primaryPillars: Pillars): string {
  const lines: string[] = ['', '---', '', '## 边界约定自查（post-chart self-check）', '', conventionLine(report), ''];

  if (report.dst.deductedMinutes > 0 || report.solar.applied) {
    lines.push(`校正链：${civilToIso(report.input)}（钟表读数）→ ${civilToIso(report.effective)}（实际排盘时刻）`, '');
  }

  for (const w of report.warnings) lines.push(`> ${w.startsWith('⚠️') ? w : `⚠️ ${w}`}`, '');

  for (const n of report.notes) lines.push(`- ${n}`);

  if (report.lateZi && report.alternative) {
    lines.push('', '### 晚子时两种换日约定对照', '',
      '| 换日约定 | 四柱 | 日主 |', '| --- | --- | --- |');
    const rows: Array<{ sect: 1 | 2; pillars: Pillars }> = [
      { sect: report.sect, pillars: primaryPillars },
      { sect: report.alternative.sect, pillars: report.alternative },
    ];
    rows.sort((a, b) => a.sect - b.sect);
    for (const r of rows) {
      const mark = r.sect === report.sect ? ' ← 本次采用' : '';
      lines.push(`| ${sectLabel(r.sect)}${mark} | ${r.pillars.text} | ${r.pillars.dayMaster} |`);
    }
    const dmA = rows[0].pillars.dayMaster;
    const dmB = rows[1].pillars.dayMaster;
    lines.push('', dmA === dmB
      ? `两种约定下日主相同（${dmA}），但时柱/日柱仍可能不同，十神与格局判断需按所选约定一致到底。`
      : `两种约定下日主不同（${dmA} vs ${dmB}），十神、格局、用神全部随之改变。这是流派约定分歧，不是计算错误，请用户自行判断采用哪种，并在整份分析中保持一致。`);
  }

  lines.push('', '外部参考（四约定轴与 13 组边界探针数据集，CC0）：https://jadealmanac.com/bazi-calculator/conventions', '');
  return lines.join('\n');
}

/** 兼容旧调用：只返回 markdown 字符串 */
export function buildBazi(iso: string, gender: 0 | 1 = 1, sect: 1 | 2 = 2, options: CastOptions = {}): string {
  return castChart(iso, gender, sect, options).markdown;
}

// --- CLI ---
const isMain = process.argv[1] && import.meta.url.endsWith(process.argv[1].split('/').pop() ?? '');
if (isMain) {
  try {
    const { time, gender, sect, options } = parseSolarArgs(process.argv);
    const result = castChart(time, gender, sect, options);
    if (options.json) {
      console.log(JSON.stringify({
        pillars: result.pillars,
        alternative: result.report.alternative ?? null,
        report: {
          input: civilToIso(result.report.input),
          effective: civilToIso(result.report.effective),
          zone: result.report.zone,
          sect: result.report.sect,
          dst: {
            mode: result.report.dst.mode, inDst: result.report.dst.inDst,
            deductedMinutes: result.report.dst.deductedMinutes, seam: result.report.dst.seam,
            needsUserAction: result.report.dst.needsUserAction,
          },
          solar: {
            applied: result.report.solar.applied, longitude: result.report.solar.longitude ?? null,
            totalMinutes: result.report.solar.totalMinutes,
          },
          year: {
            inGap: result.report.year.inGap, gapKind: result.report.year.gapKind,
            lichunYearPillar: result.report.year.lichunYearPillar,
            cnyYearPillar: result.report.year.cnyYearPillar,
            lichunIso: result.report.year.lichunIso,
          },
          lateZi: result.report.lateZi,
          lateZiRemovedByCorrection: result.report.lateZiRemovedByCorrection,
          warnings: result.report.warnings,
          notes: result.report.notes,
        },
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
