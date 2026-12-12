#!/bin/bash
# 按【具体车站】精确查询车次时刻（使用 china-rail MCP 服务端）
# 与 query-tickets.sh 的区别：后者用的 12306-mcp 按城市聚合，县级站（如江阴）会被并入地级市（无锡）；
# 本脚本用 china-rail 的 scope=station 模式，只返回真正从指定车站出发/到达的车次。
# 用法: query-station-exact.sh <出发站> <到达站> <日期YYYY-MM-DD>
#   站名用中文或 12306 三字码均可，例:
#   ./scripts/query-station-exact.sh 江阴 上海 2026-12-11
#   ./scripts/query-station-exact.sh KYH SHH 2026-12-11

set -e

FROM="$1"
TO="$2"
DATE="$3"

if [ -z "$FROM" ] || [ -z "$TO" ] || [ -z "$DATE" ]; then
    echo "用法: query-station-exact.sh <出发站> <到达站> <日期YYYY-MM-DD>"
    echo "示例: query-station-exact.sh 江阴 上海 2026-12-11"
    echo "说明: 站名用中文或三字码；scope=station 精确匹配，不含同城其他车站。"
    exit 1
fi

echo "查询: $DATE 从【$FROM 站】到【$TO 站】的精确车次（同城其他站已排除）"
echo ""

mcporter call china-rail.search_trains \
  from="$FROM" \
  to="$TO" \
  date="$DATE" \
  scope="station"
