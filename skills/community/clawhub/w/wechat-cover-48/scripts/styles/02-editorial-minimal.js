// 07–12 社论极简：靠超大字、留白、衬线排版和强层级取胜。
const { doc, esc, hl } = require('../kit');

module.exports = {
  category: '社论极简',
  styles: [
    {
      id: '07',
      name: '极简大字报',
      desc: '超大黑体 + 大量留白 + 细顶线，杂志社论感，信息流里一眼看清核心数字。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 44px' : '32px 52px';
        return doc(
          o,
          `.canvas{background:#FAF7F0;--hl:#07A65A}`,
          `<div style="position:absolute;inset:0;color:#111;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:baseline;border-bottom:2px solid #111;padding-bottom:10px">
              <span style="font-size:${s ? 17 : 15}px;font-weight:800;letter-spacing:1px">${esc(c.eyebrow)}</span>
              <span class="mono" style="font-size:${s ? 14 : 13}px;color:#555">${esc(c.meta)}</span>
            </div>
            <div style="flex:1;display:flex;flex-direction:column;justify-content:center;padding:${s ? '18px 0' : '4px 0'}">
              <div style="font-size:${s ? 62 : 58}px;line-height:1.08;font-weight:900;letter-spacing:-2px">${hl(c.title, c.highlight)}</div>
              ${c.subtitle ? `<div style="margin-top:${s ? 18 : 14}px;font-size:${s ? 30 : 26}px;font-weight:700;color:#333;line-height:1.3">${hl(c.subtitle, c.highlight)}</div>` : ''}
            </div>
            <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:20px">
              <span style="font-size:${s ? 17 : 18}px;font-weight:700;color:#222">${esc(c.footer || c.note)}</span>
              <span class="mono" style="font-size:${s ? 14 : 13}px;color:#666;white-space:nowrap">${esc(c.footer ? c.note : c.statValue)}</span>
            </div>
          </div>`
        );
      },
    },
    {
      id: '08',
      name: '极简瑞士',
      desc: '白底 + 超大浅灰水印数字 + 黑绿强对比，国际主义杂志排版感。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 42px' : '34px 54px';
        return doc(
          o,
          `.canvas{background:#fff;--hl:#07A65A}`,
          `<div style="position:absolute;inset:0;color:#111;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="position:absolute;right:${s ? '12px' : '24px'};top:${s ? '-28px' : '-34px'};font-size:${s ? 168 : 196}px;font-weight:900;color:#F0F2F4;letter-spacing:-10px;line-height:1;white-space:nowrap" class="mono">${esc(c.statValue)}</div>
            <div style="position:relative;display:flex;justify-content:space-between;align-items:center">
              <span style="font-size:${s ? 15 : 13}px;font-weight:800;letter-spacing:2px">${esc(c.eyebrow)}</span>
              <span class="mono" style="font-size:${s ? 13 : 12}px;color:#999">${esc(c.meta)}</span>
            </div>
            <div style="position:relative;flex:1;display:flex;flex-direction:column;justify-content:center">
              <div style="font-size:${s ? 54 : 50}px;font-weight:900;line-height:1.12;letter-spacing:-2px">${hl(c.title, c.highlight)}</div>
              ${c.subtitle ? `<div style="margin-top:${s ? 18 : 14}px;display:flex;align-items:center;gap:14px"><span style="width:52px;height:5px;background:#07C160;flex:none"></span><span style="font-size:${s ? 27 : 25}px;font-weight:700;color:#333">${hl(c.subtitle, c.highlight)}</span></div>` : ''}
            </div>
            <div style="position:relative;display:flex;justify-content:space-between;gap:16px;font-size:${s ? 15 : 14}px;color:#777">
              <span>${esc(c.note)}</span><span style="white-space:nowrap">${esc(c.footer)}</span>
            </div>
          </div>`
        );
      },
    },
    {
      id: '09',
      name: '报纸头版',
      desc: '米黄新闻纸 + 衬线报头 + 双线分隔，经典报刊头版的力量感。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '38px 38px' : '28px 46px';
        return doc(
          o,
          `.canvas{background:#F3EEE4;--hl:#B3261E;color:#1A1A1A}`,
          `<div style="position:absolute;inset:0;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div>
              <div style="text-align:center;font-family:${'\"Songti SC\",STSong,serif'};font-size:${s ? 26 : 24}px;font-weight:900;letter-spacing:${s ? 8 : 10}px;border-top:4px double #1A1A1A;border-bottom:1px solid #1A1A1A;padding:8px 0 6px">${esc(c.eyebrow)}</div>
              <div style="display:flex;justify-content:space-between;font-size:${s ? 13 : 12}px;color:#555;padding-top:6px"><span>${esc(c.meta)}</span><span>${esc(c.statLabel)} · ${esc(c.statValue)}</span></div>
            </div>
            <div style="text-align:center;padding:${s ? '10px 0' : '0'};flex:1;display:flex;flex-direction:column;justify-content:center">
              <div class="serif" style="font-size:${s ? 58 : 56}px;font-weight:900;line-height:1.12;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>
              ${c.subtitle ? `<div class="serif" style="margin-top:${s ? 14 : 10}px;font-size:${s ? 26 : 24}px;font-weight:700;color:#333">${hl(c.subtitle, c.highlight)}</div>` : ''}
            </div>
            <div style="border-top:1px solid #1A1A1A;padding-top:8px;display:flex;justify-content:space-between;gap:16px;font-size:${s ? 15 : 14}px;color:#444">
              <span>${esc(c.note)}</span><span style="text-align:right">${esc(c.footer)}</span>
            </div>
          </div>`
        );
      },
    },
    {
      id: '10',
      name: '复古印刷',
      desc: '米色纸 + 双线边框 + 宋体大标题 + 红色印章，报刊社论与年代感。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '26px 26px' : '20px 24px';
        const stamp = (c.statLabel || '重磅').slice(0, 4);
        return doc(
          o,
          `.canvas{background:#F4EFE6;--hl:#B3261E;color:#1A1A1A}`,
          `<div style="position:absolute;inset:0;padding:${pad}">
            <div style="border:2px solid #1A1A1A;height:100%;padding:${s ? '26px 28px' : '18px 34px'};position:relative;display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:baseline;border-bottom:1px solid #1A1A1A;padding-bottom:8px">
                <span class="serif" style="font-size:${s ? 22 : 20}px;font-weight:900;letter-spacing:6px">${esc(c.eyebrow)}</span>
                <span class="mono" style="font-size:${s ? 13 : 12}px;letter-spacing:1px;color:#666">${esc(c.meta)}</span>
              </div>
              <div style="text-align:center;padding:${s ? '12px 0' : '2px 0'};flex:1;display:flex;flex-direction:column;justify-content:center">
                <div class="serif" style="font-size:${s ? 60 : 58}px;font-weight:900;line-height:1.1;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div class="serif" style="font-size:${s ? 28 : 26}px;font-weight:700;margin-top:12px">${hl(c.subtitle, c.highlight)}</div>` : ''}
              </div>
              <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:14px;font-size:${s ? 14 : 13}px;color:#555">
                <span style="line-height:1.5">${esc(c.note || c.footer)}</span>
                <span class="serif" style="flex:none;border:2px solid #B3261E;color:#B3261E;font-weight:900;font-size:${s ? 20 : 18}px;padding:4px 12px;transform:rotate(-5deg);letter-spacing:2px">${esc(stamp)}</span>
              </div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '11',
      name: '金句引号',
      desc: '超大引号 + 居中衬线大字，观点、金句、人物语录类文章很有气质。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '42px 44px' : '30px 56px';
        return doc(
          o,
          `.canvas{background:#FBFBF7;--hl:#D92D5C;color:#141414}`,
          `<div style="position:absolute;inset:0;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 16 : 14}px;letter-spacing:2px;color:#6B7280;font-weight:700">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#9CA3AF">${esc(c.meta)}</span></div>
            <div style="position:relative;flex:1;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;padding:${s ? '8px 6px' : '0 26px'}">
              <div class="serif" style="position:absolute;left:${s ? '0' : '4px'};top:${s ? '10px' : '18px'};font-size:${s ? 96 : 104}px;line-height:1;color:#F3C4D1;font-weight:900">“</div>
              <div class="serif" style="position:relative;font-size:${s ? 46 : 44}px;font-weight:900;line-height:1.24;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>
              ${c.subtitle ? `<div style="position:relative;margin-top:${s ? 16 : 10}px;font-size:${s ? 22 : 20}px;color:#555;line-height:1.5">${hl(c.subtitle, c.highlight)}</div>` : ''}
            </div>
            <div style="display:flex;justify-content:center;align-items:center;gap:12px;font-size:${s ? 15 : 14}px;color:#6B7280"><span style="width:26px;height:2px;background:#D92D5C"></span><span>${esc(c.footer || c.note)}</span><span style="width:26px;height:2px;background:#D92D5C"></span></div>
          </div>`
        );
      },
    },
    {
      id: '12',
      name: '超大数字',
      desc: '黑底 + 荧光酸绿巨字数字，用单一核心指标轰炸视觉，适合数据爆点。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '42px 42px' : '30px 48px';
        return doc(
          o,
          `.canvas{background:#0A0A0A;--hl:#C6F432;color:#fff}`,
          `<div style="position:absolute;inset:0;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 16 : 15}px;font-weight:800;letter-spacing:2px;color:#C6F432">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#8A8A8A">${esc(c.meta)}</span></div>
            <div style="display:flex;flex-direction:column;justify-content:center;flex:1">
              <div style="display:inline-flex;align-items:center;gap:10px;font-size:${s ? 17 : 15}px;color:#B8B8B8;margin-bottom:2px"><span style="display:inline-block;width:10px;height:10px;background:#C6F432"></span>${esc(c.statLabel)}</div>
              <div class="mono" style="font-size:${s ? 124 : 138}px;line-height:1;font-weight:900;color:#fff;letter-spacing:-7px;white-space:nowrap">${esc(c.statValue)}</div>
              <div style="margin-top:${s ? 12 : 6}px;font-size:${s ? 38 : 34}px;font-weight:900;line-height:1.2">${hl(c.title, c.highlight)}</div>
              ${c.subtitle ? `<div style="margin-top:6px;font-size:${s ? 21 : 19}px;color:#BDBDBD;line-height:1.4">${hl(c.subtitle, c.highlight)}</div>` : ''}
            </div>
            <div style="display:flex;justify-content:space-between;gap:16px;font-size:${s ? 15 : 14}px;color:#9A9A9A;border-top:1px solid #2A2A2A;padding-top:9px"><span>${esc(c.note)}</span><span>${esc(c.footer)}</span></div>
          </div>`
        );
      },
    },
  ],
};
