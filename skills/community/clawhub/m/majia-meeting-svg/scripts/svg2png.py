#!/usr/bin/env python3
"""SVG → PNG converter for meeting minutes cards (with zero-dependency fallback).

Rendering waterfall:
  1. Headless Chrome via Node.js + Puppeteer (best CJK & emoji fidelity)
  2. Local Chrome / Chromium / Microsoft Edge CLI (--headless=new)
  3. Python cairosvg (if already installed in current environment)
  4. Zero-dependency fallback: keeps standard .svg and emits a self-contained
     browser one-click 2x/3x Retina PNG exporter (<stem>.export.html).

Usage:
    python3 scripts/svg2png.py input.svg                   # → input.png (2x)
    python3 scripts/svg2png.py input.svg output.png        # explicit output path
    python3 scripts/svg2png.py input.svg --scale 3         # 3x resolution
    python3 scripts/svg2png.py input.svg --html-exporter   # emit browser exporter HTML
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import tempfile

_PUPPETEER_SCRIPT = r"""
import puppeteer from 'puppeteer';
import { readFileSync } from 'fs';
import { resolve } from 'path';

const [,, svgPath, pngPath, scaleStr] = process.argv;
const scale = parseInt(scaleStr, 10) || 2;
const svgContent = readFileSync(resolve(svgPath), 'utf-8');

const m = svgContent.match(/viewBox\s*=\s*"([^"]+)"/);
if (!m) { console.error('No viewBox'); process.exit(1); }
const parts = m[1].trim().split(/[\s,]+/).map(Number);
const rW = Math.round(parts[2] * scale);
const rH = Math.round(parts[3] * scale);

const cleaned = svgContent
  .replace(/width="[^"]*"/, `width="${rW}"`)
  .replace(/style="[^"]*max-width[^"]*"/, '');

const html = `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
  *{margin:0;padding:0}body{width:${rW}px;background:transparent}svg{display:block;width:${rW}px;height:${rH}px}
</style></head><body>${cleaned}</body></html>`;

