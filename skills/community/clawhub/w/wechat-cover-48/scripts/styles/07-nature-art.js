// 37–42 自然艺术：水墨、宣纸印章、水彩、森林、海浪、星空，气质与情绪优先。
const { doc, esc, hl } = require('../kit');

module.exports = {
  category: '自然艺术',
  styles: [
    {
      id: '37',
      name: '水墨留白',
      desc: '米白宣纸 + 淡墨圆晕 + 楷体大字 + 朱红点睛，东方留白意境，文化深度选题首选。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '46px 42px' : '34px 52px';
        return doc(
          o,
          `.canvas{background:#F7F4EC;--hl:#A62626;color:#1C1C1C}`,
          `<div style="position:absolute;inset:0;overflow:hidden">
            <div style="position:absolute;right:${s ? '-90px' : '-40px'};top:${s ? '10px' : '-70px'};width:${s ? 360 : 380}px;height:${s ? 360 : 380}px;border-radius:50%;background:radial-gradient(circle,rgba(40,40,40,.13) 0%,rgba(40,40,40,.06) 46%,rgba(40,40,40,0) 70%)"></div>
            <div style="position:absolute;right:${s ? '90px' : '150px'};bottom:${s ? '70px' : '30px'};width:180px;height:70px;border-radius:50%;background:radial-gradient(circle,rgba(40,40,40,.08),rgba(40,40,40,0) 70%)"></div>
            <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:center"><span class="kai" style="font-size:${s ? 19 : 17}px;letter-spacing:3px;color:#4A4A4A">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#8A867C">${esc(c.meta)}</span></div>
              <div style="flex:1;display:flex;flex-direction:column;justify-content:center;max-width:${s ? '100%' : '74%'}">
                <div class="kai" style="font-size:${s ? 60 : 56}px;font-weight:900;line-height:1.18;letter-spacing:2px">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div class="kai" style="margin-top:${s ? 14 : 10}px;font-size:${s ? 27 : 24}px;font-weight:700;color:#464646;line-height:1.45">${hl(c.subtitle, c.highlight)}</div>` : ''}
              </div>
              <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:18px">
                <div class="kai" style="font-size:${s ? 16 : 15}px;color:#55524A;line-height:1.55">${esc(c.note)}<br>${esc(c.footer)}</div>
                <div style="text-align:right"><div class="kai" style="font-size:${s ? 14 : 13}px;color:#7A766C">${esc(c.statLabel)}</div><div class="kai" style="font-size:${s ? 32 : 30}px;font-weight:900;color:#A62626;line-height:1.15">${esc(c.statValue)}</div></div>
              </div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '38',
      name: '宣纸印章',
      desc: '暖黄宣纸 + 细线框 + 竖排朱红印章，典雅考究，适合历史、文化与品牌故事。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '42px 38px' : '30px 46px';
        const sealText = (c.statLabel || '印记').slice(0, 4);
        return doc(
          o,
          `.canvas{background:#F2E8D5;--hl:#9E2A2B;color:#2B2318}`,
          `<div style="position:absolute;inset:${s ? 18 : 14}px;border:1px solid rgba(120,84,52,.45)"></div>
          <div style="position:absolute;inset:${s ? 24 : 20}px;border:1px solid rgba(120,84,52,.22)"></div>
          <div style="position:absolute;right:${s ? '30px' : '38px'};top:${s ? '30px' : '28px'};width:${s ? 46 : 50}px;height:${s ? 108 : 112}px;background:#B3261E;color:#F9EFE0;display:flex;align-items:center;justify-content:center;border-radius:4px;box-shadow:inset 0 0 0 2px rgba(255,255,255,.35);writing-mode:vertical-rl;text-orientation:upright;letter-spacing:4px;font-family:'Songti SC',serif;font-size:${s ? 21 : 22}px;font-weight:900">${esc(sealText)}</div>
          <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:center;max-width:72%"><span class="serif" style="font-size:${s ? 19 : 17}px;font-weight:900;letter-spacing:3px;color:#6B4B2A">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 12 : 11}px;color:#8A6C4A">${esc(c.meta)}</span></div>
            <div style="flex:1;display:flex;flex-direction:column;justify-content:center;max-width:${s ? '82%' : '78%'};padding:${s ? '10px 0' : '0'}">
              <div class="serif" style="font-size:${s ? 58 : 54}px;font-weight:900;line-height:1.14;letter-spacing:0px">${hl(c.title, c.highlight)}</div>
              ${c.subtitle ? `<div class="serif" style="margin-top:${s ? 14 : 10}px;font-size:${s ? 26 : 23}px;font-weight:700;color:#4A3A28;line-height:1.45">${hl(c.subtitle, c.highlight)}</div>` : ''}
            </div>
            <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:16px;border-top:1px solid rgba(120,84,52,.35);padding-top:10px">
              <div class="serif" style="font-size:${s ? 15 : 14}px;color:#5A4A38;line-height:1.55">${esc(c.note)}<br>${esc(c.footer)}</div>
              <div style="text-align:right"><div class="serif" style="font-size:${s ? 13 : 12}px;color:#7A6450">${esc(c.statLabel)}</div><div class="mono" style="font-size:${s ? 30 : 28}px;font-weight:900;color:#2B2318;line-height:1.15">${esc(c.statValue)}</div></div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '39',
      name: '水彩晕染',
      desc: '白底上粉黄蓝柔焦水彩晕染 + 衬线大字，温柔清透，适合成长、生活与人物。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 42px' : '32px 50px';
        return doc(
          o,
          `.canvas{background:#FFFDFB;--hl:#E64980;color:#2A2440}`,
          `<div style="position:absolute;inset:0;overflow:hidden">
            <div style="position:absolute;left:-100px;top:-110px;width:400px;height:400px;border-radius:50%;background:radial-gradient(circle,rgba(255,201,222,.75),rgba(255,201,222,0) 68%);filter:blur(12px)"></div>
            <div style="position:absolute;right:-90px;bottom:-110px;width:380px;height:380px;border-radius:50%;background:radial-gradient(circle,rgba(184,224,255,.75),rgba(184,224,255,0) 68%);filter:blur(12px)"></div>
            <div style="position:absolute;left:38%;top:42%;width:280px;height:280px;border-radius:50%;background:radial-gradient(circle,rgba(255,231,168,.65),rgba(255,231,168,0) 68%);filter:blur(16px)"></div>
            <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:center"><span class="serif" style="font-size:${s ? 17 : 15}px;font-weight:900;letter-spacing:2px;color:#6B5A86">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#8C82A0">${esc(c.meta)}</span></div>
              <div style="flex:1;display:flex;flex-direction:column;justify-content:center">
                <div class="serif" style="font-size:${s ? 58 : 54}px;font-weight:900;line-height:1.16;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div class="serif" style="margin-top:${s ? 14 : 10}px;font-size:${s ? 26 : 23}px;font-weight:700;color:#4B4260;line-height:1.45">${hl(c.subtitle, c.highlight)}</div>` : ''}
              </div>
              <div style="display:flex;justify-content:space-between;align-items:center;gap:16px">
                <div style="background:rgba(255,255,255,.62);border:1px solid rgba(255,255,255,.9);border-radius:999px;padding:${s ? '8px 18px' : '6px 16px'};box-shadow:0 8px 22px rgba(120,90,140,.12)"><span class="serif" style="font-size:${s ? 14 : 12}px;font-weight:800;color:#6B5A86">${esc(c.statLabel)} </span><span class="mono" style="font-size:${s ? 26 : 22}px;font-weight:900;color:#2A2440">${esc(c.statValue)}</span></div>
                <div style="text-align:right;font-size:${s ? 14 : 12}px;color:#6B6080;line-height:1.55;max-width:${s ? '54%' : '52%'}"><div>${esc(c.note)}</div><div>${esc(c.footer)}</div></div>
              </div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '40',
      name: '森林纸纹',
      desc: '米色纸底 + 森林绿 + 手绘枝叶线条，自然沉稳，适合可持续、组织与长期主义话题。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 40px' : '32px 50px';
        const leaf = `<svg style="position:absolute;right:${s ? '18px' : '26px'};top:${s ? '18px' : '14px'}" width="${s ? 120 : 150}" height="${s ? 120 : 150}" viewBox="0 0 150 150" fill="none"><path d="M132 14 C86 20 58 44 50 86 C84 80 118 56 132 14 Z" fill="#2F6B4F" opacity=".18"/><path d="M132 14 C86 20 58 44 50 86" stroke="#2F6B4F" stroke-width="3" stroke-linecap="round"/><path d="M96 38 C78 34 62 36 48 46 M108 28 C92 22 76 22 62 28" stroke="#2F6B4F" stroke-width="2.2" stroke-linecap="round" opacity=".65"/></svg>
          <svg style="position:absolute;left:${s ? '14px' : '22px'};bottom:${s ? '60px' : '40px'}" width="${s ? 100 : 120}" height="${s ? 100 : 120}" viewBox="0 0 120 120" fill="none"><path d="M10 110 C34 78 58 58 96 40 C72 74 50 96 10 110 Z" fill="#2F6B4F" opacity=".14"/><path d="M10 110 C34 78 58 58 96 40" stroke="#2F6B4F" stroke-width="3" stroke-linecap="round"/></svg>`;
        return doc(
          o,
          `.canvas{background:#F4F1E4;--hl:#D97706;color:#1F4D3A}`,
          `<div style="position:absolute;inset:0;background-image:repeating-linear-gradient(0deg,rgba(60,90,60,.025) 0 2px,transparent 2px 5px)"></div>${leaf}
          <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:center;max-width:66%"><span style="font-size:${s ? 16 : 14}px;font-weight:800;letter-spacing:2px;color:#1F4D3A">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 12 : 11}px;color:#6B806F">${esc(c.meta)}</span></div>
            <div style="flex:1;display:flex;flex-direction:column;justify-content:center;max-width:${s ? '100%' : '82%'}">
              <div class="serif" style="font-size:${s ? 58 : 54}px;font-weight:900;line-height:1.14;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>
              ${c.subtitle ? `<div style="margin-top:${s ? 14 : 10}px;font-size:${s ? 25 : 22}px;font-weight:700;color:#3A6650;line-height:1.42">${hl(c.subtitle, c.highlight)}</div>` : ''}
            </div>
            <div style="display:flex;justify-content:space-between;align-items:center;gap:16px">
              <div style="background:#1F4D3A;color:#F7F4E8;border-radius:12px;padding:${s ? '10px 18px' : '7px 16px'}"><span style="font-size:${s ? 13 : 12}px;opacity:.85">${esc(c.statLabel)} </span><span class="mono" style="font-size:${s ? 27 : 23}px;font-weight:900">${esc(c.statValue)}</span></div>
              <div style="text-align:right;font-size:${s ? 14 : 12}px;color:#52705F;line-height:1.55;max-width:${s ? '54%' : '52%'}"><div>${esc(c.note)}</div><div>${esc(c.footer)}</div></div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '41',
      name: '海洋波浪',
      desc: '浅蓝到深海渐变 + 多层波浪弧线 + 珊瑚黄点睛，开阔清爽，适合趋势与全球化话题。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 42px' : '32px 50px';
        const waves = `<svg style="position:absolute;left:0;right:0;bottom:0;width:100%;height:${s ? 170 : 130}px" viewBox="0 0 900 130" preserveAspectRatio="none"><path d="M0 46 C150 8 300 72 450 42 C600 12 750 64 900 30 L900 130 L0 130 Z" fill="rgba(125,211,252,.22)"/><path d="M0 72 C170 36 330 96 500 64 C650 38 780 88 900 60 L900 130 L0 130 Z" fill="rgba(56,189,248,.30)"/><path d="M0 98 C150 72 320 118 480 92 C640 70 780 112 900 88 L900 130 L0 130 Z" fill="rgba(2,132,199,.42)"/></svg>`;
        return doc(
          o,
          `.canvas{background:linear-gradient(180deg,#E0F7FF 0%,#7CCBF0 46%,#0C6E99 100%);--hl:#FFE066;color:#063B55}`,
          `<div style="position:absolute;inset:0;overflow:hidden">
            <div style="position:absolute;right:${s ? '40px' : '80px'};top:${s ? '40px' : '26px'};width:${s ? 96 : 110}px;height:${s ? 96 : 110}px;border-radius:50%;background:radial-gradient(circle,#FFF3B0 0%,rgba(255,243,176,.25) 62%,rgba(255,243,176,0) 72%)"></div>
            ${waves}
            <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:center;max-width:72%"><span style="font-size:${s ? 16 : 14}px;font-weight:800;letter-spacing:2px;color:#07587C">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 12 : 11}px;color:#2F7DA3">${esc(c.meta)}</span></div>
              <div style="flex:1;display:flex;flex-direction:column;justify-content:center">
                <div style="font-size:${s ? 58 : 54}px;font-weight:900;line-height:1.12;letter-spacing:-1.5px;color:#05324B;text-shadow:0 2px 16px rgba(255,255,255,.4)">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div style="margin-top:${s ? 14 : 10}px;font-size:${s ? 26 : 23}px;font-weight:700;color:#0A4E70;line-height:1.42">${hl(c.subtitle, c.highlight)}</div>` : ''}
              </div>
              <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:16px;color:#F2FBFF">
                <div style="font-size:${s ? 14 : 13}px;line-height:1.55;color:#E3F6FF">${esc(c.note)}<br>${esc(c.footer)}</div>
                <div style="text-align:right"><div style="font-size:${s ? 12 : 11}px;color:#CDEBFA">${esc(c.statLabel)}</div><div class="mono" style="font-size:${s ? 40 : 36}px;font-weight:900;color:#FFE066;line-height:1.1;text-shadow:0 2px 12px rgba(0,40,70,.35)">${esc(c.statValue)}</div></div>
              </div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '42',
      name: '星空银河',
      desc: '深夜紫黑 + 星点与星云 + 发光数字，浪漫宏大，适合愿景、长期趋势与年度主题。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 42px' : '32px 50px';
        let seed = 2026;
        const rnd = () => {
          seed = (seed * 9301 + 49297) % 233280;
          return seed / 233280;
        };
        let stars = '';
        for (let i = 0; i < 70; i++) {
          const x = (rnd() * 900).toFixed(1);
          const y = (rnd() * 383).toFixed(1);
          const r = (0.6 + rnd() * 1.6).toFixed(1);
          const op = (0.3 + rnd() * 0.7).toFixed(2);
          stars += `<circle cx="${x}" cy="${y}" r="${r}" fill="#fff" opacity="${op}"/>`;
        }
        return doc(
          o,
          `.canvas{background:radial-gradient(circle at 75% 20%,#2B1B6B 0%,#0E1038 42%,#060818 100%);--hl:#FDE68A;color:#F5F7FF}`,
          `<div style="position:absolute;inset:0;overflow:hidden">
            <svg viewBox="0 0 900 383" preserveAspectRatio="xMidYMid slice" style="position:absolute;inset:0;width:100%;height:100%">${stars}</svg>
            <div style="position:absolute;right:-80px;top:-100px;width:360px;height:360px;border-radius:50%;background:radial-gradient(circle,rgba(139,92,246,.35),rgba(139,92,246,0) 68%)"></div>
            <div style="position:absolute;left:-100px;bottom:-140px;width:380px;height:380px;border-radius:50%;background:radial-gradient(circle,rgba(56,189,248,.24),rgba(56,189,248,0) 68%)"></div>
            <div style="position:absolute;right:${s ? '54px' : '90px'};top:${s ? '56px' : '34px'};width:${s ? 74 : 64}px;height:${s ? 74 : 64}px;border-radius:50%;box-shadow:inset -14px 8px 0 0 #FDE68A;transform:rotate(-18deg);opacity:.9"></div>
            <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:center;max-width:70%"><span style="font-size:${s ? 16 : 14}px;font-weight:800;letter-spacing:2px;color:#C4B5FD">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 12 : 11}px;color:#9CA3D8">${esc(c.meta)}</span></div>
              <div style="flex:1;display:flex;flex-direction:column;justify-content:center">
                <div style="font-size:${s ? 58 : 54}px;font-weight:900;line-height:1.12;letter-spacing:-1.5px;text-shadow:0 0 30px rgba(167,139,250,.35)">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div style="margin-top:${s ? 14 : 10}px;font-size:${s ? 26 : 23}px;font-weight:600;color:#D9DBFF;line-height:1.42">${hl(c.subtitle, c.highlight)}</div>` : ''}
              </div>
              <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:16px;border-top:1px solid rgba(255,255,255,.14);padding-top:10px">
                <div style="font-size:${s ? 14 : 13}px;color:#B8BCEB;line-height:1.55">${esc(c.note)}<br>${esc(c.footer)}</div>
                <div style="text-align:right"><div style="font-size:${s ? 12 : 11}px;color:#A5A9DC">${esc(c.statLabel)}</div><div class="mono" style="font-size:${s ? 40 : 36}px;font-weight:900;color:#FDE68A;line-height:1.1;text-shadow:0 0 18px rgba(253,230,138,.4)">${esc(c.statValue)}</div></div>
              </div>
            </div>
          </div>`
        );
      },
    },
  ],
};
