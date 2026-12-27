// 13–18 科技代码：终端、霓虹、IDE、赛博网格、电路芯片、工程蓝图。
const { doc, esc, hl } = require('../kit');

module.exports = {
  category: '科技代码',
  styles: [
    {
      id: '13',
      name: '终端代码',
      desc: 'macOS 终端窗口 + 命令行输出，程序员专属梗，技术圈辨识度最高。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '34px 30px' : '20px 32px';
        return doc(
          o,
          `.canvas{background:#0D1117;--hl:#7EE787}`,
          `<div style="position:absolute;inset:0;padding:${pad};display:flex;align-items:center;justify-content:center">
            <div style="width:100%;background:#161B22;border:1px solid #30363D;border-radius:12px;overflow:hidden;box-shadow:0 18px 50px rgba(0,0,0,.35)">
              <div style="display:flex;align-items:center;gap:8px;background:#21262D;padding:${s ? '12px 18px' : '9px 16px'};border-bottom:1px solid #30363D">
                <span style="width:11px;height:11px;border-radius:50%;background:#FF5F57"></span><span style="width:11px;height:11px;border-radius:50%;background:#FEBC2E"></span><span style="width:11px;height:11px;border-radius:50%;background:#28C840"></span>
                <span class="mono" style="margin-left:12px;font-size:${s ? 15 : 13}px;color:#8B949E">${esc(c.eyebrow)} — stats</span>
              </div>
              <div class="mono" style="padding:${s ? '22px 24px' : '14px 24px'};color:#E6EDF3">
                <div style="font-size:${s ? 17 : 15}px;line-height:1.7"><span style="color:#7EE787">$</span> cover <span style="color:#8B949E">--topic</span> "${esc(c.meta || c.eyebrow)}"</div>
                <div style="font-size:${s ? 32 : 28}px;font-weight:800;line-height:1.35;margin:${s ? '10px 0' : '4px 0'};color:#fff">${hl(c.title, c.highlight)}</div>
                <div style="font-size:${s ? 19 : 17}px;line-height:1.75"><span style="color:#8B949E">${esc(c.statLabel)}</span>&nbsp;&nbsp;<span style="color:#79C0FF;font-weight:800;font-size:${s ? 30 : 26}px">${esc(c.statValue)}</span>${c.subtitle ? ` <span style="color:#8B949E">// ${esc(c.subtitle)}</span>` : ''}</div>
                ${c.note ? `<div style="font-size:${s ? 16 : 14}px;color:#A5B3C2;line-height:1.65">${esc(c.note)}</div>` : ''}
                ${c.footer ? `<div style="font-size:${s ? 17 : 15}px;line-height:1.6;margin-top:${s ? 8 : 4}px"><span style="color:#7EE787">$</span> <span style="color:#FFA657">echo</span> <span style="color:#A5D6FF">"${esc(c.footer)}"</span></div>` : ''}
              </div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '14',
      name: '深色霓虹',
      desc: '暗夜紫底 + 青粉霓虹发光大字，AI、前沿科技与夜间话题很有张力。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 42px' : '32px 50px';
        return doc(
          o,
          `.canvas{background:#0B0B1A;--hl:#00F0FF;color:#fff}`,
          `<div style="position:absolute;inset:0;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
            <div style="position:absolute;left:-140px;top:-140px;width:420px;height:420px;border-radius:50%;background:radial-gradient(circle,rgba(255,46,151,.28),rgba(255,46,151,0) 68%)"></div>
            <div style="position:absolute;right:-120px;bottom:-160px;width:420px;height:420px;border-radius:50%;background:radial-gradient(circle,rgba(0,240,255,.22),rgba(0,240,255,0) 68%)"></div>
            <div style="position:relative;display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 16 : 14}px;font-weight:800;letter-spacing:3px;color:#00F0FF;text-shadow:0 0 14px rgba(0,240,255,.6)">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#8E8EC2">${esc(c.meta)}</span></div>
            <div style="position:relative;flex:1;display:flex;flex-direction:column;justify-content:center">
              <div style="font-size:${s ? 54 : 52}px;font-weight:900;line-height:1.16;letter-spacing:-1px;color:#fff;text-shadow:0 0 24px rgba(255,46,151,.35)">${hl(c.title, c.highlight)}</div>
              ${c.subtitle ? `<div style="margin-top:${s ? 16 : 12}px;font-size:${s ? 25 : 22}px;font-weight:600;color:#C8C8F0;line-height:1.4">${hl(c.subtitle, c.highlight)}</div>` : ''}
            </div>
            <div style="position:relative;display:flex;justify-content:space-between;align-items:flex-end;gap:20px;border-top:1px solid rgba(255,255,255,.14);padding-top:12px">
              <div><div style="font-size:${s ? 14 : 12}px;color:#A0A0D0">${esc(c.statLabel)}</div><div class="mono" style="font-size:${s ? 42 : 38}px;font-weight:900;color:#FF2E97;text-shadow:0 0 18px rgba(255,46,151,.55);line-height:1.1">${esc(c.statValue)}</div></div>
              <div style="text-align:right;font-size:${s ? 15 : 13}px;color:#9C9CCF;line-height:1.55"><div>${esc(c.note)}</div><div>${esc(c.footer)}</div></div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '15',
      name: '代码编辑器',
      desc: 'IDE 窗口 + 行号 + 语法高亮，把标题写成一段代码，开发者一眼会心。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '34px 30px' : '18px 34px';
        const fs = s ? 22 : 19;
        return doc(
          o,
          `.canvas{background:#14141F;--hl:#F9E2AF;color:#CDD6F4}`,
          `<div style="position:absolute;inset:0;padding:${pad};display:flex;align-items:center;justify-content:center">
            <div style="width:100%;background:#1E1E2E;border:1px solid #313244;border-radius:12px;overflow:hidden;box-shadow:0 18px 46px rgba(0,0,0,.4)">
              <div style="display:flex;align-items:center;background:#181825;border-bottom:1px solid #313244;padding:0 14px;height:${s ? 42 : 34}px;gap:14px">
                <span style="width:10px;height:10px;border-radius:50%;background:#F38BA8"></span><span style="width:10px;height:10px;border-radius:50%;background:#F9E2AF"></span><span style="width:10px;height:10px;border-radius:50%;background:#A6E3A1"></span>
                <span class="mono" style="font-size:${s ? 14 : 12}px;color:#A6ADC8">${esc(c.eyebrow)}.cover.ts</span>
              </div>
              <div class="mono" style="padding:${s ? '16px 20px' : '10px 20px'};font-size:${fs}px;line-height:1.65;white-space:pre-wrap">
<span style="color:#6C7086">1  </span><span style="color:#89B4FA">const</span> <span style="color:#CBA6F7">cover</span> = <span style="color:#A6E3A1">{</span>
<span style="color:#6C7086">2  </span>  <span style="color:#F38BA8">title</span>: <span style="color:#A6E3A1">"</span><span style="color:#fff;font-weight:800;font-size:${s ? 30 : 26}px">${hl(c.title, c.highlight)}</span><span style="color:#A6E3A1">"</span>,
<span style="color:#6C7086">3  </span>  <span style="color:#F38BA8">subtitle</span>: <span style="color:#A6E3A1">"</span><span style="color:#CDD6F4">${esc(c.subtitle)}</span><span style="color:#A6E3A1">"</span>,
<span style="color:#6C7086">4  </span>  <span style="color:#F38BA8">${esc(c.statLabel)}</span>: <span style="color:#FAB387;font-weight:800">${esc(c.statValue)}</span>,
<span style="color:#6C7086">5  </span>  <span style="color:#F38BA8">note</span>: <span style="color:#A6E3A1">"</span><span style="color:#BAC2DE">${esc(c.note)}</span><span style="color:#A6E3A1">"</span>,
<span style="color:#6C7086">6  </span><span style="color:#A6E3A1">}</span>
              </div>
              <div style="display:flex;justify-content:space-between;align-items:center;background:#181825;border-top:1px solid #313244;padding:${s ? '8px 16px' : '5px 16px'};font-size:${s ? 13 : 11}px;color:#7F849C"><span class="mono">${esc(c.meta)}</span><span class="mono">${esc(c.footer)}</span></div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '16',
      name: '网格赛博',
      desc: '深青底 + 透视网格 + 四角取景框 + 斜切标题，硬核赛博与未来议题。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 42px' : '32px 48px';
        const corner = 'width:22px;height:22px;border-color:#2EF2D0;border-style:solid;position:absolute';
        return doc(
          o,
          `.canvas{background:#06141B;--hl:#2EF2D0;color:#E8FFFB}`,
          `<div style="position:absolute;inset:0">
            <div style="position:absolute;left:0;right:0;bottom:0;height:44%;background-image:linear-gradient(rgba(46,242,208,.22) 2px,transparent 2px),linear-gradient(90deg,rgba(46,242,208,.14) 2px,transparent 2px);background-size:46px 34px;transform:perspective(260px) rotateX(56deg);transform-origin:center bottom;opacity:.75"></div>
            <div style="position:absolute;left:0;right:0;top:0;height:56%;background:radial-gradient(circle at 50% 0%,rgba(46,242,208,.12),transparent 60%)"></div>
            <div style="position:absolute;inset:${s ? '20px' : '16px'};border:1px solid rgba(46,242,208,.25)"><div style="${corner};left:-2px;top:-2px;border-width:3px 0 0 3px"></div><div style="${corner};right:-2px;top:-2px;border-width:3px 3px 0 0"></div><div style="${corner};left:-2px;bottom:-2px;border-width:0 0 3px 3px"></div><div style="${corner};right:-2px;bottom:-2px;border-width:0 3px 3px 0"></div></div>
            <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:center"><span class="mono" style="font-size:${s ? 15 : 13}px;letter-spacing:3px;color:#2EF2D0;font-weight:700">// ${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#7FA9A0">${esc(c.meta)}</span></div>
              <div style="display:flex;flex-direction:column;justify-content:center;flex:1">
                <div style="font-size:${s ? 54 : 52}px;font-weight:900;line-height:1.12;letter-spacing:-1px;transform:skewX(-3deg);text-shadow:0 0 24px rgba(46,242,208,.25)">${hl(c.title, c.highlight)}</div>
                ${c.subtitle ? `<div style="margin-top:${s ? 14 : 10}px;font-size:${s ? 23 : 21}px;color:#B7E6DF;font-weight:600">${hl(c.subtitle, c.highlight)}</div>` : ''}
              </div>
              <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:18px">
                <div><div class="mono" style="font-size:${s ? 13 : 11}px;color:#7FA9A0;letter-spacing:1px">[ ${esc(c.statLabel)} ]</div><div class="mono" style="font-size:${s ? 40 : 36}px;font-weight:900;color:#FF3EA5;text-shadow:0 0 16px rgba(255,62,165,.5)">${esc(c.statValue)}</div></div>
                <div class="mono" style="text-align:right;font-size:${s ? 14 : 12}px;color:#9FC9C2;line-height:1.6"><div>${esc(c.note)}</div><div>${esc(c.footer)}</div></div>
              </div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '17',
      name: '芯片电路',
      desc: '深蓝底 + 电路走线 + 芯片核心卡片，谈算力、模型、基础设施很贴题。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '44px 42px' : '32px 50px';
        const chip = `<div style="position:relative;flex:none;width:${s ? '100%' : '250px'};background:linear-gradient(145deg,#0F2A44,#0A1C31);border:1px solid #1E4E6E;border-radius:14px;padding:${s ? '20px 24px' : '16px 20px'};box-shadow:0 0 30px rgba(94,234,212,.12)">
          <div style="position:absolute;inset:8px;border:1px dashed rgba(94,234,212,.28);border-radius:9px;pointer-events:none"></div>
          <div style="position:relative;font-size:${s ? 15 : 13}px;color:#7DD3C0;letter-spacing:1px">${esc(c.statLabel)}</div>
          <div class="mono" style="position:relative;font-size:${s ? 42 : 36}px;font-weight:900;color:#5EEAD4;line-height:1.2;margin-top:4px">${esc(c.statValue)}</div>
          <div style="position:relative;height:1px;background:rgba(94,234,212,.25);margin:10px 0 8px"></div>
          <div class="mono" style="position:relative;font-size:${s ? 14 : 12}px;color:#8FB8C8;line-height:1.55">${esc(c.note)}</div>
        </div>`;
        return doc(
          o,
          `.canvas{background:#071426;--hl:#5EEAD4;color:#E6F4FA}`,
          `<div style="position:absolute;inset:0">
            <svg width="100%" height="100%" style="position:absolute;inset:0;opacity:.5"><defs><pattern id="circuit" width="120" height="90" patternUnits="userSpaceOnUse"><path d="M0 30 H45 L60 15 H120 M30 90 V60 L45 45 M90 0 V30 L105 45 H120 M15 90 V70" fill="none" stroke="#1B3A55" stroke-width="1.4"/><circle cx="45" cy="30" r="3" fill="#2C6E91"/><circle cx="90" cy="60" r="2.5" fill="#2C6E91"/><circle cx="15" cy="15" r="2.5" fill="#24506B"/></pattern></defs><rect width="100%" height="100%" fill="url(#circuit)"/></svg>
            <div style="position:relative;height:100%;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:${s ? 16 : 14}px;font-weight:800;letter-spacing:2px;color:#5EEAD4">${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#7B9BB0">${esc(c.meta)}</span></div>
              <div style="display:flex;flex-direction:${s ? 'column' : 'row'};align-items:${s ? 'stretch' : 'center'};gap:${s ? 24 : 36}px;flex:1;justify-content:center">
                <div style="flex:1"><div style="font-size:${s ? 54 : 48}px;font-weight:900;line-height:1.14;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>${c.subtitle ? `<div style="margin-top:${s ? 14 : 10}px;font-size:${s ? 25 : 22}px;color:#A9C9DA;font-weight:600;line-height:1.4">${hl(c.subtitle, c.highlight)}</div>` : ''}${c.footer ? `<div style="margin-top:12px;font-size:${s ? 15 : 14}px;color:#7B9BB0">${esc(c.footer)}</div>` : ''}</div>
                ${chip}
              </div>
            </div>
          </div>`
        );
      },
    },
    {
      id: '18',
      name: '蓝图工程',
      desc: '工程蓝图底色 + 白色网格 + 尺寸标注框，硬核技术方案与架构文的首选。',
      render(c, o) {
        const s = o.sq;
        const pad = s ? '42px 40px' : '30px 48px';
        return doc(
          o,
          `.canvas{background:#103B7A;--hl:#FFE066;color:#F4F9FF}`,
          `<div style="position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.09) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.09) 1px,transparent 1px),linear-gradient(rgba(255,255,255,.04) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.04) 1px,transparent 1px);background-size:140px 140px,140px 140px,28px 28px,28px 28px"></div>
            <div style="position:absolute;inset:${s ? 18 : 14}px;border:2px solid rgba(255,255,255,.7)"></div>
            <div style="relative"></div>
            <div style="position:absolute;inset:0;padding:${pad};display:flex;flex-direction:column;justify-content:space-between">
              <div style="display:flex;justify-content:space-between;align-items:center"><span class="mono" style="font-size:${s ? 15 : 13}px;letter-spacing:2px;color:#CFE3FF">DWG · ${esc(c.eyebrow)}</span><span class="mono" style="font-size:${s ? 13 : 12}px;color:#BCD4F7">${esc(c.meta)}</span></div>
              <div style="display:flex;flex-direction:${s ? 'column' : 'row'};align-items:${s ? 'flex-start' : 'center'};gap:${s ? 20 : 30}px;flex:1;justify-content:center">
                <div style="flex:1"><div style="font-size:${s ? 54 : 48}px;font-weight:900;line-height:1.14;letter-spacing:-1px">${hl(c.title, c.highlight)}</div>${c.subtitle ? `<div class="mono" style="margin-top:10px;font-size:${s ? 20 : 18}px;color:#D6E7FF;line-height:1.45">${hl(c.subtitle, c.highlight)}</div>` : ''}</div>
                <div style="position:relative;border:2px dashed #CFE3FF;padding:${s ? '14px 20px' : '10px 18px'};min-width:${s ? '220px' : '190px'};text-align:center">
                  <span class="mono" style="position:absolute;left:50%;top:-11px;transform:translateX(-50%);background:#103B7A;padding:0 8px;font-size:11px;color:#CFE3FF">${esc(c.statLabel)}</span>
                  <div class="mono" style="font-size:${s ? 40 : 34}px;font-weight:900;color:#FFE066;line-height:1.2">${esc(c.statValue)}</div>
                </div>
              </div>
              <div class="mono" style="display:flex;justify-content:space-between;gap:16px;font-size:${s ? 14 : 12}px;color:#C6DBFA;border-top:1px solid rgba(255,255,255,.35);padding-top:8px"><span>${esc(c.note)}</span><span>${esc(c.footer)}</span></div>
            </div>`
        );
      },
    },
  ],
};
