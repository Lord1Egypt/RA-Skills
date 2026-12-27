/**
 * Native TypeScript v0.2 local AI-tic scanner & Fact-Lock v2 auditor for @maliangwriter/deai-mcp.
 * Loads canonical rules from ./rules.json (synced byte-for-byte with profiles/rules.json) and
 * mirrors scripts/scan_ai_tics.py + scripts/fact_diff.py with full schema & behavioral parity.
 */

import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';

export type ScanMode = 'auto' | 'fiction' | 'article' | 'academic' | 'marketing' | 'tech';
export type ResolvedMode = Exclude<ScanMode, 'auto'>;
export type ModelProfileKey = 'auto' | 'deepseek' | 'gemini' | 'claude' | 'gpt';
export type ScanLang = 'auto' | 'zh' | 'en' | 'ja' | 'ko';
export type ResolvedLang = Exclude<ScanLang, 'auto'>;

interface RulesBundle {
  schema_version: string;
  modes: Record<
    ResolvedMode,
    { label_zh: string; label_en: string; fact_anchors: string[]; api_recommended_zh: boolean }
  >;
  zh_article_phrases: Record<string, [string, number, string]>;
  en_article_phrases: Record<string, [string, number, string]>;
  zh_academic_phrases: Record<string, [string, number, string]>;
  en_academic_phrases: Record<string, [string, number, string]>;
  zh_marketing_phrases: Record<string, [string, number, string]>;
  en_marketing_phrases: Record<string, [string, number, string]>;
  zh_tech_phrases: Record<string, [string, number, string]>;
  en_tech_phrases: Record<string, [string, number, string]>;
  ja_article_phrases: Record<string, [string, number, string]>;
  ko_article_phrases: Record<string, [string, number, string]>;
  zh_fiction_detail_pool: Record<string, string[]>;
  zh_fiction_detail_labels: Record<string, string>;
  en_fiction_slop_pool: string[];
  structural_patterns: Array<{
    id: string;
    category: string;
    label: string;
    pattern: string;
    weight: number;
    lang: string;
    modes: string[];
    tip: string;
  }>;
  reader_fatigue_patterns: Array<[string, string, string]>;
  model_profiles: Record<
    Exclude<ModelProfileKey, 'auto'>,
    {
      display: string;
      zh_fiction_markers: string[];
      zh_article_markers: string[];
      en_markers: string[];
      signature_desc_zh: string;
      signature_desc_en: string;
      rewrite_focus_zh: string;
      rewrite_focus_en: string;
    }
  >;
  zh_ngram_stopwords: string[];
  en_ngram_stopwords: string[];
}

const RULES: RulesBundle = JSON.parse(
  fs.readFileSync(new URL('./rules.json', import.meta.url), 'utf8'),
);

const VALID_MODES = new Set<ResolvedMode>(['fiction', 'article', 'academic', 'marketing', 'tech']);
const ZH_STOP = new Set(RULES.zh_ngram_stopwords);
const EN_STOP = new Set(RULES.en_ngram_stopwords);

