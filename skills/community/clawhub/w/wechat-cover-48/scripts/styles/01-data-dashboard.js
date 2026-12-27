// 01–06 数据看板：用真实数据、柱状图、仪表盘做视觉主角。
const { doc, esc, hl, chunks, barHeights } = require('../kit');

function barRow(c, colors, gap = 7) {
  const hs = barHeights(c);
  return hs
    .map((h, i) => `<div style="flex:1;height:${h}%;background:${i === hs.length - 1 ? colors[1] : colors[0]};border-radius:5px 5px 0 0;align-self:flex-end"></div>`)
    .join('');
}

function chunkPair(text) {
  const t = String(text || '').trim();
  const m = t.match(/^(.+?)\s+([\d,.]+.*)$/);
  return m ? { label: m[1], value: m[2] } : { label: t, value: '' };
}

module.exports = {
  category: '数据看板',
  styles: [
    {
      id: '01',
      name: '浅色数据看板',
      desc: '米白底 + 绿色强调 + 迷你柱状图，干净克制，适合长期栏目统一视觉。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 44px' : '34px 52px';
        const titleFs = s ? 58 : 48;
        const subFs = s ? 28 : 24;
        const bars = barRow(c, ['#B9E4C9', '#07C160']);
        const ch = chunks(c.note).slice(0, 2);
        const chHtml = ch.map((x) => `<div style="font-size:${s ? 16 : 13}px;color:#34463D;font-weight:600;line-height:1.45">${esc(x)}</div>`).join('');
        const card = `<div style="background:#fff;border:1px solid #E2D9C7;border-radius:16px;padding:${s ? '24px 26px' : '18px 20px'};display:flex;flex-direction:column;justify-content:space-between">
          <div style="display:flex;justify-content:space-between;align-items:baseline"><span style="font-size:${s ? 17 : 14}px;color:#7A8A82">${esc(c.statLabel)}</span><span class="mono" style="font-size:${s ? 34 : 26}px;font-weight:800;color:#0E7A4B">${esc(c.statValue)}</span></div>
          <div style="display:flex;align-items:flex-end;gap:7px;height:${s ? 120 : 86}px;margin-top:10px">${bars}</div>
          ${chHtml ? `<div style="display:flex;justify-content:space-between;gap:12px;margin-top:12px;padding-top:10px;border-top:1px solid #ECE4D4">${chHtml}</div>` : ''}
        </div>`;
        const head = `<div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 18 : 16}px;font-weight:800;color:#0E7A4B;letter-spacing:2px">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 14 : 13}px;color:#7A8A82">${esc(c.meta)}</span></div>`;
        const copy = `<div><div style="font-size:${titleFs}px;font-weight:900;line-height:1.14;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>${c.subtitle ? `<div style="margin-top:${s ? 16 : 10}px;font-size:${subFs}px;color:#34463D;font-weight:600">${hl(c.subtitle, c.highlight)}</div>` : ''}</div>`;
        const mid = s
          ? `<div style="display:flex;flex-direction:column;gap:24px;flex:1;justify-content:center">${copy}${card}</div>`
          : `<div style="display:flex;align-items:stretch;gap:30px;flex:1;padding:10px 0">${`<div style="flex:1;display:flex;flex-direction:column;justify-content:center">${copy}</div>`}<div style="width:270px;display:flex">${card.replace('display:flex;flex-direction:column', 'display:flex;flex-direction:column;width:100%')}</div></div>`;
        const foot = c.footer || '';
        return doc(
          o,
          `.canvas{background:#F5F0E6;--hl:#07A65A}`,
          `<div style="position:absolute;inset:0;color:#12201A;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">${head}${mid}${foot ? `<div style="font-size:${s ? 16 : 15}px;color:#5C6C64">${esc(foot)}</div>` : ''}</div>`
        );
      },
    },
    {
      id: '02',
      name: '深色仪表盘',
      desc: '黑绿科技感，超大等宽数字 + 网格光晕，偏开发者与技术读者审美。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 44px' : '34px 52px';
        const statFs = s ? 104 : 96;
        return doc(
          o,
          `.canvas{background:#08130F;--hl:#5BE49B}`,
          `<div style="position:absolute;inset:0;color:#fff;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="position:absolute;right:-80px;top:-150px;width:460px;height:460px;border-radius:50%;background:radial-gradient(circle,rgba(7,193,96,.30),rgba(7,193,96,0) 68%)"></div>
            <div style="position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px);background-size:40px 40px"></div>
            <div style="position:relative;display:flex;justify-content:space-between;align-items:center">
              <span style="font-size:${s ? 17 : 15}px;font-weight:800;color:#7BE3A7;letter-spacing:2px">${esc(c.eyebrow)}</span>
              <span class="mono" style="font-size:${s ? 14 : 13}px;color:#7E9B8D">${esc(c.meta)}</span>
            </div>
            <div style="position:relative;display:flex;flex-direction:${s ? 'column' : 'row'};align-items:${s ? 'flex-start' : 'flex-end'};gap:${s ? 18 : 38}px;flex:1;justify-content:center">
              <div>
                <div style="font-size:${s ? 17 : 15}px;color:#9FB5AA;margin-bottom:2px">${esc(c.statLabel)}</div>
                <div class="mono" style="font-size:${statFs}px;line-height:0.95;font-weight:900;color:#5BE49B;letter-spacing:-4px;white-space:nowrap">${esc(c.statValue)}</div>
              </div>
              <div style="padding-bottom:${s ? 0 : 10}px;max-width:${s ? '100%' : '430px'}">
                <div style="font-size:${s ? 38 : 32}px;font-weight:800;line-height:1.2">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div style="font-size:${s ? 24 : 21}px;color:#C7E3D4;margin-top:8px;line-height:1.35">${hl(c.subtitle, c.highlight)}</div>` : ''}
                ${c.note ? `<div class="mono" style="font-size:${s ? 15 : 13}px;color:#8CE0B0;margin-top:8px">${esc(c.note)}</div>` : ''}
              </div>
            </div>
            <div style="position:relative;display:flex;justify-content:space-between;align-items:center;border-top:1px solid rgba(255,255,255,.12);padding-top:12px">
              <span style="font-size:${s ? 16 : 16}px;color:#D7EFE2;font-weight:600">${esc(c.footer)}</span>
              <span style="font-size:${s ? 13 : 13}px;color:#8CE0B0">${esc(c.meta)}</span>
            </div>
          </div>`
        );
      },
    },
    {
      id: '03',
      name: '蓝白学术报告',
      desc: '深蓝底 + 白色数据卡，像一份正式工程研究报告，稳重专业。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 44px' : '34px 52px';
        const ch = chunks(c.note).slice(0, 2);
        const bars = barRow(c, ['#93C5FD', '#2563EB']);
        const card = `<div style="background:#fff;border-radius:14px;padding:${s ? '22px 26px' : '18px 20px'};color:#0B1B3A">
          <div style="display:flex;justify-content:space-between;align-items:baseline"><span style="font-size:${s ? 16 : 13}px;color:#5B7299">${esc(c.statLabel)}</span><span class="mono" style="font-size:${s ? 34 : 27}px;font-weight:900">${esc(c.statValue)}</span></div>
          <div style="display:flex;align-items:flex-end;gap:6px;height:${s ? 110 : 74}px;margin:10px 0 12px">${bars}</div>
          ${ch.length ? `<div style="display:flex;justify-content:space-between;gap:10px;border-top:1px solid #E3EAF5;padding-top:10px">${ch.map((x) => `<span style="font-size:${s ? 15 : 12}px;color:#33507F;font-weight:600">${esc(x)}</span>`).join('')}</div>` : ''}
        </div>`;
        const copy = `<div><div style="font-size:${s ? 56 : 48}px;font-weight:900;line-height:1.14;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>${c.subtitle ? `<div style="margin-top:${s ? 16 : 12}px;font-size:${s ? 27 : 23}px;color:#C7D9F2;font-weight:600">${hl(c.subtitle, c.highlight)}</div>` : ''}</div>`;
        return doc(
          o,
          `.canvas{background:#0B1B3A;--hl:#38BDF8}`,
          `<div style="position:absolute;inset:0;color:#fff;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 16 : 14}px;letter-spacing:2px;color:#7DD3FC;font-weight:700">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 14 : 13}px;color:#7C93B8">${esc(c.meta)}</span></div>
            ${s ? `<div style="display:flex;flex-direction:column;gap:24px;flex:1;justify-content:center">${copy}${card}</div>` : `<div style="display:flex;gap:32px;align-items:center;flex:1"><div style="flex:1">${copy}</div><div style="width:262px">${card}</div></div>`}
            <div style="font-size:${s ? 16 : 14}px;color:#8FA9CF">${esc(c.footer)}</div>
          </div>`
        );
      },
    },
    {
      id: '04',
      name: '橙色增长曲线',
      desc: '暖白底 + 珊瑚橙 + 上升折线图，增长与趋势类文章首选。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 44px' : '34px 52px';
        const W = 220, H = 78;
        const pts = barHeights(c).map((h, i, arr) => `${(i / (arr.length - 1)) * W},${H - (h / 100) * (H - 10) - 4}`).join(' ');
        const area = `0,${H} ${pts} ${W},${H}`;
        const chart = `<div style="background:#fff;border:1px solid #FFE2D2;border-radius:16px;padding:${s ? '20px 22px' : '16px 18px'};box-shadow:0 10px 26px rgba(255,107,53,.10)">
          <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px"><span style="font-size:${s ? 16 : 13}px;color:#9A6B5A">${esc(c.statLabel)}</span><span class="mono" style="font-size:${s ? 32 : 26}px;font-weight:900;color:#FF5A1F">${esc(c.statValue)}</span></div>
          <svg viewBox="0 0 ${W} ${H}" width="100%" height="${s ? 130 : 76}" preserveAspectRatio="none"><polygon points="${area}" fill="rgba(255,107,53,.12)"/><polyline points="${pts}" fill="none" stroke="#FF5A1F" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>
          ${c.note ? `<div style="font-size:${s ? 14 : 12}px;color:#7A5A4E;margin-top:6px;line-height:1.5">${esc(c.note)}</div>` : ''}
        </div>`;
        return doc(
          o,
          `.canvas{background:#FFF8F0;--hl:#FF5A1F}`,
          `<div style="position:absolute;inset:0;color:#2B1A12;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 17 : 15}px;font-weight:800;color:#FF5A1F;letter-spacing:2px">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 14 : 13}px;color:#A88B7E">${esc(c.meta)}</span></div>
            ${s ? `<div style="display:flex;flex-direction:column;gap:24px;flex:1;justify-content:center"><div><div style="font-size:${s ? 58 : 48}px;font-weight:900;line-height:1.14;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>${c.subtitle ? `<div style="margin-top:14px;font-size:28px;font-weight:700;color:#5A3A2C">${hl(c.subtitle, c.highlight)}</div>` : ''}</div>${chart}</div>` : `<div style="display:flex;align-items:center;gap:30px;flex:1"><div style="flex:1"><div style="font-size:${s ? 58 : 48}px;font-weight:900;line-height:1.14;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>${c.subtitle ? `<div style="margin-top:12px;font-size:23px;font-weight:700;color:#5A3A2C">${hl(c.subtitle, c.highlight)}</div>` : ''}</div><div style="width:268px">${chart}</div></div>`}
            <div style="font-size:${s ? 16 : 14}px;color:#8A6A5C">${esc(c.footer)}</div>
          </div>`
        );
      },
    },
    {
      id: '05',
      name: '数据卡片网格',
      desc: '浅灰蓝底 + 三张顶色数据卡，多个指标并列时最清晰。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 40px' : '32px 48px';
        const list = chunks(c.note).slice(0, 2);
        while (list.length < 2) list.push(list.length ? '' : c.subtitle || c.footer || '');
        const cards = [null, ...list].map((x, i) => {
          if (i === 0) {
            return `<div style="flex:1;background:#fff;border-radius:14px;padding:${s ? '20px 22px' : '14px 18px'};border-top:5px solid #2563EB;box-shadow:0 8px 20px rgba(30,58,138,.07);display:flex;flex-direction:column;justify-content:center">
              <div style="font-size:${s ? 15 : 12}px;color:#64748B">${esc(c.statLabel)}</div>
              <div class="mono" style="font-size:${s ? 40 : 34}px;font-weight:900;color:#1E3A8A;line-height:1.15;margin-top:4px">${esc(c.statValue)}</div>
            </div>`;
          }
          const { label, value } = chunkPair(x);
          return `<div style="flex:1;background:#fff;border-radius:14px;padding:${s ? '20px 22px' : '14px 18px'};border-top:5px solid ${i === 1 ? '#0EA5E9' : '#6366F1'};box-shadow:0 8px 20px rgba(30,58,138,.07);display:flex;flex-direction:column;justify-content:center">
            <div style="font-size:${s ? 15 : 12}px;color:#64748B;line-height:1.4">${esc(label)}</div>
            ${value ? `<div class="mono" style="font-size:${s ? 30 : 24}px;font-weight:800;color:#0F172A;line-height:1.2;margin-top:4px">${esc(value)}</div>` : ''}
          </div>`;
        }).join('');
        return doc(
          o,
          `.canvas{background:#F1F5FB;--hl:#2563EB}`,
          `<div style="position:absolute;inset:0;color:#0F172A;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 17 : 15}px;font-weight:800;color:#2563EB;letter-spacing:2px">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 14 : 12}px;color:#7C8BA1">${esc(c.meta)}</span></div>
            <div style="margin-top:${s ? 14 : 6}px">
              <div style="font-size:${s ? 46 : 42}px;font-weight:900;line-height:1.16;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>
              ${c.subtitle ? `<div style="margin-top:6px;font-size:${s ? 22 : 18}px;color:#475569;font-weight:600">${hl(c.subtitle, c.highlight)}</div>` : ''}
            </div>
            <div style="display:flex;flex-direction:${s ? 'column' : 'row'};gap:${s ? 14 : 16}px;margin-top:${s ? 16 : 10}px">${cards}</div>
            ${c.footer ? `<div style="font-size:${s ? 15 : 13}px;color:#64748B;margin-top:${s ? 10 : 6}px">${esc(c.footer)}</div>` : ''}
          </div>`
        );
      },
    },
    {
      id: '06',
      name: '环形进度仪表',
      desc: '深蓝底 + 青色环形进度 + 居中核心数字，完成率、占比类主题很抓眼。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '46px 46px' : '36px 54px';
        const raw = parseFloat(String(c.statValue).replace(/[^\d.]/g, ''));
        let pct = 0.8;
        if (Number.isFinite(raw)) {
          if (String(c.statValue).includes('%')) pct = raw / 100;
          else if (raw <= 1) pct = raw;
          else if (raw <= 100) pct = raw / 100;
          else pct = 0.82;
        }
        pct = Math.max(0.16, Math.min(0.92, pct));
        const C = 2 * Math.PI * 42;
        const size = s ? 200 : 168;
        const ring = `<div style="position:relative;width:${size}px;height:${size}px;flex:none">
          <svg viewBox="0 0 100 100" width="${size}" height="${size}"><circle cx="50" cy="50" r="42" fill="none" stroke="rgba(34,211,238,.16)" stroke-width="9"/><circle cx="50" cy="50" r="42" fill="none" stroke="#22D3EE" stroke-width="9" stroke-linecap="round" stroke-dasharray="${(C * pct).toFixed(1)} ${C.toFixed(1)}" transform="rotate(-90 50 50)"/></svg>
          <div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center">
            <div class="mono" style="font-size:${s ? 40 : 34}px;font-weight:900;color:#E0F7FF;letter-spacing:-1px">${esc(c.statValue)}</div>
            <div style="font-size:${s ? 14 : 12}px;color:#7FA6C8;margin-top:2px">${esc(c.statLabel)}</div>
          </div>
        </div>`;
        return doc(
          o,
          `.canvas{background:#0A1226;--hl:#22D3EE}`,
          `<div style="position:absolute;inset:0;color:#fff;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="position:absolute;left:-120px;bottom:-160px;width:420px;height:420px;border-radius:50%;background:radial-gradient(circle,rgba(34,211,238,.16),rgba(34,211,238,0) 70%)"></div>
            <div style="position:relative;display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 17 : 15}px;font-weight:800;color:#67E8F9;letter-spacing:2px">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 14 : 12}px;color:#6E86AD">${esc(c.meta)}</span></div>
            <div style="position:relative;display:flex;flex-direction:${s ? 'column' : 'row'};align-items:center;gap:${s ? 26 : 44}px;flex:1;justify-content:center">
              <div style="flex:1"><div style="font-size:${s ? 52 : 46}px;font-weight:900;line-height:1.16;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>${c.subtitle ? `<div style="margin-top:${s ? 12 : 10}px;font-size:${s ? 24 : 21}px;color:#A9C7E6;font-weight:600;line-height:1.4">${hl(c.subtitle, c.highlight)}</div>` : ''}${c.note ? `<div class="mono" style="margin-top:8px;font-size:${s ? 14 : 12}px;color:#7FA6C8">${esc(c.note)}</div>` : ''}</div>
              ${ring}
            </div>
            <div style="position:relative;font-size:${s ? 15 : 14}px;color:#8BA9C9;border-top:1px solid rgba(255,255,255,.1);padding-top:10px">${esc(c.footer)}</div>
          </div>`
        );
      },
    },
  ],
};
