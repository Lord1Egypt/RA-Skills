#!/bin/bash
# Qoder Agent 集成验证脚本
# 启动 Skill 服务 → 发起 ≥10 次 HTTP 调用 → 统计成功率

set -e

SKILL_ENDPOINT="http://localhost:8765"
CALL_COUNT=10
SAMPLE_AUDIO="${1:-../../demo/samples/single_zh.wav}"
REPORT_FILE="report.md"
LOG_DIR="call_log"

mkdir -p "$LOG_DIR"

echo "# Qoder Agent Integration Report" > "$REPORT_FILE"
echo "" >> "$REPORT_FILE"
echo "**Date**: $(date)" >> "$REPORT_FILE"
echo "**Call Count**: $CALL_COUNT" >> "$REPORT_FILE"
echo "" >> "$REPORT_FILE"

SUCCESS=0
FAIL=0
TOTAL_TIME=0

for i in $(seq 1 $CALL_COUNT); do
    echo "Call $i/$CALL_COUNT..."
    LOG_FILE="$LOG_DIR/call_${i}.jsonl"

    START_TIME=$(date +%s%N)

    RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "$SKILL_ENDPOINT/v1/minutes" \
        -H "Content-Type: application/json" \
        -d "{\"file_path\": \"$(realpath "$SAMPLE_AUDIO")\", \"output_format\": \"json\"}" 2>&1) || true

    HTTP_CODE=$(echo "$RESPONSE" | tail -1)
    BODY=$(echo "$RESPONSE" | head -n -1)

    END_TIME=$(date +%s%N)
    ELAPSED=$(( (END_TIME - START_TIME) / 1000000 ))

    if [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "202" ]; then
        SUCCESS=$((SUCCESS + 1))
        echo "{\"call_id\": $i, \"status\": \"success\", \"http_code\": $HTTP_CODE, \"duration_ms\": $ELAPSED}" >> "$LOG_FILE"
    else
        FAIL=$((FAIL + 1))
        echo "{\"call_id\": $i, \"status\": \"fail\", \"http_code\": $HTTP_CODE, \"duration_ms\": $ELAPSED}" >> "$LOG_FILE"
    fi
    TOTAL_TIME=$((TOTAL_TIME + ELAPSED))
done

SUCCESS_RATE=$(echo "scale=2; $SUCCESS * 100 / $CALL_COUNT" | bc)
AVG_TIME=$((TOTAL_TIME / CALL_COUNT))

echo "## Results" >> "$REPORT_FILE"
echo "" >> "$REPORT_FILE"
echo "| Metric | Value |" >> "$REPORT_FILE"
echo "|--------|-------|" >> "$REPORT_FILE"
echo "| Success | $SUCCESS |" >> "$REPORT_FILE"
echo "| Fail | $FAIL |" >> "$REPORT_FILE"
echo "| Success Rate | ${SUCCESS_RATE}% |" >> "$REPORT_FILE"
echo "| Avg Duration | ${AVG_TIME}ms |" >> "$REPORT_FILE"
echo "" >> "$REPORT_FILE"

if [ $(echo "$SUCCESS_RATE >= 95" | bc) -eq 1 ]; then
    echo "**Status**: PASSED" >> "$REPORT_FILE"
else
    echo "**Status**: FAILED (success rate < 95%)" >> "$REPORT_FILE"
fi

echo "Done. Success: $SUCCESS/$CALL_COUNT (${SUCCESS_RATE}%)"
cat "$REPORT_FILE"