#!/usr/bin/env bash
# Fetch a public YouTube transcript via Subtext (zero-key trial fallback + 24h free retry).
#
# Usage:
#   transcript.sh <video-url-or-id> [--lang en] [--translate es]
#                 [--format text|md|json|srt|vtt] [--timestamps|--no-timestamps]
#                 [--start SEC] [--end SEC] [--max-chars N]
#                 [--idempotency-key KEY|--no-idempotency]

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=_common.sh
source "${SCRIPT_DIR}/_common.sh"

usage() {
  cat >&2 <<'EOF'
Usage: transcript.sh <video-url-or-id> [options]
  --lang CODE            Caption language code (default: video's original track)
  --translate CODE       Best-effort YouTube machine translation target language
  --format FMT           text (default), md, json, srt, or vtt
  --timestamps           Prefix paragraphs with [m:ss] when format=text (default)
  --no-timestamps        Plain prose without timestamps when format=text
  --start SEC            Start offset in seconds (inclusive)
  --end SEC              End offset in seconds (must exceed --start)
  --max-chars N          Character cap (100-500000) to bound LLM context
  --idempotency-key KEY  Explicit Idempotency-Key header for keyed retries
  --no-idempotency       Disable automatic deterministic Idempotency-Key
EOF
}

if [ $# -lt 1 ] || [ "$1" = "-h" ] || [ "$1" = "--help" ]; then
  usage
  exit "$([ $# -ge 1 ] && echo 0 || echo 2)"
fi

VIDEO="$1"; shift
LANG_CODE=""
TRANSLATE=""
FORMAT="text"
TIMESTAMPS="true"
START_SEC=""
END_SEC=""
MAX_CHARS=""
IDEMP_KEY=""
AUTO_IDEMP="1"

while [ $# -gt 0 ]; do
  case "$1" in
    --lang)            LANG_CODE="${2:?missing --lang}"; shift 2 ;;
    --translate)       TRANSLATE="${2:?missing --translate}"; shift 2 ;;
    --format)          FORMAT="${2:?missing --format}"; shift 2 ;;
    --timestamps)      TIMESTAMPS="true"; shift ;;
    --no-timestamps)   TIMESTAMPS="false"; shift ;;
    --start)           START_SEC="${2:?missing --start}"; shift 2 ;;
    --end)             END_SEC="${2:?missing --end}"; shift 2 ;;
    --max-chars)       MAX_CHARS="${2:?missing --max-chars}"; shift 2 ;;
    --idempotency-key) IDEMP_KEY="${2:?missing --idempotency-key}"; AUTO_IDEMP="0"; shift 2 ;;
    --no-idempotency)  AUTO_IDEMP="0"; shift ;;
    -h|--help)         usage; exit 0 ;;
    *)                 echo "subtext: unknown argument: $1" >&2; usage; exit 2 ;;
  esac
done

ARGS=(--data-urlencode "video=${VIDEO}" --data-urlencode "format=${FORMAT}")
[ "$FORMAT" = "text" ] && ARGS+=(--data-urlencode "timestamps=${TIMESTAMPS}")
[ -n "$LANG_CODE" ] && ARGS+=(--data-urlencode "lang=${LANG_CODE}")
[ -n "$TRANSLATE" ] && ARGS+=(--data-urlencode "translate=${TRANSLATE}")
[ -n "$START_SEC" ] && ARGS+=(--data-urlencode "start=${START_SEC}")
[ -n "$END_SEC" ] && ARGS+=(--data-urlencode "end=${END_SEC}")
[ -n "$MAX_CHARS" ] && ARGS+=(--data-urlencode "max_chars=${MAX_CHARS}")

subtext_load_key
if [ -n "${SUBTEXT_API_KEY:-}" ]; then
  if [ "$AUTO_IDEMP" = "1" ] && [ -z "$IDEMP_KEY" ]; then
    raw_sig="${VIDEO}|${LANG_CODE}|${TRANSLATE}|${FORMAT}|${TIMESTAMPS}|${START_SEC}|${END_SEC}|${MAX_CHARS}"
    IDEMP_KEY="sh-tx-$(subtext_hash "$raw_sig")"
  fi
  [ -n "$IDEMP_KEY" ] && ARGS+=(-H "Idempotency-Key: ${IDEMP_KEY}")
fi

subtext_get "transcript" "1" "${ARGS[@]}"
