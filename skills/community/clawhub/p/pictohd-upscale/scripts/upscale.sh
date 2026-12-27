#!/usr/bin/env bash
# Zero-dependency PicToHD REST API helper (bash + curl + python3/jq optional JSON parsing).
# Usage:
#   PICTOHD_API_KEY="pic_live_..." ./upscale.sh <input-file-or-https-url> [scale:2|4|8] [output.png] [op:upscale|face_enhance|restore_photo]
set -euo pipefail

if [[ -z "${PICTOHD_API_KEY:-}" ]]; then
  echo "Error: Set PICTOHD_API_KEY first (create one at https://pictohd.com/app/api-keys)." >&2
  exit 1
fi

INPUT="${1:-}"
SCALE="${2:-4}"
OUTPUT="${3:-pictohd-output.png}"
OP="${4:-upscale}"
VIA="${PICTOHD_VIA:-api}"
BASE_URL="${PICTOHD_BASE_URL:-https://pictohd.com}"

if [[ -z "$INPUT" ]]; then
  echo "Usage: $0 <file-or-https-url> [scale:2|4|8] [output.png] [op:upscale|face_enhance|restore_photo]" >&2
  exit 1
fi

json_get() {
  python3 -c 'import json,sys; d=json.loads(sys.stdin.read()); print(d.get(sys.argv[1], ""))' "$1"
}

TMP_BODY="$(mktemp)"
trap 'rm -f "$TMP_BODY"' EXIT

if [[ "$INPUT" == https://* ]]; then
  PAYLOAD="$(python3 -c 'import json,sys; print(json.dumps({"image_url":sys.argv[1],"op":sys.argv[2],"scale":int(sys.argv[3])}))' "$INPUT" "$OP" "$SCALE")"
  HTTP_CODE="$(curl -sS -o "$TMP_BODY" -w '%{http_code}' \
    -X POST "${BASE_URL}/api/v1/upscale?via=${VIA}" \
    -H "Authorization: Bearer ${PICTOHD_API_KEY}" \
    -H "Content-Type: application/json" \
    -d "$PAYLOAD")"
else
  if [[ ! -f "$INPUT" ]]; then
    echo "Error: File not found: $INPUT" >&2
    exit 1
  fi
  HTTP_CODE="$(curl -sS -o "$TMP_BODY" -w '%{http_code}' \
    -X POST "${BASE_URL}/api/v1/upscale?via=${VIA}&op=${OP}&scale=${SCALE}" \
    -H "Authorization: Bearer ${PICTOHD_API_KEY}" \
    -F "file=@${INPUT}")"
fi

if [[ "$HTTP_CODE" == "402" ]]; then
  BUY_URL="$(json_get buy_url < "$TMP_BODY")"
  MSG="$(json_get message < "$TMP_BODY")"
  echo "Insufficient credits: ${MSG}" >&2
  echo "Top up credits: ${BUY_URL}" >&2
  exit 2
fi

if [[ "$HTTP_CODE" != "200" && "$HTTP_CODE" != "202" ]]; then
  echo "API request failed (HTTP ${HTTP_CODE}): $(cat "$TMP_BODY")" >&2
  exit 1
fi

STATUS="$(json_get status < "$TMP_BODY")"
JOB_ID="$(json_get job_id < "$TMP_BODY")"

ATTEMPTS=0
while [[ "$STATUS" == "queued" || "$STATUS" == "running" ]]; do
  ATTEMPTS=$((ATTEMPTS + 1))
  if [[ "$ATTEMPTS" -gt 60 ]]; then
    echo "Timed out waiting for job ${JOB_ID}." >&2
    exit 1
  fi
  sleep 3
  HTTP_CODE="$(curl -sS -o "$TMP_BODY" -w '%{http_code}' \
    -H "Authorization: Bearer ${PICTOHD_API_KEY}" \
    "${BASE_URL}/api/v1/jobs/${JOB_ID}?via=${VIA}")"
  if [[ "$HTTP_CODE" != "200" ]]; then
    echo "Polling failed (HTTP ${HTTP_CODE}): $(cat "$TMP_BODY")" >&2
    exit 1
  fi
  STATUS="$(json_get status < "$TMP_BODY")"
done

if [[ "$STATUS" != "done" ]]; then
  echo "Job failed (${STATUS}): $(json_get error < "$TMP_BODY")" >&2
  exit 1
fi

DOWNLOAD_URL="$(json_get download_url < "$TMP_BODY")"
curl -sSfL -o "$OUTPUT" "$DOWNLOAD_URL"
echo "Saved ${OUTPUT} (job_id=${JOB_ID}, alpha_preserved=$(json_get alpha_preserved < "$TMP_BODY"))"
