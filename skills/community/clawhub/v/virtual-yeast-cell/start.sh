#!/bin/bash
# 虚拟酵母细胞 Web 版 · 一键启动（Linux / macOS）
cd "$(dirname "$0")"

if ! command -v python3 &> /dev/null; then
    echo "[ERROR] 未找到 python3，请先安装 Python 3.9+"
    exit 1
fi

PORT="${PORT:-7860}"
python3 server.py &
SERVER_PID=$!

# 等待服务就绪后打开浏览器
for i in {1..15}; do
    if curl -s "http://localhost:${PORT}/api/health" &> /dev/null; then
        echo "[OK] 服务就绪: http://localhost:${PORT}/"
        if command -v xdg-open &> /dev/null; then
            xdg-open "http://localhost:${PORT}/"
        elif command -v open &> /dev/null; then
            open "http://localhost:${PORT}/"
        fi
        break
    fi
    sleep 1
done

wait $SERVER_PID
