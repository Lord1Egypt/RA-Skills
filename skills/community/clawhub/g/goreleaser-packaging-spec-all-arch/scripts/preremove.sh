#!/bin/sh
# <APP> 卸载前脚本 (preremove)
# 由 nfpm 在 deb 卸载前自动执行（.goreleaser.yaml 的 nfpms.scripts 直接引用本文件）。
#
# 适配：把 <APP> 替换为项目主程序名；若应用无 `service stop/uninstall` 子命令，删掉对应段落。
set -e

BINARY="/usr/bin/<APP>"
NAME="<APP>"

# 卸载前停止并移除 systemd 服务（若已安装）
if command -v systemctl >/dev/null 2>&1; then
  systemctl stop "$NAME" >/dev/null 2>&1 || true
  systemctl disable "$NAME" >/dev/null 2>&1 || true
fi

if [ -x "$BINARY" ]; then
  "$BINARY" service stop >/dev/null 2>&1 || true
  "$BINARY" service uninstall >/dev/null 2>&1 || true
fi

# 清理 systemd unit 文件并重新加载
rm -f "/etc/systemd/system/${NAME}.service" 2>/dev/null || true
command -v systemctl >/dev/null 2>&1 && systemctl daemon-reload 2>/dev/null || true

# 兜底：杀掉残留进程
if command -v pidof >/dev/null 2>&1; then
  pids=$(pidof "$BINARY" 2>/dev/null || true)
  [ -n "$pids" ] && kill "$pids" 2>/dev/null || true
fi

exit 0
