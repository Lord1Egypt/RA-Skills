# -*- coding: utf-8 -*-
"""gen_portal.py — 扫描 knowledge 下全部成品夹，生成 portal.html（本地浏览门户）
用法：python gen_portal.py [knowledge根，默认 D:\\opencode-sidebiz\\knowledge]
重新生成即可刷新索引（新增成品后重跑）。"""
import io, json, os, re, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else r"D:\opencode-sidebiz\knowledge"
PORTAL = os.path.join(ROOT, "portal.html")

# ---------- 极简 md 渲染 ----------
def inline(s):
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<!\*)\*([^*\n]+?)\*(?!\*)", r"<i>\1</i>", s)
    s = re.sub(r"`([^`]+?)`", r"<code>\1</code>", s)
    return s

def md_to_html(md):
    out, mode = [], None  # mode: ul / ol / blockquote
    def close():
        if mode == "ul": out.append("</ul>")
        elif mode == "ol": out.append("</ol>")
        elif mode == "bq": out.append("</blockquote>")
    for line in md.splitlines():
        l = line.rstrip()
        if not l.strip():
            close(); mode = None; continue
        m = re.match(r"^(#{1,4})\s+(.*)", l)
        if m:
            close(); mode = None
            lv = len(m.group(1))
            out.append("<h%d>%s</h%d>" % (lv + 1, inline(m.group(2)), lv + 1)); continue
        if re.match(r"^-{3,}$", l.strip()):
            close(); mode = None; out.append("<hr>"); continue
        if l.startswith(">"):
            if mode != "bq": close(); mode = "bq"; out.append("<blockquote>")
            out.append("<p>%s</p>" % inline(l.lstrip("> ").rstrip())); continue
        m = re.match(r"^-\s+(.*)", l)
        if m:
            if mode != "ul": close(); mode = "ul"; out.append("<ul>")
            out.append("<li>%s</li>" % inline(m.group(1))); continue
        m = re.match(r"^(\d+)[\.、]\s+(.*)", l)
        if m:
            if mode != "ol": close(); mode = "ol"; out.append("<ol>")
            out.append("<li>%s</li>" % inline(m.group(2))); continue
        if mode not in ("ul", "ol"):
            close(); mode = None
            out.append("<p>%s</p>" % inline(l))
        else:
            out.append("<li>%s</li>" % inline(l))  # 续行并入列表
    close()
    return "\n".join(out)

# ---------- 扫描成品 ----------
items = []
for blogger in sorted(os.listdir(ROOT)):
    bp = os.path.join(ROOT, blogger)
    if not os.path.isdir(bp) or blogger.startswith("_") or blogger.startswith("portal"):
        continue
    for folder in sorted(os.listdir(bp)):
        fp = os.path.join(bp, folder)
        if not os.path.isdir(fp) or folder.startswith("_") or folder.startswith("作品列表"):
            continue
        mp4 = os.path.join(fp, folder + ".mp4")
        md = os.path.join(fp, "总结.md")
        if not (os.path.isfile(mp4) and os.path.isfile(md)):
            continue
        text = io.open(md, encoding="utf-8-sig").read()
        m = re.search(r"^#\s+(.+)", text, re.M)
        title = m.group(1).strip() if m else folder
        items.append({
            "blogger": blogger,
            "folder": folder,
            "title": title,
            "video": (blogger + "/" + folder + "/" + folder + ".mp4").replace("\\", "/"),
            "html": md_to_html(text),
        })

data = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")