const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox'] });
const page = await browser.newPage();
await page.setViewport({ width: rW, height: Math.min(rH, 16384), deviceScaleFactor: 1 });
await page.setContent(html, { waitUntil: 'networkidle0' });
await page.screenshot({ path: resolve(pngPath), fullPage: true });
await browser.close();
"""

_CHROME_CANDIDATES = (
    "google-chrome",
    "chromium",
    "chromium-browser",
    "microsoft-edge",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
)


def _parse_viewbox(svg_path: str) -> tuple[str, int, int]:
    with open(svg_path, "r", encoding="utf-8") as f:
        content = f.read()
    m = re.search(r'viewBox\s*=\s*"([^"]+)"', content)
    if not m:
        raise ValueError(f"No viewBox found in SVG: {svg_path}")
    parts = re.split(r"[\s,]+", m.group(1).strip())
    return content, int(round(float(parts[2]))), int(round(float(parts[3])))


def _find_chrome_binary() -> str | None:
    for cand in _CHROME_CANDIDATES:
        if os.path.isabs(cand):
            if os.path.isfile(cand) and os.access(cand, os.X_OK):
                return cand
        else:
            found = shutil.which(cand)
            if found:
                return found
    return None


def convert_puppeteer(svg_path: str, png_path: str, scale: int) -> str:
    _, vb_w, vb_h = _parse_viewbox(svg_path)
    tmp = tempfile.NamedTemporaryFile(suffix=".mjs", mode="w", delete=False, encoding="utf-8")
    tmp.write(_PUPPETEER_SCRIPT)
    tmp.close()
    node_paths = [p for p in [os.environ.get("NODE_PATH", ""), "/tmp/node_modules"] if p]
    try:
        subprocess.run(
            ["node", tmp.name, os.path.abspath(svg_path), os.path.abspath(png_path), str(scale)],
            check=True,
            timeout=60,
            capture_output=True,
            text=True,
            env={**os.environ, "NODE_PATH": os.pathsep.join(node_paths)},
        )
    finally:
        if os.path.exists(tmp.name):
            os.unlink(tmp.name)
    if not os.path.isfile(png_path):
        raise RuntimeError("Puppeteer exited without producing PNG output")
    print(f"✔ {png_path}  ({vb_w * scale}×{vb_h * scale}px, scale={scale}, puppeteer)")
    return png_path


def convert_chrome_cli(svg_path: str, png_path: str, scale: int, chrome_bin: str) -> str:
    svg_content, vb_w, vb_h = _parse_viewbox(svg_path)
    r_w = vb_w * scale
    r_h = vb_h * scale
    if r_h > 16384:
        raise ValueError("Height exceeds single-viewport headless Chrome CLI limit (16384px)")

    cleaned = re.sub(r'\bwidth="[^"]*"', f'width="{r_w}"', svg_content, count=1)
    cleaned = re.sub(r'\bstyle="[^"]*max-width[^"]*"', "", cleaned, count=1)
    html = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'><style>"
        f"*{{margin:0;padding:0}}html,body{{width:{r_w}px;height:{r_h}px;overflow:hidden;background:transparent}}"
        f"svg{{display:block;width:{r_w}px;height:{r_h}px}}"
        f"</style></head><body>{cleaned}</body></html>"
    )
    tmp_html = tempfile.NamedTemporaryFile(suffix=".html", mode="w", delete=False, encoding="utf-8")
    tmp_html.write(html)
    tmp_html.close()
    try:
        file_url = "file://" + os.path.abspath(tmp_html.name)
        subprocess.run(
            [
                chrome_bin,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--hide-scrollbars",
                "--force-device-scale-factor=1",
                f"--window-size={r_w},{r_h}",
                f"--screenshot={os.path.abspath(png_path)}",
                file_url,
            ],
            check=True,
            timeout=60,
            capture_output=True,
            text=True,
        )
    finally:
        if os.path.exists(tmp_html.name):
            os.unlink(tmp_html.name)
    if not os.path.isfile(png_path):
        raise RuntimeError("Headless Chrome CLI did not create PNG file")
    print(f"✔ {png_path}  ({r_w}×{r_h}px, scale={scale}, chrome-headless)")
    return png_path


def convert_cairosvg(svg_path: str, png_path: str, scale: int) -> str:
    import cairosvg  # Only use pre-installed cairosvg; never auto-run pip at runtime

    _, vb_w, vb_h = _parse_viewbox(svg_path)
    cairosvg.svg2png(url=svg_path, write_to=png_path, scale=scale)
    print(f"✔ {png_path}  ({vb_w * scale}×{vb_h * scale}px, scale={scale}, cairosvg)")
    return png_path


def write_browser_exporter(svg_path: str, scale: int = 2, html_path: str | None = None) -> str:
    svg_content, vb_w, vb_h = _parse_viewbox(svg_path)
    stem = os.path.splitext(svg_path)[0]
    base_name = os.path.basename(stem)
    out_html = html_path or f"{stem}.export.html"

    exporter = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{base_name} — 高清 PNG 一键导出</title>
<style>
  body {{ margin: 0; padding: 24px; background: #EEF1F5; font-family: 'PingFang SC', 'Microsoft YaHei', system-ui, sans-serif; color: #1A1A2E; }}
  .bar {{ max-width: 960px; margin: 0 auto 20px; padding: 14px 18px; background: #FFFFFF; border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.06); display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between; }}
  .btns {{ display: flex; gap: 10px; flex-wrap: wrap; }}
  button {{ border: 0; border-radius: 8px; padding: 9px 16px; font-size: 14px; font-weight: 600; cursor: pointer; background: #1A1A2E; color: #FFFFFF; }}
  button.alt {{ background: #3D5A6C; }}
  .stage {{ display: flex; justify-content: center; overflow: auto; }}
  .stage svg {{ box-shadow: 0 6px 24px rgba(0,0,0,0.08); border-radius: 12px; height: auto; }}
</style>
</head>
<body>
  <div class="bar">
    <div><strong>会议纪要卡片高清导出</strong>（原始尺寸 {vb_w}×{vb_h}px，纯本地浏览器渲染，零外部请求）</div>
    <div class="btns">
      <button onclick="exportPng({scale})">下载 {scale}x 高清 PNG ({vb_w * scale}×{vb_h * scale})</button>
      <button class="alt" onclick="exportPng(3)">下载 3x 超清 PNG ({vb_w * 3}×{vb_h * 3})</button>
    </div>
  </div>
  <div class="stage" id="svg-stage">
{svg_content}
  </div>
<script>
function exportPng(scale) {{
  const svgEl = document.querySelector('#svg-stage svg');
  const clone = svgEl.cloneNode(true);
  const w = {vb_w} * scale;
  const h = {vb_h} * scale;
  clone.setAttribute('width', w);
  clone.setAttribute('height', h);
  clone.removeAttribute('style');
  const xml = new XMLSerializer().serializeToString(clone);
  const blob = new Blob([xml], {{ type: 'image/svg+xml;charset=utf-8' }});
  const url = URL.createObjectURL(blob);
  const img = new Image();
  img.onload = function() {{
    const canvas = document.createElement('canvas');
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(img, 0, 0, w, h);
    URL.revokeObjectURL(url);
    canvas.toBlob(function(pngBlob) {{
      const a = document.createElement('a');
      a.href = URL.createObjectURL(pngBlob);
      a.download = '{base_name}-' + scale + 'x.png';
      a.click();
    }}, 'image/png');
  }};
  img.src = url;
}}
</script>
</body>
</html>
"""
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(exporter)
    print(f"✔ 已生成零依赖浏览器一键高清导出页: {out_html} (双击打开即可一键下载 {scale}x/3x PNG)")
    return out_html


def convert(svg_path: str, png_path: str | None = None, scale: int = 2, html_exporter: bool = False) -> str:
    if html_exporter:
        return write_browser_exporter(svg_path, scale=scale)

    if png_path is None:
        png_path = os.path.splitext(svg_path)[0] + ".png"

    if shutil.which("node"):
        try:
            return convert_puppeteer(svg_path, png_path, scale)
        except Exception:
            pass

    chrome_bin = _find_chrome_binary()
    if chrome_bin:
        try:
            return convert_chrome_cli(svg_path, png_path, scale, chrome_bin)
        except Exception:
            pass

    try:
        return convert_cairosvg(svg_path, png_path, scale)
    except Exception:
        pass

    print("ℹ 当前环境未检测到本地浏览器渲染器（Puppeteer / Chrome / CairoSVG），已启用纯标准 SVG + 浏览器一键导出兜底。")
    return write_browser_exporter(svg_path, scale=scale)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Convert meeting minutes SVG card to Retina PNG.")
    p.add_argument("svg", help="Input SVG file path")
    p.add_argument("png", nargs="?", help="Optional output PNG file path")
    p.add_argument("--scale", type=int, default=2, help="Render scale factor (default: 2)")
    p.add_argument(
        "--html-exporter",
        action="store_true",
        help="Emit zero-dependency standalone HTML page for one-click 2x/3x PNG export in any browser",
    )
    a = p.parse_args()
    convert(a.svg, a.png, a.scale, html_exporter=a.html_exporter)
