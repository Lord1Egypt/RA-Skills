// 43–48 商务报告：深蓝、红金、咨询白绿、路线图、图标概览、清单表格，专业稳重。
const { doc, esc, hl, chunks } = require('../kit');

function padded(arr, n, fill) {
  const out = arr.slice(0, n);
  for (const f of fill) {
    if (out.length >= n) break;
    if (f && !out.includes(f)) out.push(f);
  }
  return out;
}

module.exports = {
  category: '商务报告',
  styles: [
    {
      id: '43',
      name: '商务深蓝',
      desc: '深海军蓝 + 金色细线与数据块，稳重专业的商务与技术品牌感，适合行业分析。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 42px' : '32px 50px';
        const stat = `<div style="border-left:3px solid #D4AF37;padding-left:${s ? 18 : 16}px">
          <div style="font-size:${s ? 14 : 12}px;color:#9DB4D4;letter-spacing:1px">${esc(c.statLabel)}</div>
          <div class="mono" style="font-size:${s ? 40 : 36}px;font-weight:800;color:#E8C55A;line-height:1.15">${esc(c.statValue)}</div>
        </div>`;
        return doc(
          o,
          `.canvas{background:linear-gradient(135deg,#0B1F3A 0%,#12345C 100%);--hl:#E8C55A;color:#F2F6FC}`,
          `<div style="position:absolute;inset:0;background-image:linear-gradient(90deg,rgba(255,255,255,.03) 1px,transparent 1px);background-size:80px 100%"></div>
          <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 16 : 14}px;font-weight:800;letter-spacing:3px;color:#D4AF37">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 12 : 11}px;color:#8FA8CA">${esc(c.meta)}</span></div>
            <div style="flex:1;display:flex;flex-direction:${s ? 'column' : 'row'};align-items:${s ? 'flex-start' : 'center'};gap:${s ? 20 : 34}px;justify-content:center">
              <div style="flex:1"><div style="font-size:${s ? 56 : 50}px;font-weight:900;line-height:1.14;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>${c.subtitle ? `<div style="margin-top:${s ? 12 : 10}px;font-size:${s ? 24 : 21}px;color:#C9D8EC;font-weight:600;line-height:1.42">${hl(c.subtitle, c.highlight)}</div>` : ''}</div>
              ${stat}
            </div>
            <div style="display:flex;justify-content:space-between;align-items:center;gap:16px;border-top:1px solid rgba(212,175,55,.35);padding-top:10px;font-size:${s ? 14 : 13}px;color:#A9BDD9"><span>${esc(c.note)}</span><span>${esc(c.footer)}</span></div>
          </div>`
        );
      },
    },
    {
      id: '44',
      name: '投行红金',
      desc: '炭黑底 + 酒红金细框 + 衬线大字，高端厚重的投行研报与年度复盘气质。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 40px' : '32px 48px';
        return doc(
          o,
          `.canvas{background:#151213;--hl:#E7C66B;color:#F5EFE4}`,
          `<div style="position:absolute;inset:0;background:radial-gradient(circle at 85% 0%,rgba(123,30,43,.45),transparent 52%)"></div>
          <div style="position:absolute;inset:${s ? 18 : 14}px;border:1px solid rgba(201,162,39,.55);pointer-events:none"></div>
          <div style="position:absolute;inset:${s ? 23 : 19}px;border:1px solid rgba(201,162,39,.22);pointer-events:none"></div>
          <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:center"><span class="serif" style="font-size:${s ? 17 : 15}px;font-weight:900;letter-spacing:3px;color:#C9A227">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 12 : 11}px;color:#A89B86">${esc(c.meta)}</span></div>
            <div style="flex:1;display:flex;flex-direction:column;justify-content:center;text-align:center;padding:${s ? '10px 4px' : '0'};">
              <div class="serif" style="font-size:${s ? 56 : 52}px;font-weight:900;line-height:1.16;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>
              ${c.subtitle ? `<div class="serif" style="margin-top:${s ? 14 : 10}px;font-size:${s ? 25 : 22}px;font-weight:700;color:#D9CDBB;line-height:1.42">${hl(c.subtitle, c.highlight)}</div>` : ''}
            </div>
            <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:16px;border-top:1px solid rgba(201,162,39,.35);padding-top:10px">
              <div class="serif" style="font-size:${s ? 14 : 13}px;color:#B5A992;line-height:1.55">${esc(c.note)}<br>${esc(c.footer)}</div>
              <div style="text-align:right"><div class="serif" style="font-size:${s ? 12 : 11}px;color:#9C8F79">${esc(c.statLabel)}</div><div class="mono" style="font-size:${s ? 36 : 32}px;font-weight:900;color:#E7C66B;line-height:1.1">${esc(c.statValue)}</div></div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '45',
      name: '咨询白绿',
      desc: '白底 + 深绿强调 + 底部指标条，像顶级咨询报告的执行摘要，克制专业。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 40px' : '32px 50px';
        const parts = padded(chunks(c.note), 2, [c.subtitle, c.footer]);
        return doc(
          o,
          `.canvas{background:#fff;--hl:#0E7C5A;color:#0F172A}`,
          `<div style="position:absolute;inset:0">
            <div style="position:absolute;left:0;top:0;width:8px;height:100%;background:#0E7C5A"></div>
            <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 15 : 13}px;font-weight:800;letter-spacing:2px;color:#0E7C5A">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 12 : 11}px;color:#94A3B8">${esc(c.meta)}</span></div>
              <div style="flex:1;display:flex;flex-direction:column;justify-content:center">
                <div style="font-size:${s ? 55 : 50}px;font-weight:900;line-height:1.14;letter-spacing:-1.5px">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div style="margin-top:${s ? 12 : 10}px;font-size:${s ? 24 : 21}px;font-weight:600;color:#475569;line-height:1.42">${hl(c.subtitle, c.highlight)}</div>` : ''}
              </div>
              <div style="display:flex;align-items:stretch;gap:${s ? 18 : 24}px;border-top:2px solid #0F172A;padding-top:12px">
                <div style="flex:none"><div style="font-size:${s ? 12 : 11}px;font-weight:700;color:#64748B;letter-spacing:1px">${esc(c.statLabel)}</div><div class="mono" style="font-size:${s ? 34 : 30}px;font-weight:900;color:#0E7C5A;line-height:1.12">${esc(c.statValue)}</div></div>
                ${parts.map((p) => `<div style="flex:1;border-left:1px solid #CBD5E1;padding-left:${s ? 16 : 18}px;display:flex;align-items:center"><span style="font-size:${s ? 15 : 13}px;font-weight:600;color:#334155;line-height:1.45">${esc(p)}</span></div>`).join('')}
              </div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '46',
      name: '路线图',
      desc: '浅灰蓝底 + 编号节点进度线，把要点变成路线图，适合方法论、计划与流程类选题。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '42px 38px' : '30px 48px';
        const steps = padded(chunks(c.note), s ? 4 : 4, [c.subtitle, c.footer, c.statLabel]);
        const stepHtml = steps.map((t, i) => {
          const num = String(i + 1).padStart(2, '0');
          if (s) {
            return `<div style="display:flex;align-items:flex-start;gap:14px;position:relative">
              <div style="width:34px;height:34px;border-radius:50%;background:#1D4ED8;color:#fff;font-weight:900;font-size:14px;display:flex;align-items:center;justify-content:center;flex:none;z-index:2">${i + 1}</div>
              <div style="padding-top:4px;font-size:17px;font-weight:700;color:#1E293B;line-height:1.45">${esc(t)}</div>
              ${i < steps.length - 1 ? `<div style="position:absolute;left:16px;top:34px;width:2px;height:26px;background:#BFDBFE"></div>` : ''}
            </div>`;
          }
          return `<div style="flex:1;position:relative;padding-top:38px">
            <div style="position:absolute;left:0;top:8px;right:${i < steps.length - 1 ? '-12px' : '0'};height:2px;background:${i < steps.length - 1 ? '#BFDBFE' : 'transparent'}"></div>
            <div style="position:absolute;left:0;top:0;width:20px;height:20px;border-radius:50%;background:#1D4ED8;box-shadow:0 0 0 5px #DBEAFE"></div>
            <div class="mono" style="position:absolute;left:28px;top:-1px;font-size:11px;font-weight:800;color:#1D4ED8">STEP ${num}</div>
            <div style="font-size:15px;font-weight:700;color:#1E293B;line-height:1.5">${esc(t)}</div>
          </div>`;
        }).join('');
        return doc(
          o,
          `.canvas{background:#F5F8FD;--hl:#1D4ED8;color:#0F172A}`,
          `<div style="position:absolute;inset:0;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 15 : 13}px;font-weight:800;letter-spacing:2px;color:#1D4ED8">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 12 : 11}px;color:#7B8BA3">${esc(c.meta)}</span></div>
            <div style="margin-top:${s ? 10 : 4}px">
              <div style="font-size:${s ? 46 : 40}px;font-weight:900;line-height:1.15;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>
              ${c.subtitle ? `<div style="margin-top:6px;font-size:${s ? 20 : 18}px;font-weight:600;color:#475569">${hl(c.subtitle, c.highlight)}</div>` : ''}
            </div>
            <div style="display:flex;flex-direction:${s ? 'column' : 'row'};gap:${s ? 14 : 20}px;flex:${s ? 1 : 'none'};justify-content:center;margin:${s ? '10px 0' : '6px 0'}">${stepHtml}</div>
            <div style="display:flex;justify-content:space-between;align-items:center;gap:16px;border-top:1px solid #DBE3EF;padding-top:8px">
              <span style="font-size:${s ? 14 : 12}px;color:#64748B">${esc(c.footer)}</span>
              <span style="background:#1D4ED8;color:#fff;border-radius:999px;padding:${s ? '5px 14px' : '3px 12px'};font-weight:800;font-size:${s ? 15 : 13}px"><span class="mono">${esc(c.statValue)}</span> · ${esc(c.statLabel)}</span>
            </div>
          </div>`
        );
      },
    },
    {
      id: '47',
      name: '图标概览',
      desc: '浅蓝灰底 + 三枚渐变图标卡 + 大数字，信息模块清晰，适合盘点、对比与清单型内容。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '42px 38px' : '30px 48px';
        const items = padded(chunks(c.note), 3, [c.subtitle, c.footer]);
        const icons = [
          '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M4 18 L10 12 L14 15 L20 7"/><path d="M15 7 H20 V12"/></svg>',
          '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 L20 6 V12 C20 17 16.5 20 12 21 C7.5 20 4 17 4 12 V6 Z"/><path d="M9 12 L11 14 L15 9"/></svg>',
          '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M13 2 L4 14 H11 L10 22 L20 10 H13 Z"/></svg>',
        ];
        const grads = ['linear-gradient(135deg,#3B82F6,#1D4ED8)', 'linear-gradient(135deg,#10B981,#047857)', 'linear-gradient(135deg,#8B5CF6,#6D28D9)'];
        const cards = items.map((t, i) => `<div style="flex:1;background:#fff;border-radius:14px;padding:${s ? '14px 16px' : '12px 16px'};box-shadow:0 8px 20px rgba(30,58,138,.07);border:1px solid #E2E8F0">
          <div style="width:${s ? 38 : 34}px;height:${s ? 38 : 34}px;border-radius:10px;background:${grads[i]};display:flex;align-items:center;justify-content:center">${icons[i]}</div>
          <div style="margin-top:8px;font-size:${s ? 16 : 14}px;font-weight:700;color:#1E293B;line-height:1.45">${esc(t)}</div>
        </div>`).join('');
        return doc(
          o,
          `.canvas{background:#EEF2F7;--hl:#2563EB;color:#0F172A}`,
          `<div style="position:absolute;inset:0;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 15 : 13}px;font-weight:800;letter-spacing:2px;color:#2563EB">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 12 : 11}px;color:#7B8BA3">${esc(c.meta)}</span></div>
            <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:16px;margin-top:${s ? 10 : 4}px">
              <div style="flex:1"><div style="font-size:${s ? 46 : 42}px;font-weight:900;line-height:1.15;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>${c.subtitle ? `<div style="margin-top:6px;font-size:${s ? 20 : 18}px;font-weight:600;color:#475569">${hl(c.subtitle, c.highlight)}</div>` : ''}</div>
              <div style="flex:none;text-align:right"><div style="font-size:${s ? 12 : 11}px;font-weight:700;color:#64748B">${esc(c.statLabel)}</div><div class="mono" style="font-size:${s ? 34 : 30}px;font-weight:900;color:#1D4ED8;line-height:1.1">${esc(c.statValue)}</div></div>
            </div>
            <div style="display:flex;gap:${s ? 12 : 14}px;margin-top:${s ? 12 : 8}px">${cards}</div>
            <div style="font-size:${s ? 13 : 12}px;color:#64748B;margin-top:${s ? 8 : 4}px">${esc(c.footer)}</div>
          </div>`
        );
      },
    },
    {
      id: '48',
      name: '表格清单',
      desc: '黑白表格 + 绿色对勾行 + 黑色表头带，结构化清单一目了然，适合工具、步骤与对比文。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '42px 36px' : '28px 44px';
        const rows = padded(chunks(c.note), 3, [c.subtitle, c.footer]);
        const list = rows.map((t, i) => `<div style="display:flex;align-items:center;gap:10px;padding:${s ? '10px 12px' : '7px 12px'};background:${i % 2 ? '#fff' : '#F8FAFC'};border-bottom:1px solid #E2E8F0">
          <span style="flex:none;width:18px;height:18px;border-radius:50%;background:#DCFCE7;color:#15803D;font-size:12px;font-weight:900;display:flex;align-items:center;justify-content:center">✓</span>
          <span style="font-size:${s ? 16 : 14}px;font-weight:600;color:#1E293B;line-height:1.4">${esc(t)}</span>
        </div>`).join('');
        const copy = `<div><div style="font-size:${s ? 46 : 42}px;font-weight:900;line-height:1.15;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>${c.subtitle ? `<div style="margin-top:8px;font-size:${s ? 21 : 19}px;font-weight:600;color:#475569;line-height:1.42">${hl(c.subtitle, c.highlight)}</div>` : ''}
          <div style="margin-top:${s ? 14 : 12}px;display:inline-flex;align-items:baseline;gap:8px;border-left:3px solid #111;padding-left:10px"><span style="font-size:${s ? 13 : 12}px;color:#64748B;font-weight:700">${esc(c.statLabel)}</span><span class="mono" style="font-size:${s ? 30 : 26}px;font-weight:900;color:#111;line-height:1.1">${esc(c.statValue)}</span></div></div>`;
        return doc(
          o,
          `.canvas{background:#fff;--hl:#15803D;color:#0F172A}`,
          `<div style="position:absolute;inset:0;display:flex;flex-direction:column">
            <div style="background:#111;color:#fff;padding:${s ? '11px 36px' : '9px 44px'};display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 15 : 13}px;font-weight:800;letter-spacing:2px">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 12 : 11}px;color:#B5B5B5">${esc(c.meta)}</span></div>
            <div style="flex:1;padding:${pad};display:flex;flex-direction:${s ? 'column' : 'row'};align-items:${s ? 'stretch' : 'center'};gap:${s ? 18 : 26}px">
              <div style="flex:1">${copy}</div>
              <div style="flex:${s ? 'none' : '0.95'};border:1px solid #E2E8F0;border-radius:10px;overflow:hidden;box-shadow:0 8px 20px rgba(15,23,42,.06)">
                <div class="mono" style="background:#F1F5F9;padding:${s ? '6px 12px' : '5px 12px'};font-size:${s ? 12 : 11}px;color:#64748B;font-weight:700;border-bottom:1px solid #E2E8F0">CHECKLIST</div>
                ${list}
              </div>
            </div>
            ${c.footer ? `<div style="padding:0 44px ${s ? 18 : 12}px;font-size:${s ? 13 : 12}px;color:#64748B">${esc(c.footer)}</div>` : ''}
          </div>`
        );
      },
    },
  ],
};
