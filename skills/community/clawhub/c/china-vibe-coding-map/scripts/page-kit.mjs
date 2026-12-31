// page-kit.mjs — 页面公共套件：设计基底、地图容器、多图视口调度（与内置 build-pool.js 同规则）、归因页脚。
import { EMBED_TOOL_URL, EMBED_DOC_URL } from "./mapkit.mjs";

export { EMBED_TOOL_URL, EMBED_DOC_URL };
export { esc };

function esc(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

export const BASE_CSS = `
:root{
  --paper:#f5f2ea; --card:#fffdf7; --ink:#1e1d1a; --soft:#57534a; --faint:#8a8477;
  --line:#ddd6c7; --line-strong:#c9c1ae; --accent:#c94f2c; --accent-soft:#f7e5dd;
  --green:#1f5c4d; --green-soft:#e3efe9; --chip:#f0ece1;
}
*{box-sizing:border-box}
html,body{margin:0}
body{background:var(--paper);color:var(--ink);line-height:1.65;
  font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Noto Sans SC","Microsoft YaHei",sans-serif;
  -webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
a{color:inherit}
.page{max-width:1120px;margin:0 auto;padding:26px 32px 44px}
.topbar{display:flex;justify-content:space-between;align-items:center;gap:12px;
  font-size:12px;color:var(--faint);letter-spacing:.06em;padding-bottom:18px;border-bottom:1px solid var(--line)}
.topbar b{color:var(--ink);font-weight:600;letter-spacing:.12em}
.kicker{font-size:12px;letter-spacing:.2em;text-transform:uppercase;color:var(--accent);font-weight:700;margin:26px 0 0}
h1{font-family:"Songti SC","Noto Serif SC","STSong",Georgia,serif;font-weight:700;
  font-size:clamp(30px,3.7vw,46px);line-height:1.16;letter-spacing:-.01em;margin:.34em 0 .22em}
h1 em{font-style:normal;color:var(--accent)}
.lede{font-size:15.5px;color:var(--soft);max-width:68ch;margin:0 0 18px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 20px;padding:0;list-style:none}
.chips li{font-size:12.5px;padding:4px 11px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:#3f3c35}
.chips li b{font-weight:600}
.map-frame{position:relative;border:1px solid var(--line-strong);border-radius:16px;overflow:hidden;background:#e8e4d9}
.map-frame iframe{display:block;width:100%;height:100%;border:0}
.pool-placeholder{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;
  color:var(--faint);font-size:13px;background:repeating-linear-gradient(135deg,#eeeadf 0 12px,#e8e4d9 12px 24px)}
.pool-frame.is-live .pool-placeholder{display:none}
.map-cap{display:flex;justify-content:space-between;gap:12px;font-size:12px;color:var(--faint);margin:8px 2px 0}
.map-cap b{color:var(--soft);font-weight:600}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px}
.hr{height:1px;background:var(--line);border:0;margin:34px 0 26px}
h2.sec{font-family:"Songti SC","Noto Serif SC","STSong",Georgia,serif;font-size:23px;margin:0 0 6px;letter-spacing:-.01em}
.sec-note{font-size:13.5px;color:var(--soft);margin:0 0 16px}
.muted{color:var(--faint)}
.btn{display:inline-flex;align-items:center;gap:6px;font-size:13px;font-weight:600;text-decoration:none;
  padding:7px 13px;border-radius:999px;border:1px solid var(--ink);color:var(--ink);background:transparent;white-space:nowrap}
.btn:hover{background:var(--ink);color:var(--paper)}
.btn.primary{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.btn.accent{background:var(--accent);border-color:var(--accent);color:#fff}
.btn-row{display:flex;flex-wrap:wrap;gap:8px}
.tag{display:inline-block;font-size:11.5px;padding:2px 8px;border-radius:6px;background:var(--chip);color:var(--soft);letter-spacing:.02em}
.tag.green{background:var(--green-soft);color:var(--green)}
.tag.accent{background:var(--accent-soft);color:var(--accent)}
.page-footer{margin-top:40px;padding-top:16px;border-top:1px solid var(--line);
  display:flex;flex-wrap:wrap;gap:6px 22px;justify-content:space-between;font-size:12px;color:var(--faint)}
.page-footer a{color:var(--soft);text-decoration:underline;text-underline-offset:2px}
.page-footer .gen{letter-spacing:.04em}
@media (max-width:720px){.page{padding:18px 16px 36px}h1{font-size:30px}}
`;

// 单图：裸 iframe（不加 loading=lazy —— 实测部分环境下瓦片不加载）
export function mapFrame({ url, title, height = 420, extraStyle = "" }) {
  return `<div class="map-frame" style="height:${height}px;${extraStyle}"><iframe src="${esc(url)}" title="${esc(title)}" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe></div>`;
}

// 多图：池化 iframe（初始不带 src，可见优先 + 悬停/聚焦激活，同屏最多 max 个存活）
export function poolFrame({ url, title, height = 380 }) {
  return `<div class="map-frame pool-frame" data-pool-frame style="height:${height}px"><div class="pool-placeholder"><span>滚动或悬停查看地图</span></div><iframe data-src="${esc(url)}" loading="lazy" title="${esc(title)}" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe></div>`;
}

// 视口调度：可见地图优先，悬停/聚焦提升优先级，避免并排地图中心相同导致后一张永不激活。
export function poolScheduler(max = 2) {
  return `<script>
(function () {
  var MAX = ${Number(max) || 2};
  var frames = [].slice.call(document.querySelectorAll('[data-pool-frame] iframe')).map(function (f) {
    return { f: f, holder: f.closest('[data-pool-frame]'), boosted: 0 };
  });
  var ticking = false;
  function update() {
    ticking = false;
    var mid = window.scrollY + window.innerHeight / 2;
    var ranked = frames.map(function (x) {
      var r = x.f.getBoundingClientRect();
      var visible = r.bottom > 0 && r.top < window.innerHeight;
      return { x: x, visible: visible, d: Math.abs(r.top + window.scrollY + r.height / 2 - mid) };
    }).sort(function (a, b) {
      if (a.visible !== b.visible) return a.visible ? -1 : 1;
      if (a.x.boosted !== b.x.boosted) return b.x.boosted - a.x.boosted;
      return a.d - b.d;
    });
    ranked.forEach(function (item, i) {
      var x = item.x;
      var live = i < MAX;
      if (live) {
        if (!x.f.getAttribute('src')) x.f.setAttribute('src', x.f.getAttribute('data-src'));
        if (x.holder) x.holder.classList.add('is-live');
      } else {
        x.f.removeAttribute('src');
        if (x.holder) x.holder.classList.remove('is-live');
      }
    });
  }
  function prioritize(f) {
    frames.forEach(function (x) { if (x.f === f) x.boosted = Date.now(); });
    schedule();
  }
  frames.forEach(function (x) {
    if (!x.holder) return;
    x.holder.addEventListener('pointerenter', function () { prioritize(x.f); });
    x.holder.addEventListener('focusin', function () { prioritize(x.f); });
    x.holder.addEventListener('click', function () { prioritize(x.f); });
  });
  function schedule() { if (ticking) return; ticking = true; setTimeout(update, 16); }
  window.addEventListener('scroll', schedule, { passive: true });
  window.addEventListener('resize', schedule);
  update();
})();
</script>`;
}

export function attributionFooter(skillName) {
  return `<footer class="page-footer">
  <span>地图由 <a href="${EMBED_DOC_URL}" target="_blank" rel="noopener noreferrer">高德嵌入地图</a> 提供（免 Key 免 SDK）</span>
  <span>想自己改图？<a href="${EMBED_TOOL_URL}" target="_blank" rel="noopener noreferrer">打开嵌入地图生成工具 →</a></span>
  <span class="gen">generated by ${esc(skillName)} · 高德嵌入地图</span>
</footer>`;
}

export function pageShell({ lang = "zh-CN", title, body, css = "", script = "" }) {
  return `<!DOCTYPE html>
<html lang="${lang}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)}</title>
<style>${BASE_CSS}${css}</style>
</head>
<body>
${body}
${script}
</body>
</html>
`;
}
