#!/usr/bin/env node
// 多 iframe 页面生成器：解决「同屏 iframe 过多 → WebGL 渲染上下文耗尽 → 底图空白」。
//
// 原理（2026-12-08 Chrome 131 实测）：
//   浏览器对同一页面的 WebGL 上下文数量有上限，超出后新增的地图拿不到上下文，
//   表现是底图完全不渲染（只剩 marker 覆盖层），控制台刷
//   "WebGL: getExtension OES_element_index_uint failed"。
//   实测同页 6 个高德 iframe：滚到后面时前面几张地图的底图全部变空白。
//
// 做法：视口内最多保留 MAX 个 iframe 带 src（其余把 src 摘掉，回收上下文），
//   配合 loading="lazy" 让离屏地图不参与加载。滚动时按可见性、悬停优先级与视口中心距离切换。
//   注意：loading="lazy" 单独用**不能**解决问题——它只推迟加载，不回收已建立的上下文。
//
// 用法：
//   node scripts/build-pool.js --item "标题|嵌入URL" --item "标题|嵌入URL" ...
//   node scripts/build-pool.js --item "标题|URL" ... --out page.html
//   node scripts/build-pool.js --item ... --max 2 --width 960 --height 320
// 退出码：0 成功；1 参数错误；2 用法错误。

const args = process.argv.slice(2);
const flags = { items: [], max: 2, width: 960, height: 320, out: null, title: "地图合集" };

for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === "--item") {
    const v = args[++i];
    if (!v) { console.error("--item 缺少值，格式：--item \"标题|嵌入URL[|高度]\""); process.exit(2); }
    // URL 段本身可能含 |（search 形态的 geoobj=经度|纬度|经度|纬度）：
    // 第一段是标题，末段只在「纯整数且 >=100」时视作高度，其余整体归 URL——
    // geoobj 末段是纬度（中国大陆 3-55），永远够不到 100，不会被误判成高度
    const parts = v.split("|");
    if (parts.length < 2) { console.error(`--item 格式不对（应为 标题|嵌入URL[|高度]）：${v}`); process.exit(2); }
    let height = null;
    let rest = parts.slice(1);
    const last = rest[rest.length - 1].trim();
    if (rest.length >= 2 && /^\d+$/.test(last) && Number(last) >= 100) {
      height = parseInt(last, 10);
      rest = rest.slice(0, -1);
    }
    const url = rest.join("|").trim();
    if (!/^https?:\/\//i.test(url)) {
      console.error(`--item 第二段应为嵌入 URL（http/https 开头）：${v}`);
      process.exit(1);
    }
    flags.items.push({ title: parts[0].trim(), url, height });
  } else if (["--max", "--width", "--height", "--title", "--out"].includes(a)) {
    const v = args[++i];
    if (v === undefined || v.startsWith("--")) { console.error(`${a} 缺少值`); process.exit(2); }
    if (a === "--max") flags.max = parseInt(v, 10);
    else if (a === "--width") flags.width = v;
    else if (a === "--height") flags.height = v;
    else if (a === "--title") flags.title = v;
    else flags.out = v;
  } else { console.error(`无法识别的参数：${a}`); process.exit(2); }
}

if (!flags.items.length) {
  console.error('用法：node build-pool.js --item "标题|嵌入URL" [--item ...] [--max 2] [--out page.html]');
  process.exit(2);
}
if (!Number.isInteger(flags.max) || flags.max < 1) { console.error(`--max 必须是 >=1 的整数，收到 ${flags.max}`); process.exit(1); }
if (!Number.isInteger(Number(flags.width)) || Number(flags.width) <= 0 || !Number.isInteger(Number(flags.height)) || Number(flags.height) <= 0) { console.error(`--width/--height 必须是正整数，收到 ${flags.width}/${flags.height}`); process.exit(1); }

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

const html = `<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(flags.title)}</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0; padding: 24px 16px 64px; background: #fafafa; color: #1a1a1a;
    font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", sans-serif;
  }
  .wrap { max-width: ${flags.width}px; margin: 0 auto; }
  h1 { font-size: 24px; margin: 0 0 20px; }
  .pool-item { margin-bottom: 28px; }
  .pool-item h2 { font-size: 16px; margin: 0 0 8px; font-weight: 600; }
  .pool-frame {
    position: relative; height: ${flags.height}px;
    border: 1px solid #e5e5e5; border-radius: 10px; overflow: hidden; background: #f3f4f6;
  }
  .pool-frame iframe { width: 100%; height: 100%; border: 0; display: block; }
  .pool-placeholder {
    position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
    color: #9ca3af; font-size: 13px; background: #f3f4f6;
  }
  .pool-frame.is-live .pool-placeholder { display: none; }
</style>
</head>
<body>
<div class="wrap">
  <h1>${esc(flags.title)}</h1>
${flags.items.map((it) => `  <section class="pool-item">
    <h2>${esc(it.title)}</h2>
    <div class="pool-frame" data-pool-frame style="height:${it.height || flags.height}px">
      <div class="pool-placeholder">滚动或悬停查看地图</div>
      <iframe data-src="${esc(it.url)}" loading="lazy" title="${esc(it.title)}" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>
    </div>
  </section>`).join("\n")}
</div>
<script>
(function () {
  var MAX = ${flags.max};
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
        // 摘掉 src 会让浏览器回收该 iframe 的 WebGL 上下文，再补回时重新加载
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

  function schedule() {
    if (ticking) return;
    ticking = true;
    setTimeout(update, 16);
  }

  window.addEventListener('scroll', schedule, { passive: true });
  window.addEventListener('resize', schedule);
  update();
})();
</script>
</body>
</html>`;

if (flags.out) {
  const { writeFileSync } = await import("node:fs");
  writeFileSync(flags.out, html);
  console.log(`已写入 ${flags.out}（${flags.items.length} 个地图，同屏最多 ${flags.max} 个存活）`);
} else {
  console.log(html);
}
