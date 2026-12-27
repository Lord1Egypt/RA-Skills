// 19–24 撞色潮流：高饱和对撞色、分栏、波普、赛道条纹，主打点击与传播。
const { doc, esc, hl } = require('../kit');

module.exports = {
  category: '撞色潮流',
  styles: [
    {
      id: '19',
      name: '黄黑撞色',
      desc: '高饱和黄 + 黑块对撞，超大数字 + 疑问式标题，点击欲最强，适合传播爆款。',
      render(c, o) {
        const s = o.sq;
        const left = `<div style="${s ? 'padding:34px 40px;border-bottom:6px solid #111' : 'width:58%;padding:34px 46px;border-right:6px solid #111'};display:flex;flex-direction:column;justify-content:space-between;background:#FFD43B;color:#111">
          <div style="display:flex;justify-content:space-between;align-items:center"><span style="background:#111;color:#FFD43B;font-size:${s ? 14 : 13}px;font-weight:800;padding:5px 12px;letter-spacing:1px">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 12 : 11}px;color:#6B5600">${esc(c.meta)}</span></div>
          <div style="margin:${s ? '18px 0 14px' : '10px 0 8px'}"><div style="font-size:${s ? 58 : 60}px;line-height:1.08;font-weight:900;letter-spacing:-2px">${hl(c.title, c.highlight)}</div>${c.subtitle ? `<div style="font-size:${s ? 26 : 25}px;line-height:1.3;font-weight:800;margin-top:10px;color:#3B2F00">${hl(c.subtitle, c.highlight)}</div>` : ''}</div>
          <div style="font-size:${s ? 15 : 13}px;font-weight:600;color:#4A3B00;border-top:2px solid #111;padding-top:8px">${esc(c.footer || c.note)}</div>
        </div>`;
        const right = `<div style="${s ? 'flex:1;padding:24px 40px' : 'width:42%;padding:32px 38px'};background:#111;color:#fff;display:flex;flex-direction:column;justify-content:space-between">
          <div style="font-size:${s ? 15 : 13}px;color:#A6A6A6;letter-spacing:1px">${esc(c.statLabel)}</div>
          <div class="mono" style="font-size:${s ? 78 : 84}px;line-height:0.95;font-weight:900;color:#5BE49B;letter-spacing:-4px;white-space:nowrap">${esc(c.statValue)}</div>
          <div style="font-size:${s ? 16 : 14}px;line-height:1.55;color:#D9D9D9">${esc(c.note)}</div>
        </div>`;
        return doc(
          o,
          `.canvas{background:#FFD43B;--hl:#E07500}`,
          `<div style="position:absolute;inset:0;display:flex;flex-direction:${s ? 'column' : 'row'}">${left}${right}</div>`
        );
      },
    },
    {
      id: '20',
      name: '红色头条',
      desc: '红底白字 + 黑条压边 + 黄色数据，冲突感最强，适合追热点与强观点标题。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 42px' : '32px 52px';
        return doc(
          o,
          `.canvas{background:#E11D2E;--hl:#FFE066;color:#fff}`,
          `<div style="position:absolute;inset:0;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 16 : 14}px;font-weight:800;letter-spacing:2px;background:#fff;color:#E11D2E;padding:3px 10px">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#FFD0D5">${esc(c.meta)}</span></div>
            <div style="flex:1;display:flex;flex-direction:column;justify-content:center">
              <div style="font-size:${s ? 58 : 58}px;font-weight:900;line-height:1.12;letter-spacing:-2px;text-shadow:3px 3px 0 rgba(0,0,0,.18)">${hl(c.title, c.highlight)}</div>
              ${c.subtitle ? `<div style="margin-top:${s ? 14 : 10}px;font-size:${s ? 26 : 24}px;font-weight:700;color:#FFE3E6;line-height:1.35">${hl(c.subtitle, c.highlight)}</div>` : ''}
            </div>
            <div style="background:#141414;border-radius:12px;padding:${s ? '18px 24px' : '14px 24px'};display:flex;justify-content:space-between;align-items:center;gap:16px">
              <div><div style="font-size:${s ? 13 : 12}px;color:#B8B8B8">${esc(c.statLabel)}</div><div class="mono" style="font-size:${s ? 40 : 36}px;font-weight:900;color:#FFE066;line-height:1.1">${esc(c.statValue)}</div></div>
              <div style="text-align:right;font-size:${s ? 14 : 13}px;color:#E3E3E3;line-height:1.5"><div>${esc(c.note)}</div><div>${esc(c.footer)}</div></div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '21',
      name: '蓝橙对撞',
      desc: '钴蓝与活力橙斜切对撞，冷暖强对比，科技商业与增长故事都合适。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '42px 40px' : '32px 50px';
        const bg = s ? 'linear-gradient(160deg,#1746D6 0%,#1746D6 56%,#FF7A1A 56%,#FF7A1A 100%)' : 'linear-gradient(112deg,#1746D6 0%,#1746D6 57%,#FF7A1A 57%,#FF7A1A 100%)';
        return doc(
          o,
          `.canvas{background:#1746D6;--hl:#FFE066;color:#fff}`,
          `<div style="position:absolute;inset:0;background:${bg}"></div>
          <div style="position:absolute;inset:0;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 16 : 14}px;font-weight:800;letter-spacing:2px;color:#fff">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:rgba(255,255,255,.8)">${esc(c.meta)}</span></div>
            <div style="display:flex;flex-direction:column;justify-content:center;flex:1;max-width:${s ? '100%' : '66%'}">
              <div style="font-size:${s ? 58 : 52}px;font-weight:900;line-height:1.12;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>
              ${c.subtitle ? `<div style="margin-top:${s ? 16 : 12}px;font-size:${s ? 26 : 23}px;color:#E3EBFF;font-weight:600;line-height:1.4">${hl(c.subtitle, c.highlight)}</div>` : ''}
            </div>
            <div style="align-self:flex-end;text-align:right;color:#141414;max-width:${s ? '86%' : '46%'}">
              <div style="font-size:${s ? 15 : 13}px;font-weight:800;letter-spacing:1px">${esc(c.statLabel)}</div>
              <div class="mono" style="font-size:${s ? 60 : 62}px;font-weight:900;line-height:1;letter-spacing:-3px;white-space:nowrap">${esc(c.statValue)}</div>
              <div style="font-size:${s ? 13 : 12}px;color:#3A1C00;margin-top:6px;line-height:1.5">${esc(c.footer || c.note)}</div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '22',
      name: '孟菲斯波普',
      desc: '奶油底 + 彩色几何色块 + 粗黑描边贴纸感，活泼年轻，很适合轻松话题。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '42px 40px' : '32px 48px';
        const shapes = `<div style="position:absolute;right:${s ? '26px' : '34px'};top:${s ? '20px' : '16px'};width:${s ? 86 : 74}px;height:${s ? 86 : 74}px;border-radius:50%;background:#FFD43B;border:3px solid #111"></div>
          <div style="position:absolute;left:${s ? '300px' : '38%'};top:${s ? '300px' : '28px'};width:${s ? 54 : 46}px;height:${s ? 54 : 46}px;background:#74C0FC;border:3px solid #111;transform:rotate(16deg)"></div>
          ${s ? '' : '<div style="position:absolute;right:240px;top:150px;width:54px;height:54px;background:#FF6B9D;border-radius:50%;border:3px solid #111"></div>'}
          <svg style="position:absolute;${s ? 'left:230px;bottom:100px' : 'left:34%;bottom:14px'}" width="110" height="46" viewBox="0 0 110 46"><path d="M4 24 Q16 4 28 24 T52 24 T76 24 T100 24" fill="none" stroke="#2F9E44" stroke-width="6" stroke-linecap="round"/></svg>
          <div style="position:absolute;${s ? 'right:30px;bottom:220px' : 'right:50px;bottom:80px'};width:${s ? 76 : 66}px;height:${s ? 76 : 66}px;background:repeating-linear-gradient(45deg,#111 0 5px,#FFD43B 5px 14px);border:3px solid #111;transform:rotate(-8deg);opacity:.9"></div>`;
        return doc(
          o,
          `.canvas{background:#FFF6E9;--hl:#E03131;color:#111}`,
          `<div style="position:absolute;inset:0">${shapes}
            <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;align-items:center;gap:10px"><span style="font-size:${s ? 16 : 14}px;font-weight:900;background:#111;color:#fff;padding:4px 12px;border-radius:999px">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#666">${esc(c.meta)}</span></div>
              <div style="flex:1;display:flex;flex-direction:column;justify-content:center;max-width:${s ? '100%' : '62%'}">
                <div style="font-size:${s ? 56 : 52}px;font-weight:900;line-height:1.12;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div style="margin-top:${s ? 14 : 10}px;font-size:${s ? 25 : 22}px;font-weight:800;color:#2B2B2B">${hl(c.subtitle, c.highlight)}</div>` : ''}
              </div>
              <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:18px">
                <div style="background:#fff;border:3px solid #111;border-radius:12px;box-shadow:5px 5px 0 #111;padding:${s ? '12px 20px' : '8px 18px'};transform:rotate(-2deg)">
                  <div style="font-size:${s ? 13 : 11}px;font-weight:800;color:#666">${esc(c.statLabel)}</div>
                  <div class="mono" style="font-size:${s ? 34 : 30}px;font-weight:900;color:#111;line-height:1.15">${esc(c.statValue)}</div>
                </div>
                <div style="font-size:${s ? 15 : 13}px;font-weight:700;color:#444;text-align:right;line-height:1.5;max-width:${s ? '52%' : '46%'}">${esc(c.footer || c.note)}</div>
              </div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '23',
      name: '斜切分栏',
      desc: '荧光绿与黑的斜切撞色 + 倾斜标题，锐利运动感，适合观点鲜明的选题。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '42px 40px' : '32px 50px';
        const clip = s ? 'polygon(0 0,100% 0,100% 56%,0 70%)' : 'polygon(0 0,62% 0,44% 100%,0 100%)';
        return doc(
          o,
          `.canvas{background:#111;--hl:#FF3B6B;color:#fff}`,
          `<div style="position:absolute;inset:0;background:#111"></div>
          <div style="position:absolute;inset:0;background:#C6F432;clip-path:${clip}"></div>
          <div style="position:absolute;inset:0;padding:${pad};display:flex;flex-direction:column;justify-content:space-between;z-index:2">
            <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 16 : 14}px;font-weight:900;letter-spacing:2px;color:#111">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#111;opacity:.7">${esc(c.meta)}</span></div>
            <div style="flex:1;display:flex;flex-direction:column;justify-content:center;max-width:${s ? '94%' : '54%'};color:#111">
              <div style="font-size:${s ? 58 : 52}px;font-weight:900;line-height:1.1;letter-spacing:-2px;transform:skewY(-2deg)">${hl(c.title, c.highlight)}</div>
              ${c.subtitle ? `<div style="margin-top:${s ? 14 : 10}px;font-size:${s ? 25 : 21}px;font-weight:800;color:#222;line-height:1.4">${hl(c.subtitle, c.highlight)}</div>` : ''}
            </div>
            <div style="align-self:flex-end;text-align:right;max-width:${s ? '78%' : '42%'}">
              <div style="font-size:${s ? 14 : 12}px;font-weight:800;letter-spacing:1px;color:#C6F432">${esc(c.statLabel)}</div>
              <div class="mono" style="font-size:${s ? 64 : 64}px;font-weight:900;line-height:1;color:#C6F432;letter-spacing:-3px;white-space:nowrap">${esc(c.statValue)}</div>
              <div style="font-size:${s ? 14 : 12}px;color:#C9C9C9;margin-top:6px;line-height:1.55">${esc(c.note)}</div>
              ${c.footer ? `<div style="font-size:${s ? 13 : 11}px;color:#9A9A9A;margin-top:2px">${esc(c.footer)}</div>` : ''}
            </div>
          </div>`
        );
      },
    },
    {
      id: '24',
      name: '荧光警报',
      desc: '黑底 + 荧光黄警示条 + 粗黑体高亮，像头条弹窗一样抓眼，适合重磅爆料。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '48px 42px' : '38px 50px';
        const tape = 'height:14px;background:repeating-linear-gradient(45deg,#F7FF00 0 16px,#0A0A0A 16px 32px)';
        return doc(
          o,
          `.canvas{background:#0A0A0A;--hl:#F7FF00;color:#fff}`,
          `<div style="position:absolute;inset:0">
            <div style="position:absolute;left:0;right:0;top:${s ? '20px' : '16px'};${tape};opacity:.9"></div>
            <div style="position:absolute;left:0;right:0;bottom:${s ? '20px' : '16px'};${tape};opacity:.9"></div>
            <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 16 : 14}px;font-weight:900;letter-spacing:2px;color:#F7FF00">⚠ ${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#9A9A9A">${esc(c.meta)}</span></div>
              <div style="flex:1;display:flex;flex-direction:column;justify-content:center">
                <div style="font-size:${s ? 58 : 56}px;font-weight:900;line-height:1.1;letter-spacing:-2px">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div class="mono" style="margin-top:${s ? 16 : 12}px;font-size:${s ? 22 : 20}px;font-weight:700;color:#D7D7D7;line-height:1.45">${hl(c.subtitle, c.highlight)}</div>` : ''}
              </div>
              <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:18px">
                <div style="background:#F7FF00;color:#0A0A0A;padding:${s ? '8px 18px' : '6px 16px'};transform:rotate(-2deg)"><div style="font-size:${s ? 13 : 11}px;font-weight:900">${esc(c.statLabel)}</div><div class="mono" style="font-size:${s ? 38 : 34}px;font-weight:900;line-height:1.1">${esc(c.statValue)}</div></div>
                <div style="text-align:right;font-size:${s ? 14 : 12}px;color:#A8A8A8;line-height:1.55;max-width:${s ? '56%' : '52%'}"><div>${esc(c.note)}</div><div>${esc(c.footer)}</div></div>
              </div>
            </div>
          </div>`
        );
      },
    },
  ],
};
