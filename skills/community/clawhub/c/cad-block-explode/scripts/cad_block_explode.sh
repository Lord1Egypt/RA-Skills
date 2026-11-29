#!/usr/bin/env bash
# 按 cad-file-reader 契约把指定块炸开成可编辑图元（不改原图）。
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/cad_block_explode.py" "$@"