const ZH_CHAR_RE = /[\u4e00-\u9fff]/g;
const JA_KANA_RE = /[\u3040-\u309f\u30a0-\u30ff]/g;
const KO_HANGUL_RE = /[\uac00-\ud7af]/g;
const EN_WORD_RE = /[A-Za-z][A-Za-z'-]{1,}/g;

const ZH_DIALOGUE_RE = /“[^”\n]{1,400}”|「[^」\n]{1,400}」|『[^』\n]{1,400}』/g;
const EN_DIALOGUE_RE = /"[^"\n]{2,400}"/g;
const FENCED_CODE_RE = /```[\s\S]*?```/gm;
const INLINE_CODE_RE = /`[^`\n]{1,160}`/g;
const LATEX_BLOCK_RE = /\$\$[\s\S]*?\$\$/g;
const LATEX_INLINE_RE = /(?<!\$)\$(?!\s)[^$\n]{1,120}(?<!\s)\$(?!\$)/g;
const ACADEMIC_CITE_RE =
  /\[\d+(?:\s*[-,–]\s*\d+)*\]|\([A-Z][A-Za-z-]+(?:\s+(?:et\s+al\.|&\s+[A-Z][A-Za-z-]+))?,\s*(?:19|20)\d{2}[a-z]?\)|(?:doi:\s*|https?:\/\/doi\.org\/)10\.\d{4,9}\/[^\s,;)]+/gi;
const ACADEMIC_HEADING_RE =
  /(?:^|\n)\s*(?:#{1,3}\s*)?(?:摘要|引言|绪论|文献综述|研究方法|实验结果|讨论与结论|参考文献|Abstract|Introduction|Methodology|Related Work|Experimental Results|References)\b/i;
const TECH_SIGNAL_RE =
  /(?:--[a-z][a-z0-9-]{2,}|\/api\/v\d+\/[A-Za-z0-9_/{}-]+|\b(?:npm|npx|pip|python3|curl|docker|kubectl|git)\s+[a-z0-9_-]+)/g;
const MARKETING_PRICE_RE =
  /(?:[¥$€£]\s*\d+(?:[.,]\d+)?|满\s*\d+\s*减\s*\d+|\d+(?:\.\d+)?\s*折|\d+%\s*OFF\b|\d+(?:\.\d+)?\s*元(?:\/[月年次]|起)?)/gi;
const MARKETING_CTA_RE =
  /(?:限时|立减|立即领取|点击下方|扫码|免费试用|首发福利|闭眼冲|种草|强烈推荐|买一送一|limited[- ]time|buy now|sign up today|claim your|free trial|#[^\s#]{2,20}#)/gi;
const URL_RE = /https?:\/\/[^\s<>"')\]）】，。]+/g;

const DASH_RE = /——|—|--/g;
const ZH_FOUR_CHAR_RE = /[\u4e00-\u9fff]{4}[，、][\u4e00-\u9fff]{4}[，、][\u4e00-\u9fff]{4}/g;
const ZH_TRIAD_PREFIX_RE =
  /(?:既[^，。！？\n]{2,16}[，,]\s*又[^，。！？\n]{2,16}[，,]\s*(?:还|更|也)|不仅[^，。！？\n]{2,18}[，,]\s*(?:而且|更|还)[^，。！？\n]{2,18}[，,]\s*(?:更|还|甚至)|有的[^，。！？\n]{2,14}[，,]\s*有的[^，。！？\n]{2,14}[，,]\s*有的|没有[^，。！？\n]{2,12}[，,]\s*没有[^，。！？\n]{2,12}[，,]\s*(?:只有|也没有)|或是[^，。！？\n]{2,14}[，,]\s*或是[^，。！？\n]{2,14}[，,]\s*或是)/g;
const EN_RULE3_RE = /\b[a-z]{3,16},\s+[a-z]{3,16},\s+and\s+[a-z]{3,16}\b/gi;
const ZH_SUBJECT_VERB_RE = /[说问道笑看听转抬走站坐伸握冷皱的被把给向对一不也却正微]/;
const ZH_ROLE_SUFFIXES = [
  '姑娘', '公子', '小姐', '先生', '大人', '皇帝', '皇后', '王爷', '将军', '掌柜',
  '师父', '师兄', '师姐', '师弟', '夫人', '老爷', '老祖', '少爷', '太后', '太子',
  '公主', '首辅', '世子',
];

const SKIP_DIRS = new Set(['.git', 'node_modules', '__pycache__', 'dist', 'build', '.venv', 'venv', '.next']);
const TEXT_EXTS = new Set(['.md', '.txt', '.markdown', '.rst', '.tex']);

function isCjk(lang: ResolvedLang): boolean {
  return lang === 'zh' || lang === 'ja' || lang === 'ko';
}

export function nonWsLen(text: string): number {
  return text.replace(/\s+/g, '').length;
}

function countUnits(text: string, lang: ResolvedLang): number {
  return isCjk(lang) ? nonWsLen(text) : (text.match(EN_WORD_RE) || []).length;
}

function countOccurrences(haystack: string, needle: string): number {
  if (!needle) return 0;
  let count = 0;
  let pos = 0;
  while ((pos = haystack.indexOf(needle, pos)) !== -1) {
    count += 1;
    pos += needle.length;
  }
  return count;
}

function countWordRegex(haystack: string, phrase: string): number {
  const escaped = phrase.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  return (haystack.match(new RegExp(`\\b${escaped}\\b`, 'gi')) || []).length;
}

export function detectLanguage(text: string): ResolvedLang {
  const prose = text.replace(FENCED_CODE_RE, ' ').replace(URL_RE, ' ');
  const zhCnt = (prose.match(ZH_CHAR_RE) || []).length;
  const jaKana = (prose.match(JA_KANA_RE) || []).length;
  const koHangul = (prose.match(KO_HANGUL_RE) || []).length;
  const enCnt = (prose.match(EN_WORD_RE) || []).length;

  if (jaKana >= 5 && jaKana / Math.max(1, jaKana + zhCnt + enCnt) >= 0.08) return 'ja';
  if (koHangul >= 8 && koHangul >= zhCnt) return 'ko';
  if (zhCnt >= 20 && zhCnt >= enCnt * 1.5) return 'zh';
  if (enCnt >= 15 && zhCnt < enCnt * 0.4) return 'en';
  if (zhCnt > enCnt) return 'zh';
  return enCnt > 0 ? 'en' : 'zh';
}

function stripDialogue(text: string, lang: ResolvedLang): { narration: string; ratio: number } {
  const total = Math.max(1, nonWsLen(text));
  const re = isCjk(lang) ? ZH_DIALOGUE_RE : EN_DIALOGUE_RE;
  const matches = text.match(re) || [];
  const dChars = matches.reduce((s, m) => s + nonWsLen(m), 0);
  return { narration: text.replace(re, ' '), ratio: Math.round(Math.min(1, dChars / total) * 1000) / 1000 };
}

function maskNonProse(text: string, mode: ResolvedMode): string {
  let out = text.replace(URL_RE, ' ');
  if (mode === 'tech') {
    out = out.replace(FENCED_CODE_RE, ' ').replace(INLINE_CODE_RE, ' ');
  } else if (mode === 'academic') {
    out = out.replace(LATEX_BLOCK_RE, ' ').replace(LATEX_INLINE_RE, ' ').replace(ACADEMIC_CITE_RE, ' ');
  } else if (mode === 'article' || mode === 'marketing') {
    out = out.replace(FENCED_CODE_RE, ' ');
  }
  return out;
}

export function detectMode(text: string, lang: ResolvedLang, requested: ScanMode): { mode: ResolvedMode; ratio: number } {
  const { ratio } = stripDialogue(text, lang);
  if (requested !== 'auto' && VALID_MODES.has(requested)) {
    return { mode: requested, ratio };
  }

  const fencedCnt = (text.match(FENCED_CODE_RE) || []).length;
  const inlineCodeCnt = (text.match(INLINE_CODE_RE) || []).length;
  const techSigCnt = (text.match(TECH_SIGNAL_RE) || []).length;
  if (fencedCnt >= 1 || inlineCodeCnt >= 3 || (inlineCodeCnt >= 1 && techSigCnt >= 2) || techSigCnt >= 3) {
    return { mode: 'tech', ratio };
  }

  const citeCnt = (text.match(ACADEMIC_CITE_RE) || []).length;
  const mathCnt = (text.match(LATEX_BLOCK_RE) || []).length + (text.match(LATEX_INLINE_RE) || []).length;
  const hasAcadHead = ACADEMIC_HEADING_RE.test(text);
  if (citeCnt >= 2 || mathCnt >= 2 || (hasAcadHead && (citeCnt >= 1 || mathCnt >= 1))) {
    return { mode: 'academic', ratio };
  }

  const priceCnt = (text.match(MARKETING_PRICE_RE) || []).length;
  const ctaCnt = (text.match(MARKETING_CTA_RE) || []).length;
  if ((priceCnt >= 1 && ctaCnt >= 1) || ctaCnt >= 2 || priceCnt >= 3) {
    return { mode: 'marketing', ratio };
  }

  if (ratio >= 0.12) return { mode: 'fiction', ratio };
  if (lang === 'zh') {
    const hasHeadings = /(?:^|\n)\s*(?:#{1,3}\s|[一二三四五六七八九十]、|\d+\.\s)/.test(text);
    const articleHits = Object.keys(RULES.zh_article_phrases).filter((p) => text.includes(p)).length;
    if (hasHeadings || articleHits >= 2) return { mode: 'article', ratio };
    const hasSpeechTag = /[”」』]\s*[\u4e00-\u9fff]{0,6}[说问道答笑叹喊喃低]/.test(text);
    if (ratio >= 0.05 || hasSpeechTag || (text.match(ZH_DIALOGUE_RE) || []).length >= 2) {
      return { mode: 'fiction', ratio };
    }
    const pronounDensity = (text.match(/[他她]/g) || []).length / Math.max(1, nonWsLen(text));
    if (pronounDensity >= 0.008) return { mode: 'fiction', ratio };
    let detailCnt = 0;
    for (const terms of Object.values(RULES.zh_fiction_detail_pool)) {
      for (const t of terms) detailCnt += countOccurrences(text, t);
    }
    if (detailCnt >= 3 && articleHits === 0) return { mode: 'fiction', ratio };
  } else if (lang === 'en') {
    const hasMdHeadings = /(?:^|\n)\s*#{1,3}\s/.test(text);
    const articleHits = Object.keys(RULES.en_article_phrases).filter((p) => countWordRegex(text, p) > 0).length;
    if (hasMdHeadings || articleHits >= 2) return { mode: 'article', ratio };
    if (ratio >= 0.05 || (text.match(EN_DIALOGUE_RE) || []).length >= 2) return { mode: 'fiction', ratio };
  } else if (isCjk(lang) && ratio >= 0.1) {
    return { mode: 'fiction', ratio };
  }
  return { mode: 'article', ratio };
}

function getPhraseTable(lang: ResolvedLang, mode: ResolvedMode): Record<string, [string, number, string]> {
  if (lang === 'ja') return RULES.ja_article_phrases;
  if (lang === 'ko') return RULES.ko_article_phrases;
  const key = `${lang}_${mode}_phrases` as keyof RulesBundle;
  return (RULES[key] as Record<string, [string, number, string]>) || {};
}

function countZhParallelism(text: string): number {
  let count = (text.match(ZH_FOUR_CHAR_RE) || []).length + (text.match(ZH_TRIAD_PREFIX_RE) || []).length;
  for (const sent of text.split(/[。！？…\n]+/)) {
    const clauses = sent
      .split(/[，、；,;]+/)
      .map((c) => c.replace(/[^\u4e00-\u9fff]/g, ''))
      .filter(Boolean);
    for (let i = 0; i + 2 < clauses.length; ) {
      const [c0, c1, c2] = [clauses[i], clauses[i + 1], clauses[i + 2]];
      const minL = Math.min(c0.length, c1.length, c2.length);
      const maxL = Math.max(c0.length, c1.length, c2.length);
      if (minL >= 5 && maxL <= 14 && maxL - minL <= 1) {
        const sameHead =
          (c0[0] === c1[0] && c1[0] === c2[0]) ||
          (c0.slice(0, 2) === c1.slice(0, 2) && c1.slice(0, 2) === c2.slice(0, 2));
        const sameTail = c0[c0.length - 1] === c1[c1.length - 1] && c1[c1.length - 1] === c2[c2.length - 1];
        if (sameHead || sameTail) {
          count += 1;
          i += 3;
          continue;
        }
      }
      i += 1;
    }
  }
  return count;
}

interface SegmentBlock {
  text: string;
  start_line: number;
  end_line: number;
  is_code_block: boolean;
}

function splitIntoSegmentsWithLines(text: string, lang: ResolvedLang, mode: ResolvedMode): SegmentBlock[] {
  const lines = text.split('\n');
  const blocks: SegmentBlock[] = [];
  let inFence = false;
  let curLines: string[] = [];
  let curStart = 1;

  const flush = (endLine: number, isCode = false) => {
    const raw = curLines.join('\n').trim();
    if (raw) blocks.push({ text: raw, start_line: curStart, end_line: endLine, is_code_block: isCode });
    curLines = [];
  };

  for (let idx = 1; idx <= lines.length; idx++) {
    const line = lines[idx - 1];
    const stripped = line.trim();
    if (stripped.startsWith('```')) {
      if (!inFence) {
        if (curLines.length) flush(idx - 1, false);
        inFence = true;
        curStart = idx;
        curLines = [line];
      } else {
        curLines.push(line);
        flush(idx, true);
        inFence = false;
      }
      continue;
    }
    if (inFence) {
      curLines.push(line);
      continue;
    }
    if (!stripped) {
      if (curLines.length) flush(idx - 1, false);
      continue;
    }
    if (!curLines.length) curStart = idx;
    curLines.push(line);
  }
  if (curLines.length) flush(lines.length, inFence);

  const expanded: SegmentBlock[] = [];
  for (const b of blocks) {
    if (b.is_code_block) {
      expanded.push(b);
      continue;
    }
    const sublines = b.text.split('\n');
    if (sublines.length > 1 && mode === 'fiction') {
      sublines.forEach((sl, offset) => {
        if (sl.trim()) {
          expanded.push({
            text: sl.trim(),
            start_line: b.start_line + offset,
            end_line: b.start_line + offset,
            is_code_block: false,
          });
        }
      });
    } else {
      expanded.push(b);
    }
  }

  const maxUnits = isCjk(lang) ? 600 : 300;
  const targetUnits = isCjk(lang) ? 280 : 140;
  const segments: SegmentBlock[] = [];
  for (const seg of expanded) {
    if (seg.is_code_block || countUnits(seg.text, lang) <= maxUnits) {
      segments.push(seg);
      continue;
    }
    const pieces = isCjk(lang)
      ? seg.text.split(/(?<=[。！？…”」])/).filter((s) => s.trim())
      : seg.text.split(/(?<=[.!?])\s+/).filter((s) => s.trim());
    let buf: string[] = [];
    let bufUnits = 0;
    for (const piece of pieces) {
      const u = countUnits(piece, lang);
      if (buf.length && bufUnits + u > targetUnits) {
        segments.push({
          text: buf.join(isCjk(lang) ? '' : ' ').trim(),
          start_line: seg.start_line,
          end_line: seg.end_line,
          is_code_block: false,
        });
        buf = [piece];
        bufUnits = u;
      } else {
        buf.push(piece);
        bufUnits += u;
      }
    }
    if (buf.length) {
      segments.push({
        text: buf.join(isCjk(lang) ? '' : ' ').trim(),
        start_line: seg.start_line,
        end_line: seg.end_line,
        is_code_block: false,
      });
    }
  }
  return segments;
}

