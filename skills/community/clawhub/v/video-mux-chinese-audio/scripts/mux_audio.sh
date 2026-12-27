#!/usr/bin/env bash
# 把中文音频混入英文视频，输出中英双音轨 MP4
# 用法: mux_audio.sh <视频文件> <中文音频> <输出文件> [ffmpeg路径]
set -euo pipefail

if [ "$#" -lt 3 ] || [ "$#" -gt 4 ]; then
  echo "用法: $0 <视频文件> <中文音频> <输出文件> [ffmpeg路径]" >&2
  exit 2
fi

VIDEO="$1"
ZH_AUDIO="$2"
OUTPUT="$3"
FFMPEG="${4:-ffmpeg}"

for f in "$VIDEO" "$ZH_AUDIO"; do
  if [ ! -f "$f" ]; then
    echo "错误: 找不到输入文件: $f" >&2
    exit 1
  fi
done

if ! command -v "$FFMPEG" >/dev/null 2>&1; then
  echo "错误: 找不到 ffmpeg: $FFMPEG" >&2
  exit 1
fi

echo ">>> 混入双音轨: $VIDEO + $ZH_AUDIO -> $OUTPUT"

"$FFMPEG" -hide_banner -loglevel warning -y \
  -i "$VIDEO" \
  -i "$ZH_AUDIO" \
  -map 0:v:0 \
  -map 0:a:0 \
  -map 1:a:0 \
  -c:v copy \
  -c:a aac -b:a 192k -ar 44100 -ac 2 \
  -metadata:s:a:0 language=eng -metadata:s:a:0 title=English -metadata:s:a:0 handler_name=English \
  -metadata:s:a:1 language=chi -metadata:s:a:1 title=中文 -metadata:s:a:1 handler_name=中文 \
  -movflags +faststart \
  "$OUTPUT"

echo ">>> 验证流信息"
"$FFMPEG" -hide_banner -i "$OUTPUT" 2>&1 || true

AUDIO_COUNT=$("$FFMPEG" -hide_banner -i "$OUTPUT" 2>&1 | grep -c "Stream #.*Audio:" || true)
if [ "$AUDIO_COUNT" -lt 2 ]; then
  echo "错误: 输出文件音轨少于 2 条 (检测到 $AUDIO_COUNT 条)" >&2
  exit 1
fi

echo ">>> 校验两条音轨可解码"
"$FFMPEG" -v error -i "$OUTPUT" -map 0:a:0 -f null -
"$FFMPEG" -v error -i "$OUTPUT" -map 0:a:1 -f null -

echo ">>> 完成: $OUTPUT (音轨数: $AUDIO_COUNT)"
