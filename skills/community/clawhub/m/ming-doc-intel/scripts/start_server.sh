#!/usr/bin/env bash
# ming-doc-intel 服务端启动脚本（Intel AI PC）
set -euo pipefail

# ---- OpenVINO 主路径（Intel GPU/NPU 加速）----------------------------------
export OPENVINO_MODEL_DIR="${OPENVINO_MODEL_DIR:-$HOME/.cache/openvino_models/qwen3-4b-int4}"

# ---- 局域网降级：知易 Genie 服务（高通 NPU @ 8910）--------------------------
# 改为你高通机器的局域网 IP；数据不出域（仅局域网）
export ZHIYI_GENIE_URL="${ZHIYI_GENIE_URL:-http://192.168.1.50:8910}"

export MING_HOST="${MING_HOST:-127.0.0.1}"
export MING_PORT="${MING_PORT:-8899}"

cd "$(dirname "$0")/.."
echo "启动 ming-doc-intel @ ${MING_HOST}:${MING_PORT}"
echo "  OpenVINO 模型: ${OPENVINO_MODEL_DIR}"
echo "  Genie 降级:   ${ZHIYI_GENIE_URL}"
python -m scripts.server
