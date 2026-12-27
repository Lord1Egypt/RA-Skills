// 25–30 手账生活：贴纸、便签、拍立得、蜡笔、黑板、拼贴，轻松有温度。
const { doc, esc, hl } = require('../kit');

module.exports = {
  category: '手账生活',
  styles: [
    {
      id: '25',
      name: '手账贴纸',
      desc: '胶带 + 便签 + 粗描边阴影贴纸，轻松活泼，适合公众号、小红书年轻读者。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '40px 36px' : '26px 42px';
        return doc(
          o,
          `.canvas{background:#FFF3DC;--hl:#07A65A;color:#111}`,
          `<div style="position:absolute;inset:0">
            <div style="position:absolute;left:36px;top:14px;width:118px;height:24px;background:rgba(255,209,102,.85);transform:rotate(-4deg)"></div>
            <div style="position:absolute;right:44px;top:26px;width:108px;height:24px;background:rgba(147,197,253,.7);transform:rotate(5deg)"></div>
            <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:center;margin-top:${s ? 8 : 10}px"><span style="font-size:${s ? 17 : 15}px;font-weight:800;color:#8A5A00;letter-spacing:1px">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#9A7B4F">${esc(c.meta)}</span></div>
              <div style="display:flex;flex-direction:${s ? 'column' : 'row'};align-items:${s ? 'stretch' : 'center'};gap:${s ? 18 : 20}px;flex:1;justify-content:center;padding:${s ? '8px 0' : '4px 0'}">
                <div style="flex:${s ? 'none' : '1.2'};background:#fff;border:2px solid #111;border-radius:6px;box-shadow:5px 6px 0 #111;padding:${s ? '20px 22px' : '16px 22px'};transform:rotate(-2deg)">
                  <div style="font-size:${s ? 46 : 40}px;font-weight:900;line-height:1.16;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>
                  ${c.subtitle ? `<div style="margin-top:8px;font-size:${s ? 22 : 19}px;font-weight:700;color:#444;line-height:1.4">${hl(c.subtitle, c.highlight)}</div>` : ''}
                </div>
                <div style="flex:${s ? 'none' : '0.8'};background:#D1FAE5;border:2px solid #111;border-radius:6px;box-shadow:5px 6px 0 #111;padding:${s ? '18px 22px' : '14px 20px'};transform:rotate(2deg)">
                  <div style="font-size:${s ? 16 : 14}px;font-weight:800;color:#0B5A3C">${esc(c.statLabel)}</div>
                  <div class="mono" style="font-size:${s ? 44 : 40}px;font-weight:900;color:#0E7A4B;line-height:1.15;margin-top:2px">${esc(c.statValue)}</div>
                </div>
              </div>
              <div style="display:flex;justify-content:space-between;align-items:center;gap:16px;font-size:${s ? 15 : 13}px;color:#6B5535">
                <span style="font-weight:700">${esc(c.note)}</span><span style="font-weight:800;color:#9A5B00">${esc(c.footer)}</span>
              </div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '26',
      name: '便签墙',
      desc: '三张不同颜色便利贴微微错落，像贴在显示器边上的灵感，亲切日常。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '36px 32px' : '26px 38px';
        const note = (bg, rot, inner, extra = '') => `<div style="background:${bg};border-radius:3px;box-shadow:0 8px 18px rgba(60,40,10,.18);padding:${s ? '18px 20px' : '16px 20px'};transform:rotate(${rot}deg);${extra}">${inner}</div>`;
        const n1 = note('#FFF176', '-2deg', `<div style="font-size:${s ? 42 : 38}px;font-weight:900;line-height:1.16">${hl(c.title, c.highlight)}</div>${c.subtitle ? `<div style="margin-top:8px;font-size:${s ? 21 : 18}px;font-weight:700;color:#4A4200;line-height:1.4">${hl(c.subtitle, c.highlight)}</div>` : ''}`, s ? '' : 'flex:1.25');
        const n2 = note('#FFCDD2', '2deg', `<div style="font-size:${s ? 15 : 13}px;font-weight:800;color:#8E1B2B">${esc(c.statLabel)}</div><div class="mono" style="font-size:${s ? 42 : 38}px;font-weight:900;color:#B71C2C;line-height:1.15;margin-top:2px">${esc(c.statValue)}</div>`, s ? '' : 'flex:0.75');
        const n3 = note('#B3E5FC', '-1deg', `<div style="font-size:${s ? 16 : 14}px;font-weight:800;color:#0B4F71;line-height:1.5">${esc(c.note)}</div>${c.footer ? `<div style="margin-top:8px;font-size:${s ? 15 : 13}px;color:#13496A;font-weight:700;line-height:1.5">${esc(c.footer)}</div>` : ''}`, s ? '' : 'flex:0.95');
        const body = s
          ? `<div style="display:flex;flex-direction:column;gap:14px;flex:1;justify-content:center">${n1}<div style="display:flex;gap:14px">${n2.replace('padding:', 'flex:0.8;padding:')}${n3.replace('padding:', 'flex:1;padding:')}</div></div>`
          : `<div style="display:flex;align-items:center;gap:18px;flex:1;justify-content:center">${n1}${n2}${n3}</div>`;
        return doc(
          o,
          `.canvas{background:#E9DFCF;--hl:#C62828;color:#1E1E1E}`,
          `<div style="position:absolute;inset:0;background-image:radial-gradient(rgba(90,70,40,.10) 1.2px,transparent 1.2px);background-size:18px 18px"></div>
          <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 16 : 14}px;font-weight:800;color:#6B4E2E;letter-spacing:1px">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#8A6E4E">${esc(c.meta)}</span></div>
            ${body}
          </div>`
        );
      },
    },
    {
      id: '27',
      name: '胶带拍立得',
      desc: '白边拍立得 + 渐变照片区 + 纸胶带，生活记录、随笔和人物故事很有氛围。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '34px 38px' : '24px 46px';
        const polaroid = `<div style="position:relative;flex:none;width:${s ? '100%' : '286px'};background:#fff;padding:12px 12px 16px;box-shadow:0 14px 30px rgba(70,50,20,.22);transform:rotate(-2.5deg)">
          <div style="position:absolute;left:50%;top:-12px;transform:translateX(-50%) rotate(-3deg);width:96px;height:22px;background:rgba(255,212,59,.78)"></div>
          <div style="height:${s ? 170 : 150}px;background:linear-gradient(135deg,#FF9A8B 0%,#FF6A88 45%,#7DE2D1 100%);display:flex;flex-direction:column;align-items:center;justify-content:center;color:#fff;text-align:center;padding:12px;position:relative;overflow:hidden">
            <div style="position:absolute;right:-24px;top:-24px;width:96px;height:96px;border-radius:50%;background:rgba(255,255,255,.28)"></div>
            <div style="font-size:${s ? 14 : 12}px;letter-spacing:2px;opacity:.95">${esc(c.statLabel)}</div>
            <div class="mono" style="font-size:${s ? 52 : 46}px;font-weight:900;line-height:1.15;text-shadow:0 2px 10px rgba(0,0,0,.18)">${esc(c.statValue)}</div>
          </div>
          <div class="mono" style="display:flex;justify-content:space-between;padding-top:10px;font-size:${s ? 13 : 11}px;color:#8A7A66"><span>${esc(c.eyebrow)}</span><span>${esc(c.meta)}</span></div>
        </div>`;
        const textCol = `<div style="flex:1"><div style="font-size:${s ? 44 : 42}px;font-weight:900;line-height:1.16;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>${c.subtitle ? `<div style="margin-top:10px;font-size:${s ? 23 : 20}px;font-weight:700;color:#5C4A32;line-height:1.45">${hl(c.subtitle, c.highlight)}</div>` : ''}${c.note ? `<div style="margin-top:12px;font-size:${s ? 15 : 13}px;color:#7A6650;line-height:1.55">${esc(c.note)}</div>` : ''}${c.footer ? `<div style="margin-top:6px;font-size:${s ? 14 : 13}px;color:#9A7A3C;font-weight:800">${esc(c.footer)}</div>` : ''}</div>`;
        return doc(
          o,
          `.canvas{background:#F1ECE4;--hl:#E8590C;color:#221A10}`,
          `<div style="position:absolute;inset:0;padding:${pad};display:flex;flex-direction:${s ? 'column' : 'row'};align-items:center;gap:${s ? 22 : 34}px">${polaroid}${textCol}</div>`
        );
      },
    },
    {
      id: '28',
      name: '蜡笔涂鸦',
      desc: '手绘虚线框 + 蜡笔字 + 星星涂鸦，童趣有活力，适合亲子、成长、轻科普。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '46px 40px' : '34px 48px';
        const star = `<svg style="position:absolute;left:${s ? '270px' : '44%'};top:${s ? '14px' : '16px'}" width="54" height="54" viewBox="0 0 54 54"><path d="M27 4 L33 20 L50 21 L37 32 L41 49 L27 40 L13 49 L17 32 L4 21 L21 20 Z" fill="#FFE066" stroke="#FF8FAB" stroke-width="3" stroke-linejoin="round"/></svg>
          <svg style="position:absolute;${s ? 'left:230px;bottom:96px' : 'left:34%;bottom:14px'}" width="90" height="40" viewBox="0 0 90 40"><path d="M6 30 C24 4 40 4 46 22 C50 34 62 30 70 14" fill="none" stroke="#74C0FC" stroke-width="5" stroke-linecap="round"/><path d="M62 10 L70 14 L64 22" fill="none" stroke="#74C0FC" stroke-width="5" stroke-linecap="round"/></svg>`;
        return doc(
          o,
          `.canvas{background:#FFFDF5;--hl:#FF6B6B;color:#2B2B2B}`,
          `<div style="position:absolute;inset:${s ? 18 : 14}px;border:4px dashed #FFB3C1;border-radius:22px"></div>
          <div style="position:absolute;inset:0">${star}
            <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:center"><span class="kai" style="font-size:${s ? 20 : 18}px;font-weight:800;color:#F06595">${esc(c.eyebrow)}</span><span class="mono kai" style="font-size:${s ? 14 : 13}px;color:#B0A48E">${esc(c.meta)}</span></div>
              <div style="flex:1;display:flex;flex-direction:column;justify-content:center">
                <div class="kai" style="font-size:${s ? 60 : 54}px;font-weight:900;line-height:1.18;letter-spacing:1px">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div class="kai" style="margin-top:${s ? 12 : 10}px;font-size:${s ? 28 : 24}px;font-weight:800;color:#5C5C5C">${hl(c.subtitle, c.highlight)}</div>` : ''}
              </div>
              <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:16px">
                <div style="background:#FFE066;padding:${s ? '10px 18px' : '7px 16px'};border-radius:14px 22px 12px 20px;transform:rotate(-2deg);box-shadow:3px 4px 0 rgba(43,43,43,.2)"><span style="font-size:${s ? 15 : 13}px;font-weight:800;color:#5C4A00">${esc(c.statLabel)} </span><span class="mono" style="font-size:${s ? 32 : 28}px;font-weight:900;color:#2B2B2B">${esc(c.statValue)}</span></div>
                <div class="kai" style="text-align:right;font-size:${s ? 17 : 15}px;font-weight:800;color:#7A6A55;line-height:1.5;max-width:${s ? '50%' : '48%'}">${esc(c.footer || c.note)}</div>
              </div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '29',
      name: '黑板粉笔',
      desc: '墨绿黑板 + 手写粉笔字 + 黄色下划线，讲课、方法论、复盘类文章很有代入感。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 40px' : '32px 50px';
        return doc(
          o,
          `.canvas{background:#1F3A2E;--hl:#FFE066;color:#F4F1E8}`,
          `<div style="position:absolute;inset:0;background:radial-gradient(circle at 20% 15%,rgba(255,255,255,.08),transparent 45%),radial-gradient(circle at 80% 85%,rgba(255,255,255,.06),transparent 40%)"></div>
          <div style="position:absolute;inset:${s ? 18 : 14}px;border:2px solid rgba(244,241,232,.35);border-radius:6px"></div>
          <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:center"><span class="kai" style="font-size:${s ? 20 : 18}px;font-weight:800;color:#F4F1E8;letter-spacing:1px">${esc(c.eyebrow)}</span><span class="mono kai" style="font-size:${s ? 14 : 13}px;color:#B8C9BE">${esc(c.meta)}</span></div>
            <div style="flex:1;display:flex;flex-direction:column;justify-content:center">
              <div class="kai" style="font-size:${s ? 58 : 52}px;font-weight:900;line-height:1.2;letter-spacing:1px;text-shadow:0 0 1px rgba(255,255,255,.5)">${hl(c.title, c.highlight)}</div>
              <svg width="${s ? 190 : 170}" height="14" viewBox="0 0 170 14" style="margin-top:6px"><path d="M4 8 Q42 2 84 8 T166 7" fill="none" stroke="#FFE066" stroke-width="4" stroke-linecap="round" opacity=".85"/></svg>
              ${c.subtitle ? `<div class="kai" style="margin-top:12px;font-size:${s ? 28 : 24}px;font-weight:700;color:#DCE8E0;line-height:1.45">${hl(c.subtitle, c.highlight)}</div>` : ''}
            </div>
            <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:16px">
              <div><div class="kai" style="font-size:${s ? 16 : 14}px;color:#B8C9BE">${esc(c.statLabel)}</div><div class="mono kai" style="font-size:${s ? 42 : 38}px;font-weight:900;color:#FFE066;line-height:1.15;text-shadow:0 0 1px rgba(255,255,255,.5)">${esc(c.statValue)}</div></div>
              <div class="kai" style="text-align:right;font-size:${s ? 16 : 14}px;color:#D2E0D7;line-height:1.55;max-width:${s ? '58%' : '56%'}"><div>${esc(c.note)}</div><div>${esc(c.footer)}</div></div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '30',
      name: '拼贴杂志',
      desc: '色块纸张错位拼贴 + 斜切标题牌，独立杂志封面感，个性鲜明有态度。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '36px 32px' : '26px 40px';
        return doc(
          o,
          `.canvas{background:#EFE9DF;--hl:#D62839;color:#141414}`,
          `<div style="position:absolute;inset:0;background-image:repeating-linear-gradient(0deg,rgba(0,0,0,.025) 0 2px,transparent 2px 6px)"></div>
          <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="display:flex;justify-content:space-between;align-items:flex-start">
              <span style="background:#141414;color:#F7F3EA;font-size:${s ? 16 : 14}px;font-weight:900;letter-spacing:2px;padding:6px 14px;transform:rotate(-2deg);box-shadow:3px 4px 0 rgba(0,0,0,.16)">${esc(c.eyebrow)}</span>
              <span class="mono" style="margin-top:4px;font-size:${s ? 13 : 12}px;color:#666">${esc(c.meta)}</span>
            </div>
            <div style="display:flex;flex-direction:${s ? 'column' : 'row'};align-items:${s ? 'flex-start' : 'center'};gap:${s ? 18 : 26}px;flex:1;justify-content:center">
              <div style="flex:${s ? 'none' : '1.4'};background:#FFFDF7;padding:${s ? '18px 20px' : '14px 22px'};box-shadow:6px 8px 0 rgba(20,20,20,.18);transform:rotate(-1.5deg);border-top:6px solid #141414">
                <div class="serif" style="font-size:${s ? 48 : 44}px;font-weight:900;line-height:1.14;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div style="margin-top:8px;font-size:${s ? 22 : 19}px;font-weight:800;color:#3A3A3A;line-height:1.4">${hl(c.subtitle, c.highlight)}</div>` : ''}
              </div>
              <div style="flex:${s ? 'none' : '0.75'};background:#E63946;color:#fff;padding:${s ? '16px 22px' : '12px 20px'};transform:rotate(2.5deg);box-shadow:5px 6px 0 rgba(20,20,20,.2);text-align:${s ? 'left' : 'center'}">
                <div style="font-size:${s ? 14 : 12}px;font-weight:800;letter-spacing:1px;opacity:.92">${esc(c.statLabel)}</div>
                <div class="mono" style="font-size:${s ? 44 : 40}px;font-weight:900;line-height:1.1;letter-spacing:-2px">${esc(c.statValue)}</div>
              </div>
            </div>
            <div style="display:flex;justify-content:space-between;align-items:center;gap:16px">
              <span style="background:#FFD43B;padding:6px 14px;font-size:${s ? 15 : 13}px;font-weight:900;transform:rotate(-1deg);box-shadow:3px 3px 0 rgba(0,0,0,.14);max-width:${s ? '60%' : '54%'}">${esc(c.footer || c.note)}</span>
              <span class="mono" style="font-size:${s ? 12 : 11}px;color:#555;text-align:right">${esc(c.footer ? c.note : '')}</span>
            </div>
          </div>`
        );
      },
    },
  ],
};