function isLikelyZhEntity(term: string, text: string, count: number): boolean {
  if (count <= 0) return false;
  if (ZH_ROLE_SUFFIXES.some((sfx) => term.endsWith(sfx))) return true;
  let subjHits = 0;
  let pos = 0;
  while ((pos = text.indexOf(term, pos)) !== -1) {
    const prevCh = pos > 0 ? text[pos - 1] : '\n';
    const nextCh = pos + term.length < text.length ? text[pos + term.length] : '\n';
    if ('\n。！？，、；：“”「」 '.includes(prevCh) && ZH_SUBJECT_VERB_RE.test(nextCh)) {
      subjHits += 1;
    } else if ('\n。！？“”「」'.includes(prevCh)) {
      subjHits += 1;
    } else if ('说问道笑的'.includes(nextCh)) {
      subjHits += 1;
    }
    pos += term.length;
  }
  return subjHits / count >= 0.3;
}

function isNonProseBlock(seg: SegmentBlock, mode: ResolvedMode): boolean {
  if (seg.is_code_block) return true;
  const p = seg.text.trim();
  if (!p) return true;
  if (/^(?:#{1,6}\s|[-*_]{3,}$|!\[.*\]\(.*\)$)/.test(p) && !p.includes('\n')) return true;
  if (p.startsWith('|') && p.endsWith('|') && p.slice(1, -1).includes('|')) return true;
  if (mode === 'academic' && /^\[\d+\]\s+[A-Z\u4e00-\u9fff]/.test(p) && p.length < 260) return true;
  return false;
}

function computeRhythm(text: string, lang: ResolvedLang) {
  const parts = isCjk(lang)
    ? text.split(/[。！？…]+/).map((s) => s.trim()).filter((s) => nonWsLen(s) >= 2)
    : text.split(/[.!?]+(?:\s+|$)/).map((s) => s.trim()).filter((s) => (s.match(EN_WORD_RE) || []).length >= 2);
  if (!parts.length) return { count: 0, mean: 0, std: 0, cv: null as number | null, uniform_run: 0, same_starter_run: 0 };
  const lens = parts.map((s) => countUnits(s, lang));
  const mean = lens.reduce((a, b) => a + b, 0) / lens.length;
  const std = Math.sqrt(lens.reduce((a, x) => a + (x - mean) ** 2, 0) / lens.length);
  const cv = mean > 0 ? Math.round((std / mean) * 1000) / 1000 : null;

  let uniformRun = 0;
  let cur = 0;
  for (const x of lens) {
    if (mean >= (isCjk(lang) ? 10 : 8) && x >= mean * 0.75 && x <= mean * 1.25) {
      cur += 1;
      uniformRun = Math.max(uniformRun, cur);
    } else {
      cur = 0;
    }
  }
  const starters = parts.map((s) => {
    const c = s.replace(/^[“"「『（(\s]+/, '');
    if (isCjk(lang)) return c.slice(0, 1);
    const m = c.match(/^[A-Za-z][A-Za-z'-]{1,}/);
    return m ? m[0].toLowerCase() : '';
  });
  let sameRun = 1;
  let curRun = 1;
  for (let i = 1; i < starters.length; i++) {
    if (starters[i] && starters[i] === starters[i - 1]) {
      curRun += 1;
      sameRun = Math.max(sameRun, curRun);
    } else {
      curRun = 1;
    }
  }
  if (starters.length < 3) sameRun = 0;
  return {
    count: parts.length,
    mean: Math.round(mean * 10) / 10,
    std: Math.round(std * 10) / 10,
    cv,
    uniform_run: uniformRun,
    same_starter_run: sameRun >= 3 ? sameRun : 0,
  };
}

function extractSpikes(text: string, lang: ResolvedLang, proseParas: string[]) {
  const spikes: Array<{ term: string; count: number; per_1k: number; paragraphs: number[] }> = [];
  if (lang === 'zh') {
    const { narration } = stripDialogue(text, 'zh');
    const totalChars = Math.max(1, nonWsLen(narration));
    if (totalChars < 220) return [];
    const c2 = new Map<string, number>();
    const c3 = new Map<string, number>();
    for (const span of narration.match(/[\u4e00-\u9fff]{2,}/g) || []) {
      for (let i = 0; i < span.length - 1; i++) {
        const g2 = span.slice(i, i + 2);
        if (g2[0] !== g2[1] && !ZH_STOP.has(g2)) c2.set(g2, (c2.get(g2) || 0) + 1);
      }
      for (let i = 0; i < span.length - 2; i++) {
        const g3 = span.slice(i, i + 3);
        if (!ZH_STOP.has(g3)) c3.set(g3, (c3.get(g3) || 0) + 1);
      }
    }
    const minCnt = totalChars >= 600 ? 4 : 3;
    const raw: Array<[string, number, number]> = [];
    const top3 = [...c3.entries()].sort((a, b) => b[1] - a[1]).slice(0, 40);
    const top2 = [...c2.entries()].sort((a, b) => b[1] - a[1]).slice(0, 60);
    for (const [term, cnt] of [...top3, ...top2]) {
      if (cnt < minCnt) continue;
      const p1k = cnt / (totalChars / 1000);
      if (p1k < 3.0) continue;
      if (/[的了在是着地得和与把被让给向从到上中下这那他她它我你]/.test(term)) continue;
      if (isLikelyZhEntity(term, narration, cnt)) continue;
      raw.push([term, cnt, Math.round(p1k * 100) / 100]);
    }
    raw.sort((a, b) => b[1] - a[1] || b[0].length - a[0].length);
    const chosen: Array<[string, number, number]> = [];
    for (const [term, cnt, p1k] of raw) {
      if (chosen.some(([prev]) => term.includes(prev) || prev.includes(term))) continue;
      const paraHits = proseParas
        .map((p, idx) => (p.includes(term) ? idx + 1 : -1))
        .filter((i) => i > 0);
      if (paraHits.length >= 2 || cnt >= 4) {
        chosen.push([term, cnt, p1k]);
        spikes.push({ term, count: cnt, per_1k: p1k, paragraphs: paraHits.slice(0, 8) });
      }
      if (chosen.length >= 8) break;
    }
  } else if (lang === 'en') {
    const { narration } = stripDialogue(text, 'en');
    const words = (narration.match(EN_WORD_RE) || []).map((w) => w.toLowerCase()).filter((w) => w.length >= 4);
    if (words.length < 120) return [];
    const counts = new Map<string, number>();
    for (const w of words) {
      if (!EN_STOP.has(w)) counts.set(w, (counts.get(w) || 0) + 1);
    }
    const minCnt = words.length >= 300 ? 4 : 3;
    for (const [term, cnt] of [...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 20)) {
      if (cnt < minCnt) break;
      const p1k = cnt / (words.length / 1000);
      if (p1k < 5.0) continue;
      const paraHits = proseParas
        .map((p, idx) => (countWordRegex(p, term) > 0 ? idx + 1 : -1))
        .filter((i) => i > 0);
      spikes.push({ term, count: cnt, per_1k: Math.round(p1k * 100) / 100, paragraphs: paraHits.slice(0, 8) });
      if (spikes.length >= 8) break;
    }
  }
  return spikes;
}

function computeConfidence(evidenceUnits: number, lang: ResolvedLang) {
  if (isCjk(lang)) {
    const score = Math.round(Math.min(1, evidenceUnits / 600) * 100) / 100;
    if (evidenceUnits >= 600) return { confidence: 'high', confidence_score: score, short_text_note: null as string | null };
    if (evidenceUnits >= 220) return { confidence: 'medium', confidence_score: score, short_text_note: null as string | null };
    return {
      confidence: 'low',
      confidence_score: score,
      short_text_note: `样本较短（仅 ${evidenceUnits} 字有效正文），建议结合具体命中项判断或提供 ≥300 字上下文。`,
    };
  }
  const score = Math.round(Math.min(1, evidenceUnits / 300) * 100) / 100;
  if (evidenceUnits >= 300) return { confidence: 'high', confidence_score: score, short_text_note: null as string | null };
  if (evidenceUnits >= 100) return { confidence: 'medium', confidence_score: score, short_text_note: null as string | null };
  return {
    confidence: 'low',
    confidence_score: score,
    short_text_note: `Short snippet (${evidenceUnits} prose words); rely on specific phrase hits or provide >=150 words for stable scoring.`,
  };
}

export function scanAiTics(
  text: string,
  opts: { mode?: ScanMode; model?: ModelProfileKey; lang?: ScanLang; topK?: number; filePath?: string } = {},
) {
  const cleaned = text.replace(/\r\n?/g, '\n').trim();
  if (!cleaned) return { error: 'empty_input', message: 'Input text is empty.' };

  const lang: ResolvedLang =
    opts.lang && opts.lang !== 'auto' ? opts.lang : detectLanguage(cleaned);
  const { mode, ratio: dialogueRatio } = detectMode(cleaned, lang, opts.mode || 'auto');
  const segments = splitIntoSegmentsWithLines(cleaned, lang, mode);
  const proseAll = maskNonProse(cleaned, mode);
  const totalChars = nonWsLen(cleaned);
  const totalWords = (cleaned.match(EN_WORD_RE) || []).length;
  const evidenceUnits = countUnits(proseAll, lang);
  const conf = computeConfidence(evidenceUnits, lang);

  const shrink1k = Math.max(0.35, evidenceUnits / 1000);
  const raw1k = Math.max(0.1, evidenceUnits / 1000);
  const totalDashes = mode === 'tech' ? 0 : (proseAll.match(DASH_RE) || []).length;
  const dashPer1k = Math.round((totalDashes / raw1k) * 100) / 100;
  const dashShrunk1k = totalDashes / shrink1k;
  const totalParallel =
    lang === 'zh' ? countZhParallelism(proseAll) : lang === 'en' ? (proseAll.match(EN_RULE3_RE) || []).length : 0;
  const parallelPer1k = Math.round((totalParallel / raw1k) * 100) / 100;
  const parallelShrunk1k = totalParallel / shrink1k;

  let detailTotal = 0;
  const detailByCat: Record<string, number> = {};
  const detailCounts = new Map<string, number>();
  let narrCharsAll = Math.max(1, nonWsLen(proseAll));
  if (lang === 'zh') {
    const { narration } = stripDialogue(proseAll, 'zh');
    narrCharsAll = Math.max(1, nonWsLen(narration));
    for (const [cat, terms] of Object.entries(RULES.zh_fiction_detail_pool)) {
      let catSum = 0;
      for (const t of terms) {
        const c = countOccurrences(narration, t);
        if (c > 0) {
          catSum += c;
          detailCounts.set(t, (detailCounts.get(t) || 0) + c);
        }
      }
      if (catSum > 0) {
        detailByCat[cat] = catSum;
        detailTotal += catSum;
      }
    }
  }
  const detailPer1k = lang === 'zh' ? Math.round((detailTotal / Math.max(0.1, totalChars / 1000)) * 100) / 100 : 0;
  const detailNarrPer1k = lang === 'zh' ? Math.round((detailTotal / Math.max(0.1, narrCharsAll / 1000)) * 100) / 100 : 0;

  const proseParas = segments.filter((s) => !s.is_code_block).map((s) => s.text);
  const spikes = extractSpikes(proseAll, lang, proseParas);
  const spikeTerms = spikes.map((s) => s.term);

  // Style pattern profiles
  const uScale = Math.max(0.3, evidenceUnits / 1000);
  const profScores: Record<string, any> = {};
  for (const [k, prof] of Object.entries(RULES.model_profiles)) {
    let rawScore = 0;
    const hits: Array<{ term: string; count: number }> = [];
    if (lang === 'zh') {
      const mainList = mode === 'fiction' ? prof.zh_fiction_markers : prof.zh_article_markers;
      const altList = mode === 'fiction' ? prof.zh_article_markers : prof.zh_fiction_markers;
      for (const m of mainList) {
        const c = countOccurrences(proseAll, m);
        if (c > 0) {
          hits.push({ term: m, count: c });
          rawScore += c * 1.4;
        }
      }
      for (const m of altList) {
        const c = countOccurrences(proseAll, m);
        if (c > 0) {
          hits.push({ term: m, count: c });
          rawScore += c * 0.5;
        }
      }
    } else if (lang === 'en') {
      for (const m of prof.en_markers) {
        const c = countWordRegex(proseAll, m);
        if (c > 0) {
          hits.push({ term: m, count: c });
          rawScore += c * 1.6;
        }
      }
    }
    if (k === 'claude' && mode !== 'tech') {
      const dashThresh = lang === 'zh' && mode === 'fiction' ? 4.5 : 3.0;
      if (dashShrunk1k >= dashThresh) {
        rawScore += Math.min(4.5, (dashShrunk1k - (dashThresh - 1)) * 0.8);
        hits.push({ term: '破折号高频(—/——)', count: Math.round(dashShrunk1k * 10) / 10 });
      }
    }
    if (k === 'gpt' && mode !== 'tech') {
      const parThresh = lang === 'zh' && mode === 'fiction' ? 4.5 : 1.8;
      if (parallelShrunk1k >= parThresh) {
        rawScore += Math.min(4.0, (parallelShrunk1k - (parThresh - 1)) * 0.9);
        hits.push({ term: '三连排比/对称结构', count: Math.round(parallelShrunk1k * 10) / 10 });
      }
    }
    profScores[k] = {
      display: prof.display,
      score: Math.round((rawScore / uScale) * 100) / 100,
      hit_count: hits.length,
      hits: hits.sort((a, b) => b.count - a.count).slice(0, 6),
      signature: lang === 'zh' ? prof.signature_desc_zh : prof.signature_desc_en,
      rewrite_focus: lang === 'zh' ? prof.rewrite_focus_zh : prof.rewrite_focus_en,
    };
  }
  const rankedModels = Object.entries(profScores).sort((a, b) => b[1].score - a[1].score || b[1].hit_count - a[1].hit_count);
  const minHits = uScale >= 0.4 ? 2 : 1;
  const inferredModel = rankedModels[0][1].score >= 2.0 && rankedModels[0][1].hit_count >= minHits ? rankedModels[0][0] : 'neutral';
  const reqModel = opts.model || 'auto';
  const activeModel = reqModel !== 'auto' ? reqModel : inferredModel;
  const styleProfileInfo = {
    requested: reqModel,
    inferred: inferredModel,
    active: activeModel,
    profiles: profScores,
    ranking: rankedModels.filter(([, v]) => v.score > 0).map(([k]) => k),
  };

  const rhythmSrc = mode === 'fiction' ? stripDialogue(proseAll, lang).narration : proseAll;
  const globalRhythm = computeRhythm(rhythmSrc, lang);

  // Per-paragraph scoring
  const paraResults = segments.map((seg, i) => {
    const para = seg.text;
    const excerpt = para.trim().replace(/\n/g, ' ');
    const shortExcerpt = excerpt.length > 84 ? `${excerpt.slice(0, 81)}...` : excerpt;
    if (isNonProseBlock(seg, mode)) {
      return {
        index: i + 1,
        start_line: seg.start_line,
        end_line: seg.end_line,
        chars: nonWsLen(para),
        words: (para.match(EN_WORD_RE) || []).length,
        dialogue_ratio: 0,
        pure_dialogue: false,
        skipped_non_prose: true,
        score: 0,
        level: 'low',
        reasons: [] as string[],
        hits: [] as any[],
        model_hits: [] as string[],
        reader_fatigue: [] as string[],
        rhythm: { count: 0, mean: 0, std: 0, cv: null, uniform_run: 0, same_starter_run: 0 },
        excerpt: shortExcerpt,
      };
    }

    const prose = maskNonProse(para, mode);
    const chars = nonWsLen(prose);
    const words = (prose.match(EN_WORD_RE) || []).length;
    const units = isCjk(lang) ? chars : words;
    const { narration, ratio: dRatio } = mode === 'fiction' ? stripDialogue(prose, lang) : { narration: prose, ratio: 0 };
    const narrUnits = isCjk(lang) ? nonWsLen(narration) : (narration.match(EN_WORD_RE) || []).length;
    const pureDialogue = mode === 'fiction' && (dRatio >= 0.7 || (dRatio >= 0.45 && narrUnits <= (isCjk(lang) ? 10 : 4)));

    const reasons: string[] = [];
    const hits: Array<{ term: string; category: string; count: number; tip: string }> = [];
    let lexicalPts = 0;
    let structurePts = 0;
    let rhythmPts = 0;

    if (mode !== 'fiction') {
      const table = getPhraseTable(lang, mode);
      for (const [phrase, [cat, w, tip]] of Object.entries(table)) {
        const cnt = isCjk(lang) ? countOccurrences(prose, phrase) : countWordRegex(prose, phrase);
        if (cnt > 0) {
          lexicalPts += w * cnt;
          hits.push({ term: phrase, category: cat, count: cnt, tip });
        }
      }
      if (lexicalPts > 0) reasons.push(`套话/模板表达命中：${hits.slice(0, 4).map((h) => h.term).join('、')}`);
    } else {
      if (lang === 'zh' && !pureDialogue) {
        let dt = 0;
        const cats = new Set<string>();
        const found: Array<[string, string, number]> = [];
        for (const [cat, terms] of Object.entries(RULES.zh_fiction_detail_pool)) {
          for (const t of terms) {
            const c = countOccurrences(narration, t);
            if (c > 0) {
              dt += c;
              cats.add(cat);
              found.push([cat, t, c]);
            }
          }
        }
        const p1k = chars >= 30 ? dt / Math.max(0.06, nonWsLen(narration) / 1000) : 0;
        if (dt >= 2 && (cats.size >= 2 || p1k >= 10)) {
          lexicalPts += Math.min(13, dt * 2.4 + cats.size * 1.4);
          reasons.push(
            `具体细节腔聚集（${dt}处 / ${(Math.round(p1k * 10) / 10).toFixed(1)}每千字）：${found
              .slice(0, 4)
              .map(([, t, c]) => (c > 1 ? `${t}×${c}` : t))
              .join('、')}`,
          );
          for (const [cat, t, c] of found) {
            hits.push({ term: t, category: cat, count: c, tip: `减少${RULES.zh_fiction_detail_labels[cat]}密度` });
          }
        }
      }
      if (lang === 'zh') {
        for (const phrase of ['值得注意的是', '总而言之', '综上所述', '不仅如此', '未来可期', '希望这能帮到你']) {
          const c = countOccurrences(prose, phrase);
          if (c > 0) {
            lexicalPts += 3.0 * c;
            hits.push({ term: phrase, category: 'article_leak', count: c, tip: '删掉小说里的论文/公文腔' });
            reasons.push(`小说混入公文套话：${phrase}`);
          }
        }
      } else if (lang === 'en') {
        for (const phrase of ['delve', 'testament to', 'tapestry', 'beacon of', 'pivotal moment', 'it is worth noting']) {
          const c = countWordRegex(prose, phrase);
          if (c > 0) {
            lexicalPts += 2.6 * c;
            hits.push({ term: phrase, category: 'ai_vocab', count: c, tip: 'Replace stock LLM vocabulary with concrete imagery' });
            reasons.push(`Stock LLM phrasing: ${phrase}`);
          }
        }
        if (!pureDialogue) {
          const slopHits = RULES.en_fiction_slop_pool.filter((m) => countWordRegex(narration, m) > 0);
          if (slopHits.length >= 2) {
            lexicalPts += Math.min(10, slopHits.length * 2.2);
            reasons.push(`Stacked stock fiction cues: ${slopHits.slice(0, 4).join(', ')}`);
            for (const m of slopHits) {
              hits.push({ term: m, category: 'en_fiction_slop', count: countWordRegex(narration, m), tip: 'Replace repeated genre autopilot cues' });
            }
          }
        }
      }
    }

    for (const r of RULES.structural_patterns) {
      if ((r.lang !== lang && r.lang !== 'both') || !r.modes.includes(mode)) continue;
      const found = prose.match(new RegExp(r.pattern, 'gi')) || [];
      if (found.length) {
        structurePts += r.weight * found.length;
        hits.push({ term: r.label, category: r.category, count: found.length, tip: r.tip });
        reasons.push(`${r.label}（${found.length}处）`);
      }
    }

    if (lang === 'zh') {
      const pCnt = countZhParallelism(prose);
      if (pCnt > 0) {
        structurePts += Math.min(5, pCnt * 2.2);
        reasons.push(`三连排比/四字对称链（${pCnt}处）`);
      }
    } else if (lang === 'en') {
      const pCnt = (prose.match(EN_RULE3_RE) || []).length;
      if (pCnt > 0) {
        structurePts += Math.min(5, pCnt * 2.0);
        reasons.push(`Rule-of-three list pattern (${pCnt})`);
      }
    }

    if (mode !== 'tech') {
      const dashes = (prose.match(DASH_RE) || []).length;
      if (dashes >= 2 && units >= 40) {
        structurePts += Math.min(4, dashes * 1.1);
        reasons.push(`高频破折号插入（${dashes}处）`);
      }
    }

    const rhythm = computeRhythm(mode === 'fiction' && !pureDialogue ? narration : prose, lang);
    if (!pureDialogue && rhythm.count >= 3 && mode !== 'tech') {
      if (rhythm.cv !== null && rhythm.cv < 0.25 && rhythm.mean >= (isCjk(lang) ? 12 : 10)) {
        rhythmPts += 3.5;
        reasons.push(`句长节奏过于均一（CV=${rhythm.cv}, 均长${rhythm.mean}）`);
      }
      if (rhythm.uniform_run >= 4) {
        rhythmPts += 2.5;
        reasons.push(`连续 ${rhythm.uniform_run} 句长度高度齐整`);
      }
      if (rhythm.same_starter_run >= 3) {
        rhythmPts += 2.2;
        reasons.push(`连续 ${rhythm.same_starter_run} 句同主语/同字起手`);
      }
    }

    const paraSpikes: string[] = [];
    let spikePts = 0;
    for (const st of spikeTerms) {
      const cnt = lang === 'zh' ? countOccurrences(prose, st) : countWordRegex(prose, st);
      if (cnt >= 2) {
        paraSpikes.push(`${st}×${cnt}`);
        spikePts += 1.2 * Math.min(3, cnt - 1);
      }
    }
    if (paraSpikes.length) {
      lexicalPts += Math.min(3.2, spikePts);
      reasons.push(`单段局部复读：${paraSpikes.slice(0, 3).join('、')}`);
    }

    const modelHits: string[] = [];
    if (activeModel in RULES.model_profiles && (lang === 'zh' || lang === 'en') && (mode === 'fiction' || mode === 'article')) {
      const prof = RULES.model_profiles[activeModel as Exclude<ModelProfileKey, 'auto'>];
      const mList = lang === 'zh' ? (mode === 'fiction' ? prof.zh_fiction_markers : prof.zh_article_markers) : prof.en_markers;
      for (const m of mList) {
        const cnt = lang === 'zh' ? countOccurrences(prose, m) : countWordRegex(prose, m);
        if (cnt > 0) modelHits.push(cnt > 1 ? `${m}×${cnt}` : m);
      }
      if (modelHits.length >= 2) {
        lexicalPts += Math.min(4, modelHits.length);
        reasons.push(`${prof.display} 常见写法特征：${modelHits.slice(0, 4).join('、')}`);
      }
    }

    const fatigue = RULES.reader_fatigue_patterns
      .filter(([, pat, rLang]) => rLang === lang && new RegExp(pat, 'i').test(prose))
      .map(([lbl]) => lbl);

    const scale = Math.max(1, (Math.max(1, units) / (isCjk(lang) ? 180 : 90)) ** 0.55);
    const score = Math.min(100, Math.round(((lexicalPts + structurePts + rhythmPts) / scale) * 7.5));
    const level = score >= 55 ? 'high' : score >= 28 ? 'medium' : 'low';

    return {
      index: i + 1,
      start_line: seg.start_line,
      end_line: seg.end_line,
      chars: nonWsLen(para),
      words: (para.match(EN_WORD_RE) || []).length,
      dialogue_ratio: dRatio,
      pure_dialogue: pureDialogue,
      skipped_non_prose: false,
      score,
      level,
      reasons,
      hits: hits.slice(0, 10),
      model_hits: modelHits,
      reader_fatigue: fatigue,
      rhythm,
      excerpt: shortExcerpt,
    };
  });

  const activeParas = paraResults.filter((p) => !p.skipped_non_prose);
  const weighted =
    activeParas.reduce((s, p) => s + p.score * Math.max(30, p.chars), 0) /
    Math.max(1, activeParas.reduce((s, p) => s + Math.max(30, p.chars), 0));

  let overallScore: number;
  if (lang === 'zh' && mode === 'fiction') {
    const catsCount = Object.keys(detailByCat).length;
    const detailDensityPts = detailTotal >= 2 ? Math.min(36, Math.max(0, detailNarrPer1k - 0.8) * 7.2) : 0;
    let catSpreadPts = 0;
    if (detailTotal >= 2 && detailNarrPer1k >= 1.2) {
      if (catsCount >= 4) catSpreadPts = 20;
      else if (catsCount === 3) catSpreadPts = 13;
      else if (catsCount === 2) catSpreadPts = 5;
    }
    const dashPts = totalDashes >= 2 ? Math.min(18, Math.max(0, dashShrunk1k - 0.9) * 5.2) : 0;
    const parPts = totalParallel >= 2 ? Math.min(8, Math.max(0, parallelShrunk1k - 2.4) * 2.4) : 0;
    const spikePts = spikes.length >= 2 ? Math.min(6, spikes.length * 2) : 0;
    const nonDlg = activeParas.filter((p) => !p.pure_dialogue).map((p) => p.score).sort((a, b) => b - a);
    const topQ = nonDlg.length ? nonDlg.slice(0, Math.max(1, Math.floor(nonDlg.length / 4))) : [0];
    const hotAvg = topQ.reduce((a, b) => a + b, 0) / topQ.length;
    const paraBlend = Math.min(22, (0.55 * hotAvg + 0.45 * weighted) * 0.28);
    overallScore = Math.min(100, Math.round(detailDensityPts + catSpreadPts + dashPts + parPts + spikePts + paraBlend));
  } else {
    let bonus = 0;
    if (spikes.length >= 2) bonus += Math.min(8, spikes.length * 2);
    if (mode !== 'tech' && dashShrunk1k >= 2.5 && totalDashes >= 2) bonus += Math.min(12, (dashShrunk1k - 2) * 3);
    if (mode !== 'tech' && globalRhythm.cv !== null && globalRhythm.cv < 0.3 && globalRhythm.count >= 6) bonus += 8;
    const sortedScores = activeParas.map((p) => p.score).sort((a, b) => b - a);
    const topQ = sortedScores.length ? sortedScores.slice(0, Math.max(1, Math.floor(sortedScores.length / 4))) : [0];
    const hotAvg = topQ.reduce((a, b) => a + b, 0) / topQ.length;
    overallScore = Math.min(100, Math.round((0.4 * hotAvg + 0.6 * weighted) * 0.85 + bonus));
  }

  const overallLevel = overallScore >= 55 ? 'high' : overallScore >= 28 ? 'medium' : 'low';
  const topK = opts.topK ?? 5;
  const rankedParas = [...activeParas].sort((a, b) => b.score - a.score || a.index - b.index);
  let priority = rankedParas.filter((p) => p.score >= 28).slice(0, topK);
  if (!priority.length) priority = rankedParas.filter((p) => p.score > 0).slice(0, Math.min(3, topK));

  const fatigueMap = new Map<string, number>();
  for (const pr of activeParas) {
    for (const f of pr.reader_fatigue) fatigueMap.set(f, (fatigueMap.get(f) || 0) + 1);
  }
  const priorityChars = priority.reduce((s, p) => s + p.chars, 0);
  const profileSlug = `${lang}-${mode}`;
  const modeMeta = RULES.modes[mode];

  return {
    schema_version: RULES.schema_version,
    meta: {
      file: opts.filePath ?? null,
      lang,
      mode,
      profile: profileSlug,
      mode_label_zh: modeMeta.label_zh,
      mode_label_en: modeMeta.label_en,
      dialogue_ratio: dialogueRatio,
      chars: totalChars,
      words: totalWords,
      evidence_units: evidenceUnits,
      ...conf,
      paragraphs: segments.length,
      prose_paragraphs: activeParas.length,
    },
    summary: {
      style_signal_score: overallScore,
      score_direction: 'higher_means_stronger_ai_patterns',
      level: overallLevel,
      detail_tic_per_1k: detailPer1k,
      detail_tic_total: detailTotal,
      detail_tic_by_category: Object.fromEntries(
        Object.entries(detailByCat).map(([k, v]) => [RULES.zh_fiction_detail_labels[k] || k, v]),
      ),
      detail_tic_top_terms: [...detailCounts.entries()]
        .sort((a, b) => b[1] - a[1])
        .slice(0, 8)
        .map(([term, count]) => ({ term, count })),
      dash_per_1k: dashPer1k,
      parallel_per_1k: parallelPer1k,
      global_rhythm: globalRhythm,
      local_repetition_spikes: spikes,
      high_risk_paragraphs: activeParas.filter((p) => p.level === 'high').length,
      medium_risk_paragraphs: activeParas.filter((p) => p.level === 'medium').length,
    },
    style_profile: styleProfileInfo,
    model_fingerprint: styleProfileInfo,
    priority_paragraphs: priority,
    reader_fatigue_notes: [...fatigueMap.entries()]
      .sort((a, b) => b[1] - a[1])
      .slice(0, 8)
      .map(([pattern, paragraphs]) => ({ pattern, paragraphs })),
    rewrite_estimate: {
      api_supported: lang === 'zh',
      api_recommended_direct: lang === 'zh' && modeMeta.api_recommended_zh,
      protected_anchors: modeMeta.fact_anchors,
      full_text_chars: totalChars,
      full_text_est_credits: lang === 'zh' && totalChars >= 30 ? Math.max(25, Math.ceil((totalChars / 1000) * 40)) : null,
      priority_only_chars: priorityChars,
      priority_only_est_credits: lang === 'zh' && priorityChars >= 30 ? Math.max(25, Math.ceil((priorityChars / 1000) * 40)) : null,
      api_keys_url: `https://maliangwriter.com/developer/api-keys?source=deai-mcp&profile=${profileSlug}`,
    },
    paragraphs: paraResults,
  };
}

// ---------------------------------------------------------------------------
// Fact-Lock v2 Anchor Extraction & Verification
// ---------------------------------------------------------------------------

const ARABIC_NUM_RE = /\d+(?:[.,]\d+)?%?/g;
const ZH_NUM_QTY_RE = /[零一二两三四五六七八九十百千万亿]{2,}(?:元|两|斤|岁|年|月|日|天|次|层|度|步|寸|米|公里|万|千|百)/g;
const EN_TOKEN_RE = /(?<![A-Za-z0-9_])[A-Za-z][A-Za-z0-9_-]{2,}(?![A-Za-z0-9_])/g;
const PRICE_RE =
  /(?:[¥$€£]\s*\d+(?:[.,]\d+)?(?:\s*[kKmM万千])?|\d+(?:\.\d+)?\s*(?:元|块|折|%\s*OFF\b)|满\s*\d+\s*减\s*\d+)/gi;
const CITATION_FULL_RE =
  /\[\d+(?:\s*[-,–]\s*\d+)*\]|\([A-Z][A-Za-z-]+(?:\s+(?:et\s+al\.|&\s+[A-Z][A-Za-z-]+))?,\s*(?:19|20)\d{2}[a-z]?\)|(?:doi:\s*|https?:\/\/doi\.org\/)10\.\d{4,9}\/[^\s,;)]+|(?:图|表|Fig\.|Figure|Table|Eq\.)\s*\d+(?:\.\d+)?/gi;
const EQUATION_RE = /\$\$[\s\S]+?\$\$|(?<!\$)\$(?!\s)[^$\n]{1,120}(?<!\s)\$(?!\$)/g;
const CLI_ENV_API_RE =
  /(?:--[a-z][a-z0-9-]{1,32}|(?<![A-Za-z0-9_])[A-Z][A-Z0-9_]{3,32}(?![A-Za-z0-9_])|\/api\/v\d+\/[A-Za-z0-9_/{}-]+|\bv\d+\.\d+(?:\.\d+)?\b)/g;
const HEADING_RE = /(?:^|\n)\s*#{1,3}\s+(.+)/g;

function normCodeBlock(block: string): string {
  const compact = block.trim().replace(/\s+/g, ' ');
  const digest = crypto.createHash('sha256').update(compact, 'utf8').digest('hex').slice(0, 10);
  const firstLine = (block.trim().split('\n')[0] || '').slice(0, 24);
  return `${firstLine}#${digest}`;
}

export function extractFactAnchors(text: string, mode: ScanMode = 'auto', langOpt: ScanLang = 'auto') {
  const lang: ResolvedLang = langOpt !== 'auto' ? langOpt : detectLanguage(text);
  const { mode: resolvedMode } = detectMode(text, lang, mode);
  const activeTypes = RULES.modes[resolvedMode].fact_anchors;

  const noFenced = text.replace(FENCED_CODE_RE, ' ');
  const noCodeOrUrl = noFenced.replace(INLINE_CODE_RE, ' ').replace(URL_RE, ' ');

  const anchors: Record<string, string[]> = {};
  if (activeTypes.includes('numbers')) {
    const numSrc = resolvedMode === 'tech' ? noCodeOrUrl : text;
    anchors.numbers = [...(numSrc.match(ARABIC_NUM_RE) || []), ...(numSrc.match(ZH_NUM_QTY_RE) || [])];
  }
  if (activeTypes.includes('prices')) {
    anchors.prices = (text.match(PRICE_RE) || []).map((m) => m.replace(/\s+/g, ''));
  }
  if (activeTypes.includes('citations')) {
    anchors.citations = (text.match(CITATION_FULL_RE) || []).map((m) => m.replace(/\s+/g, ' ').trim());
  }
  if (activeTypes.includes('equations')) {
    anchors.equations = (text.match(EQUATION_RE) || []).map((m) => m.replace(/\s+/g, ' ').trim());
  }
  if (activeTypes.includes('code_blocks')) {
    anchors.code_blocks = (text.match(FENCED_CODE_RE) || []).map(normCodeBlock);
  }
  if (activeTypes.includes('inline_code')) {
    anchors.inline_code = noFenced.match(INLINE_CODE_RE) || [];
  }
  if (activeTypes.includes('cli_flags_and_env')) {
    anchors.cli_flags_and_env = noFenced.match(CLI_ENV_API_RE) || [];
  }
  if (activeTypes.includes('urls')) {
    anchors.urls = text.match(URL_RE) || [];
  }
  if (activeTypes.includes('english_tokens') && lang === 'zh') {
    anchors.english_tokens = noCodeOrUrl.match(EN_TOKEN_RE) || [];
  }
  if (activeTypes.includes('dialogue_quotes')) {
    const qRe = isCjk(lang) ? ZH_DIALOGUE_RE : EN_DIALOGUE_RE;
    anchors.dialogue_quotes = (text.match(qRe) || []).map((_, idx) => `quote#${idx + 1}`);
  }
  if (activeTypes.includes('markdown_headings')) {
    anchors.markdown_headings = (text.match(HEADING_RE) || []).map((_, idx) => `heading#${idx + 1}`);
  }

  return {
    schema_version: RULES.schema_version,
    lang,
    mode: resolvedMode,
    active_anchor_types: activeTypes,
    anchors,
    counts: Object.fromEntries(Object.entries(anchors).map(([k, v]) => [k, v.length])),
  };
}

export function verifyFactDiff(
  original: string,
  rewritten: string,
  mode: ScanMode = 'auto',
  model: ModelProfileKey = 'auto',
) {
  const before = scanAiTics(original, { mode, model }) as Record<string, any>;
  const lang: ResolvedLang = before.meta?.lang || 'zh';
  const resolvedMode: ResolvedMode = before.meta?.mode || (mode !== 'auto' ? mode : 'article');
  const after = scanAiTics(rewritten, { mode: resolvedMode, model, lang }) as Record<string, any>;

  const origExt = extractFactAnchors(original, resolvedMode, lang);
  const newExt = extractFactAnchors(rewritten, resolvedMode, lang);

  const countMap = (items: string[]) => {
    const m = new Map<string, number>();
    for (const x of items) m.set(x, (m.get(x) || 0) + 1);
    return m;
  };
  const diffCounters = (a: Map<string, number>, b: Map<string, number>) => {
    const out: string[] = [];
    for (const [k, v] of a.entries()) {
      const rem = v - (b.get(k) || 0);
      for (let i = 0; i < rem; i++) out.push(k);
    }
    return out;
  };

  const anchorChecks: Record<string, any> = {};
  let allAnchorsPass = true;

  for (const atype of origExt.active_anchor_types) {
    const oList = origExt.anchors[atype] || [];
    const nList = newExt.anchors[atype] || [];
    if (atype === 'dialogue_quotes') {
      const oCnt = oList.length;
      const nCnt = nList.length;
      const passed = oCnt === 0 || Math.abs(nCnt - oCnt) <= Math.max(1, Math.round(oCnt * 0.25));
      anchorChecks[atype] = { passed, before_count: oCnt, after_count: nCnt, missing: [], added: [] };
    } else if (atype === 'markdown_headings') {
      const passed = oList.length === 0 || oList.length === nList.length;
      anchorChecks[atype] = { passed, before_count: oList.length, after_count: nList.length, missing: [], added: [] };
    } else {
      const oM = countMap(oList);
      const nM = countMap(nList);
      const missing = diffCounters(oM, nM);
      const added = diffCounters(nM, oM);
      const passed = missing.length === 0 && added.length === 0;
      anchorChecks[atype] = { passed, before_count: oList.length, after_count: nList.length, missing, added };
    }
    if (!anchorChecks[atype].passed) allAnchorsPass = false;
  }

  const numChk = anchorChecks.numbers || { passed: true, missing: [], added: [] };
  const enChk = anchorChecks.english_tokens || { passed: true, missing: [], added: [] };
  const qRe = isCjk(lang) ? ZH_DIALOGUE_RE : EN_DIALOGUE_RE;
  const origQuotes = (original.match(qRe) || []).length;
  const newQuotes = (rewritten.match(qRe) || []).length;
  const quoteOk = origQuotes === 0 || Math.abs(newQuotes - origQuotes) <= Math.max(1, Math.round(origQuotes * 0.25));

  const lenRatio = Math.round((nonWsLen(rewritten) / Math.max(1, nonWsLen(original))) * 1000) / 1000;
  const lenOk = lenRatio >= 0.72 && lenRatio <= 1.38;

  return {
    schema_version: RULES.schema_version,
    mode: resolvedMode,
    lang,
    fact_pass: allAnchorsPass && lenOk,
    checks: {
      digit_exact: numChk.passed,
      missing_numbers: numChk.missing,
      added_numbers: numChk.added,
      english_tokens_preserved: enChk.passed,
      missing_english_tokens: enChk.missing,
      added_english_tokens: enChk.added,
      dialogue_quotes_before: origQuotes,
      dialogue_quotes_after: newQuotes,
      dialogue_quotes_ok: quoteOk,
      length_ratio: lenRatio,
      length_ok: lenOk,
    },
    anchor_checks: anchorChecks,
    style_delta: {
      score_before: before.summary?.style_signal_score ?? 0,
      score_after: after.summary?.style_signal_score ?? 0,
      score_change: (after.summary?.style_signal_score ?? 0) - (before.summary?.style_signal_score ?? 0),
      detail_tic_per_1k_before: before.summary?.detail_tic_per_1k ?? 0,
      detail_tic_per_1k_after: after.summary?.detail_tic_per_1k ?? 0,
    },
  };
}

// ---------------------------------------------------------------------------
// Local File & Workspace Batch Scanning
// ---------------------------------------------------------------------------

export function scanFile(
  filePath: string,
  opts: { mode?: ScanMode; model?: ModelProfileKey; lang?: ScanLang; topK?: number } = {},
) {
  const resolved = path.resolve(filePath);
  const stat = fs.statSync(resolved);
  if (!stat.isFile()) return { error: 'not_a_file', message: `${filePath} is not a file.` };
  if (stat.size > 2_000_000) return { error: 'file_too_large', message: 'File exceeds 2 MB safety limit.' };
  const text = fs.readFileSync(resolved, 'utf8');
  return scanAiTics(text, { ...opts, filePath });
}

export function scanWorkspace(
  dirPath: string,
  opts: { mode?: ScanMode; model?: ModelProfileKey; lang?: ScanLang; topK?: number; maxFiles?: number; extensions?: string[] } = {},
) {
  const root = path.resolve(dirPath);
  const stat = fs.statSync(root);
  if (!stat.isDirectory()) return { error: 'not_a_directory', message: `${dirPath} is not a directory.` };

  const allowedExts = new Set((opts.extensions || [...TEXT_EXTS]).map((e) => (e.startsWith('.') ? e.toLowerCase() : `.${e.toLowerCase()}`)));
  const maxFiles = Math.min(200, Math.max(1, opts.maxFiles ?? 50));
  const collected: string[] = [];

  const walk = (cur: string) => {
    if (collected.length >= maxFiles) return;
    for (const entry of fs.readdirSync(cur, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
      if (collected.length >= maxFiles) break;
      if (entry.isDirectory()) {
        if (!SKIP_DIRS.has(entry.name)) walk(path.join(cur, entry.name));
      } else if (entry.isFile()) {
        const ext = path.extname(entry.name).toLowerCase();
        if (!allowedExts.has(ext)) continue;
        const full = path.join(cur, entry.name);
        try {
          if (fs.statSync(full).size <= 2_000_000) collected.push(full);
        } catch {
          // ignore unreadable entries
        }
      }
    }
  };
  walk(root);

  const reports: Array<Record<string, any>> = [];
  for (const fp of collected) {
    try {
      const content = fs.readFileSync(fp, 'utf8');
      const rel = path.relative(root, fp);
      const rep = scanAiTics(content, { mode: opts.mode, model: opts.model, lang: opts.lang, topK: opts.topK ?? 3, filePath: rel }) as Record<string, any>;
      if (!rep.error) {
        reports.push({
          file: rel,
          profile: rep.meta.profile,
          confidence: rep.meta.confidence,
          style_signal_score: rep.summary.style_signal_score,
          level: rep.summary.level,
          high_risk_paragraphs: rep.summary.high_risk_paragraphs,
          priority_paragraphs: rep.priority_paragraphs,
        });
      }
    } catch {
      // skip binary/unreadable
    }
  }
  reports.sort((a, b) => b.style_signal_score - a.style_signal_score || String(a.file).localeCompare(String(b.file)));

  return {
    schema_version: RULES.schema_version,
    workspace: dirPath,
    files_scanned: reports.length,
    high_risk_files: reports.filter((r) => r.level === 'high').length,
    medium_risk_files: reports.filter((r) => r.level === 'medium').length,
    max_score: reports.length ? reports[0].style_signal_score : 0,
    files: reports,
  };
}
