'use strict';
/**
 * src/output.js — 输出规约 (对齐正式包): stdout 只输出 JSON, 提示走 stderr。
 * CSV 导出 utf-8-sig (Excel 直开), 嵌套 dict/list 序列化为 JSON 字符串单元格。
 */
class UsageError extends Error {
  constructor(message) {
    super(message);
    this.name = 'UsageError';
  }
}

function emit(obj) {
  process.stdout.write(JSON.stringify(obj) + '\n');
}

/** 业务失败: 输出 JSON 并以退出码 1 结束。 */
function fail(kind, message) {
  emit({ ok: false, error: kind, message });
  process.exit(1);
}

/** 按点路径取数组字段; 不存在返回 null。 */
function dig(obj, path) {
  let cur = obj;
  for (const part of String(path || '').split('.').filter(Boolean)) {
    if (Array.isArray(cur)) {
      const i = Number(part);
      if (!Number.isInteger(i) || i < 0 || i >= cur.length) return null;
      cur = cur[i];
    } else if (cur && typeof cur === 'object') {
      cur = cur[part];
    } else {
      return null;
    }
    if (cur === undefined || cur === null) return null;
  }
  return Array.isArray(cur) ? cur : null;
}

function csvCell(v) {
  if (v === undefined || v === null) return '';
  const s = (v && typeof v === 'object') ? JSON.stringify(v) : String(v);
  return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

/** 导出 result[arrayPath] 数组为 CSV; 返回 {ok, csv, rows}。 */
function exportCsv(result, arrayPath, csvPath) {
  const fs = require('fs');
  const path = require('path');
  const rows = dig(result, arrayPath);
  if (!rows) {
    return { ok: false, error: 'no_array', message: `结果中找不到数组字段 ${arrayPath}`, csv: csvPath };
  }
  const flat = rows.map((r) => (r && typeof r === 'object' && !Array.isArray(r) ? r : { value: r }));
  const keys = [];
  for (const r of flat) {
    for (const k of Object.keys(r)) {
      if (!keys.includes(k)) keys.push(k);
    }
  }
  const lines = [keys.join(',')];
  for (const r of flat) {
    lines.push(keys.map((k) => csvCell(r[k])).join(','));
  }
  const abs = path.resolve(csvPath);
  fs.writeFileSync(abs, '\ufeff' + lines.join('\r\n') + '\r\n', 'utf8');
  return { ok: true, csv: abs, rows: flat.length };
}

module.exports = { UsageError, emit, fail, dig, exportCsv, csvCell };