HTML = """<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<title>知识库门户</title>
<style>
  * { box-sizing: border-box; }
  body { margin:0; font-family:"Microsoft YaHei",system-ui,sans-serif; display:flex; height:100vh; background:#111; color:#ddd; }
  #sidebar { width:300px; overflow-y:auto; background:#181818; border-right:1px solid #333; padding:10px 0; flex-shrink:0; }
  #sidebar .blogger { padding:10px 14px 4px; color:#8ab4ff; font-weight:bold; font-size:14px; }
  #sidebar .item { padding:6px 14px; cursor:pointer; font-size:13px; color:#bbb; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  #sidebar .item:hover { background:#242424; }
  #sidebar .item.active { background:#2d4a75; color:#fff; }
  #main { flex:1; overflow-y:auto; padding:24px 40px; max-width:900px; margin:0 auto; }
  #pos { position:fixed; top:8px; right:16px; color:#888; font-size:12px; background:#181818; padding:4px 10px; border-radius:6px; z-index:9; }
  #hint { position:fixed; bottom:8px; right:16px; color:#666; font-size:11px; background:#181818; padding:4px 10px; border-radius:6px; z-index:9; }
  h2.title { color:#fff; margin:0 0 4px; }
  .tag { display:inline-block; background:#2d4a75; color:#9ec1ff; font-size:12px; padding:2px 10px; border-radius:10px; margin-bottom:14px; }
  video { width:100%; max-width:480px; border-radius:10px; background:#000; margin:10px 0 20px; display:block; }
  .content { line-height:1.75; font-size:15px; }
  .content h3 { color:#ffd479; border-bottom:1px solid #333; padding-bottom:4px; margin-top:26px; }
  .content h4,h5 { color:#eee; }
  .content blockquote { border-left:3px solid #ffd479; margin:10px 0; padding:4px 14px; color:#ccc; background:#1c1c1c; }
  .content b { color:#ffd479; }
  .content code { background:#262626; padding:1px 5px; border-radius:4px; font-size:13px; }
  .content hr { border:none; border-top:1px solid #333; margin:22px 0; }
  .content li { margin:4px 0; }
  .navbtns { margin-bottom:14px; }
  .navbtns button { background:#262626; color:#ccc; border:1px solid #3a3a3a; padding:6px 16px; border-radius:6px; cursor:pointer; margin-right:8px; font-size:13px; }
  .navbtns button:hover { background:#333; color:#fff; }
</style>
</head>
<body>
<div id="sidebar"></div>
<div id="main"></div>
<div id="pos"></div>
<div id="hint">← → 或 J/K：上一个 / 下一个　·　点击左侧跳转</div>
<script>
const DATA = __DATA__;
let cur = -1;
const sidebar = document.getElementById('sidebar');
const main = document.getElementById('main');

function build() {
  let html = '', lastB = null;
  DATA.forEach((it, i) => {
    if (it.blogger !== lastB) { html += '<div class="blogger">' + it.blogger + '</div>'; lastB = it.blogger; }
    html += '<div class="item" data-i="' + i + '" title="' + it.folder.replace(/"/g,'&quot;') + '">' + it.title + '</div>';
  });
  sidebar.innerHTML = html;
  sidebar.querySelectorAll('.item').forEach(el => el.onclick = () => go(+el.dataset.i));
}

function go(i) {
  if (i < 0 || i >= DATA.length) return;
  cur = i;
  const it = DATA[i];
  sidebar.querySelectorAll('.item').forEach(el => el.classList.toggle('active', +el.dataset.i === i));
  const act = sidebar.querySelector('.item.active');
  if (act) act.scrollIntoView({ block: 'nearest' });
  const enc = it.video.split('/').map(encodeURIComponent).join('/');
  main.innerHTML =
    '<div class="navbtns">' +
    '<button onclick="go(' + (i-1) + ')">← 上一个</button>' +
    '<button onclick="go(' + (i+1) + ')">下一个 →</button></div>' +
    '<h2 class="title">' + it.title + '</h2>' +
    '<span class="tag">' + it.blogger + ' · ' + (i+1) + ' / ' + DATA.length + '</span>' +
    '<video controls src="' + enc + '"></video>' +
    '<div class="content">' + it.html + '</div>';
  main.scrollTop = 0;
}

document.addEventListener('keydown', e => {
  if (e.key === 'ArrowRight' || e.key === 'j' || e.key === 'J') { e.preventDefault(); go(cur + 1); }
  if (e.key === 'ArrowLeft'  || e.key === 'k' || e.key === 'K') { e.preventDefault(); go(cur - 1); }
});

build();
go(0);
</script>
</body>
</html>
"""

with io.open(PORTAL, "w", encoding="utf-8", newline="\n") as fh:
    fh.write(HTML.replace("__DATA__", data))
print("items:", len(items))
print("portal:", PORTAL)
for it in items[:3]:
    print("  e.g.", it["blogger"], "/", it["title"])
