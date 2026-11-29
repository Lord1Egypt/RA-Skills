#!/usr/bin/env bash
# 端到端回归：造图 → 底座识图 → 契约 → 总线 → 炸开 → 校验
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/self_test.py" "$@"
