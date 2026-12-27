#!/usr/bin/env bash
# export-png.sh — 把单文件 HTML 知识卡截图为 PNG
# 用法: bash export-png.sh input.html [output.png] [width] [height]
# 依赖: Node.js + Playwright 1.65.2 + Chromium（必须预先安装；本脚本不安装任何内容）
set -euo pipefail

INPUT="${1:?用法: export-png.sh input.html [output.png] [width] [height]}"
OUTPUT="${2:-${INPUT%.html}.png}"
WIDTH="${3:-}"
HEIGHT="${4:-}"
PINNED_VERSION="1.65.2"

[ -f "$INPUT" ] || { echo "✗ 找不到 $INPUT"; exit 1; }
command -v node >/dev/null || { echo "✗ 需要 Node.js"; exit 1; }

# 尺寸：未指定则从 html 的 CSS 变量 --card-width/--card-height 里读，兜底 1170x1560
if [ -z "$WIDTH" ] || [ -z "$HEIGHT" ]; then
  WIDTH=$(grep -Eo -- '--card-width:[[:space:]]*[0-9]+px' "$INPUT" | grep -Eo '[0-9]+' | head -1 || true)
  HEIGHT=$(grep -Eo -- '--card-height:[[:space:]]*[0-9]+px' "$INPUT" | grep -Eo '[0-9]+' | head -1 || true)
  WIDTH="${WIDTH:-1170}"; HEIGHT="${HEIGHT:-1560}"
fi

# 只使用调用方显式指定、项目本地或 PATH 中已有的 Playwright；不执行 npx/npm 安装。
PW_BIN="${PW_BIN:-}"
if [ -z "$PW_BIN" ] && [ -x "node_modules/.bin/playwright" ]; then
  PW_BIN="node_modules/.bin/playwright"
elif [ -z "$PW_BIN" ] && command -v playwright >/dev/null 2>&1; then
  PW_BIN=$(command -v playwright)
fi

if [ -z "$PW_BIN" ]; then
  echo "✗ 未检测到 Playwright。请先手动安装固定版本并确认：" >&2
  echo "  npm install --save-dev playwright@${PINNED_VERSION}" >&2
  echo "  npx playwright@${PINNED_VERSION} install chromium" >&2
  exit 1
fi

ACTUAL_VERSION=$("$PW_BIN" --version 2>/dev/null | awk '{print $2}' || true)
if [ "$ACTUAL_VERSION" != "$PINNED_VERSION" ]; then
  echo "✗ Playwright 版本不匹配：需要 ${PINNED_VERSION}，当前为 ${ACTUAL_VERSION:-未知}。" >&2
  echo "  请手动切换到固定版本后再运行；本脚本不会自动安装或升级。" >&2
  exit 1
fi

echo "▶ 画布 ${WIDTH}x${HEIGHT} → ${OUTPUT}（Playwright ${ACTUAL_VERSION}）"

"$PW_BIN" screenshot \
  --viewport-size="${WIDTH},${HEIGHT}" \
  --wait-for-timeout=3000 \
  "${INPUT}" "${OUTPUT}"

[ -f "${OUTPUT}" ] && echo "✓ 已导出 ${OUTPUT} ($(du -h "${OUTPUT}" | cut -f1))" || { echo "✗ 导出失败；如提示缺少浏览器，请手动运行 npx playwright@${PINNED_VERSION} install chromium 并确认。"; exit 1; }
