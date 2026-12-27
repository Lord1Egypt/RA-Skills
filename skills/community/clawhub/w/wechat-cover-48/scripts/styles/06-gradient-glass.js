// 31–36 渐变玻璃：紫渐变、玻璃拟态、极光、日落、薄荷、深海，现代 SaaS / AI 调性。
const { doc, esc, hl } = require('../kit');

module.exports = {
  category: '渐变玻璃',
  styles: [
    {
      id: '31',
      name: '紫色渐变',
      desc: '紫色到蓝色渐变 + 青色高亮数字 + 玻璃胶囊，未来 AI 科技感最强。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 42px' : '32px 50px';
        return doc(
          o,
          `.canvas{background:linear-gradient(120deg,#4C1D95 0%,#7C3AED 52%,#2563EB 100%);--hl:#67E8F9;color:#fff}`,
          `<div style="position:absolute;inset:0">
            <div style="position:absolute;right:-90px;top:-120px;width:400px;height:400px;border-radius:50%;background:rgba(255,255,255,.10)"></div>
            <div style="position:absolute;left:46%;bottom:-170px;width:340px;height:340px;border-radius:50%;background:rgba(34,211,238,.16)"></div>
            <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 16 : 14}px;letter-spacing:2px;color:#DDD6FE;font-weight:700">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#C4B5FD">${esc(c.meta)}</span></div>
              <div style="flex:1;display:flex;flex-direction:column;justify-content:center">
                <div style="font-size:${s ? 56 : 52}px;font-weight:900;line-height:1.1;letter-spacing:-2px">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div style="margin-top:${s ? 14 : 12}px;display:inline-flex;align-self:flex-start;align-items:center;background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.28);border-radius:999px;padding:${s ? '8px 18px' : '6px 18px'};font-size:${s ? 23 : 21}px;font-weight:700;line-height:1.3">${hl(c.subtitle, c.highlight)}</div>` : ''}
              </div>
              <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:16px">
                <div style="font-size:${s ? 15 : 14}px;color:#DDD6FE;line-height:1.5">${esc(c.note)}<br>${esc(c.footer)}</div>
                <div style="text-align:right"><div style="font-size:${s ? 12 : 11}px;color:#C4B5FD">${esc(c.statLabel)}</div><div class="mono" style="font-size:${s ? 36 : 32}px;font-weight:900;color:#67E8F9;line-height:1.1">${esc(c.statValue)}</div></div>
              </div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '32',
      name: '玻璃拟态',
      desc: '薄荷到淡紫渐变 + 半透明毛玻璃卡片，清爽现代科技感，适合产品与 SaaS 选题。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '42px 36px' : '30px 44px';
        const glass = 'background:rgba(255,255,255,.42);border:1px solid rgba(255,255,255,.75);box-shadow:0 14px 34px rgba(80,70,140,.12);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px)';
        return doc(
          o,
          `.canvas{background:linear-gradient(135deg,#B8F2E6 0%,#D7C4FF 55%,#FDE2FF 100%);--hl:#6D28D9;color:#1B2440}`,
          `<div style="position:absolute;inset:0">
            <div style="position:absolute;left:-80px;top:-100px;width:300px;height:300px;border-radius:50%;background:rgba(255,255,255,.35)"></div>
            <div style="position:absolute;right:-70px;bottom:-90px;width:280px;height:280px;border-radius:50%;background:rgba(147,197,253,.30)"></div>
            <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 15 : 13}px;font-weight:800;letter-spacing:2px;color:#4C3A85">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 12 : 11}px;color:#6E6391">${esc(c.meta)}</span></div>
              <div style="${glass};border-radius:20px;padding:${s ? '22px 24px' : '16px 24px'};margin:${s ? '14px 0' : '6px 0'}">
                <div style="font-size:${s ? 50 : 44}px;font-weight:900;line-height:1.14;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div style="margin-top:8px;font-size:${s ? 23 : 20}px;font-weight:700;color:#3F3563">${hl(c.subtitle, c.highlight)}</div>` : ''}
              </div>
              <div style="display:flex;justify-content:space-between;align-items:center;gap:16px">
                <div style="${glass};border-radius:14px;padding:${s ? '10px 18px' : '7px 16px'};"><span style="font-size:${s ? 13 : 12}px;font-weight:700;color:#4C3A85">${esc(c.statLabel)} </span><span class="mono" style="font-size:${s ? 28 : 24}px;font-weight:900;color:#1B2440">${esc(c.statValue)}</span></div>
                <div style="text-align:right;font-size:${s ? 14 : 12}px;color:#4F456E;line-height:1.55;max-width:${s ? '54%' : '50%'}"><div>${esc(c.note)}</div><div>${esc(c.footer)}</div></div>
              </div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '33',
      name: '极光流体',
      desc: '暗底上柔焦的绿紫极光色团，神秘高级，适合 AI、未来趋势与深度长文。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 42px' : '32px 50px';
        return doc(
          o,
          `.canvas{background:#050816;--hl:#8AF7C8;color:#fff}`,
          `<div style="position:absolute;inset:0;overflow:hidden">
            <div style="position:absolute;left:-90px;top:-120px;width:420px;height:420px;border-radius:50%;background:#10B981;filter:blur(90px);opacity:.5"></div>
            <div style="position:absolute;right:-110px;top:-40px;width:390px;height:390px;border-radius:50%;background:#7C3AED;filter:blur(95px);opacity:.55"></div>
            <div style="position:absolute;left:28%;bottom:-180px;width:420px;height:340px;border-radius:50%;background:#06B6D4;filter:blur(100px);opacity:.45"></div>
            <div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 50%,transparent 30%,rgba(5,8,22,.55) 100%)"></div>
          </div>
          <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 16 : 14}px;font-weight:800;letter-spacing:2px;color:#C7D2FE">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#93C5FD">${esc(c.meta)}</span></div>
            <div style="flex:1;display:flex;flex-direction:column;justify-content:center">
              <div style="font-size:${s ? 56 : 52}px;font-weight:900;line-height:1.12;letter-spacing:-1px;text-shadow:0 0 30px rgba(138,247,200,.25)">${hl(c.title, c.highlight)}</div>
              ${c.subtitle ? `<div style="margin-top:${s ? 14 : 10}px;font-size:${s ? 25 : 22}px;font-weight:600;color:#D7E3FF;line-height:1.4">${hl(c.subtitle, c.highlight)}</div>` : ''}
            </div>
            <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:16px">
              <div style="font-size:${s ? 14 : 13}px;color:#B4C2E8;line-height:1.55">${esc(c.note)}<br>${esc(c.footer)}</div>
              <div style="text-align:right"><div style="font-size:${s ? 12 : 11}px;color:#A5B4FC">${esc(c.statLabel)}</div><div class="mono" style="font-size:${s ? 38 : 34}px;font-weight:900;color:#8AF7C8;line-height:1.1;text-shadow:0 0 18px rgba(138,247,200,.4)">${esc(c.statValue)}</div></div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '34',
      name: '日落橙紫',
      desc: '橙粉紫日落渐变 + 暖色光晕太阳，情绪饱满，适合故事、复盘与年度总结。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 42px' : '32px 50px';
        return doc(
          o,
          `.canvas{background:linear-gradient(150deg,#FF9A5A 0%,#FF5E8A 46%,#6D28D9 100%);--hl:#FFE28A;color:#fff}`,
          `<div style="position:absolute;inset:0">
            <div style="position:absolute;right:${s ? '34px' : '54px'};top:${s ? '34px' : '26px'};width:${s ? 150 : 130}px;height:${s ? 150 : 130}px;border-radius:50%;background:radial-gradient(circle,#FFE9B0 0%,rgba(255,233,176,.35) 55%,rgba(255,233,176,0) 72%)"></div>
            <div style="position:absolute;left:-80px;bottom:-120px;width:340px;height:340px;border-radius:50%;background:rgba(255,255,255,.12)"></div>
            <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:center;max-width:70%"><span style="font-size:${s ? 16 : 14}px;font-weight:800;letter-spacing:2px">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 12 : 11}px;color:rgba(255,255,255,.82)">${esc(c.meta)}</span></div>
              <div style="flex:1;display:flex;flex-direction:column;justify-content:center">
                <div style="font-size:${s ? 56 : 52}px;font-weight:900;line-height:1.12;letter-spacing:-1px;text-shadow:0 3px 18px rgba(80,20,60,.25)">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div style="margin-top:${s ? 14 : 10}px;font-size:${s ? 25 : 22}px;font-weight:600;color:#FFF0E6;line-height:1.42">${hl(c.subtitle, c.highlight)}</div>` : ''}
              </div>
              <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:16px;border-top:1px solid rgba(255,255,255,.3);padding-top:10px">
                <div style="font-size:${s ? 14 : 13}px;color:#FFE9DE;line-height:1.55">${esc(c.note)}<br>${esc(c.footer)}</div>
                <div style="text-align:right"><div style="font-size:${s ? 12 : 11}px;color:#FFE2D2">${esc(c.statLabel)}</div><div class="mono" style="font-size:${s ? 38 : 34}px;font-weight:900;line-height:1.1">${esc(c.statValue)}</div></div>
              </div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '35',
      name: '薄荷清爽',
      desc: '薄荷绿浅色渐变 + 深青文字 + 白色圆角卡片，干净轻盈，适合效率与工具类文章。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '42px 38px' : '30px 48px';
        return doc(
          o,
          `.canvas{background:linear-gradient(135deg,#E6FCF5 0%,#C3FAE8 100%);--hl:#0CA678;color:#0B3B36}`,
          `<div style="position:absolute;inset:0">
            <div style="position:absolute;right:-70px;top:-80px;width:260px;height:260px;border-radius:50%;background:rgba(255,255,255,.55)"></div>
            <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 15 : 13}px;font-weight:800;letter-spacing:2px;color:#0B7A5E">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 12 : 11}px;color:#4F8F80">${esc(c.meta)}</span></div>
              <div style="flex:1;display:flex;flex-direction:column;justify-content:center">
                <div style="font-size:${s ? 56 : 52}px;font-weight:900;line-height:1.12;letter-spacing:-1.5px">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div style="margin-top:${s ? 14 : 10}px;font-size:${s ? 25 : 22}px;font-weight:700;color:#1B5E52;line-height:1.4">${hl(c.subtitle, c.highlight)}</div>` : ''}
              </div>
              <div style="display:flex;justify-content:space-between;align-items:center;gap:16px">
                <div style="background:#0B5A4A;color:#fff;border-radius:16px;padding:${s ? '10px 20px' : '8px 18px'};box-shadow:0 10px 22px rgba(11,90,74,.22)"><span style="font-size:${s ? 13 : 12}px;opacity:.85">${esc(c.statLabel)} </span><span class="mono" style="font-size:${s ? 28 : 24}px;font-weight:900">${esc(c.statValue)}</span></div>
                <div style="text-align:right;font-size:${s ? 14 : 12}px;color:#2B6A5C;line-height:1.55;max-width:${s ? '54%' : '52%'}"><div>${esc(c.note)}</div><div>${esc(c.footer)}</div></div>
              </div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '36',
      name: '深海蓝紫',
      desc: '深海蓝到靛紫渐变 + 光柱水泡 + 青色数字，沉静通透，适合架构与安全类主题。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 42px' : '32px 50px';
        const bubbles = `<div style="position:absolute;right:${s ? '52px' : '80px'};top:${s ? '78px' : '54px'};width:22px;height:22px;border-radius:50%;border:2px solid rgba(125,211,252,.5)"></div><div style="position:absolute;right:${s ? '130px' : '170px'};top:${s ? '120px' : '96px'};width:12px;height:12px;border-radius:50%;border:2px solid rgba(125,211,252,.4)"></div><div style="position:absolute;left:${s ? '44px' : '70px'};bottom:${s ? '120px' : '86px'};width:26px;height:26px;border-radius:50%;border:2px solid rgba(125,211,252,.35)"></div>`;
        return doc(
          o,
          `.canvas{background:linear-gradient(165deg,#041C3B 0%,#0B2A5B 48%,#1B2A8C 100%);--hl:#7DD3FC;color:#EAF4FF}`,
          `<div style="position:absolute;inset:0">
            <div style="position:absolute;left:18%;top:-30%;width:26%;height:150%;background:linear-gradient(180deg,rgba(56,189,248,.18),rgba(56,189,248,0));transform:rotate(18deg);filter:blur(6px)"></div>
            <div style="position:absolute;left:56%;top:-30%;width:12%;height:150%;background:linear-gradient(180deg,rgba(125,211,252,.14),rgba(125,211,252,0));transform:rotate(-14deg);filter:blur(6px)"></div>
            ${bubbles}
            <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 16 : 14}px;font-weight:800;letter-spacing:2px;color:#7DD3FC">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#8FB7E8">${esc(c.meta)}</span></div>
              <div style="flex:1;display:flex;flex-direction:column;justify-content:center">
                <div style="font-size:${s ? 56 : 52}px;font-weight:900;line-height:1.12;letter-spacing:-1px;text-shadow:0 4px 24px rgba(4,20,50,.4)">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div style="margin-top:${s ? 14 : 10}px;font-size:${s ? 25 : 22}px;font-weight:600;color:#C7E2FF;line-height:1.4">${hl(c.subtitle, c.highlight)}</div>` : ''}
              </div>
              <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:16px;border-top:1px solid rgba(125,211,252,.24);padding-top:10px">
                <div style="font-size:${s ? 14 : 13}px;color:#B6D2F2;line-height:1.55">${esc(c.note)}<br>${esc(c.footer)}</div>
                <div style="text-align:right"><div style="font-size:${s ? 12 : 11}px;color:#8FB7E8">${esc(c.statLabel)}</div><div class="mono" style="font-size:${s ? 38 : 34}px;font-weight:900;color:#7DD3FC;line-height:1.1">${esc(c.statValue)}</div></div>
              </div>
            </div>
          </div>`
        );
      },
    },
  ],
};
