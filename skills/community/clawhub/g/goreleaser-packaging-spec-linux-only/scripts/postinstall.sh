#!/bin/sh
# <APP> 安装后脚本 (postinstall)
# 由 nfpm 在 deb 安装后自动执行（.goreleaser.yaml 的 nfpms.scripts 直接引用本文件）。
#
# 适配：把 <APP> 替换为项目主程序名；按需增删目录创建 / 服务安装 / 提示文案。
# 注意：systemd 段依赖应用自身支持 `service install` 子命令（如 kardianos/service）；
#       若应用没有该能力，删掉对应段落即可。
set -e

BINARY="/usr/bin/<APP>"
ETC_DIR="/etc/<APP>"
LOG_DIR="/var/log/<APP>"
DAT_DIR="/var/lib/<APP>"
NAME="<APP>"

# 创建配置 / 日志 / 状态目录（若包未通过 contents 创建）
for d in "$ETC_DIR" "$LOG_DIR" "$DAT_DIR"; do
  [ -d "$d" ] || mkdir -p "$d" 2>/dev/null || true
done

# 确保二进制可执行
[ -f "$BINARY" ] && chmod 0755 "$BINARY" 2>/dev/null || true

# 安装 systemd 服务并设置开机自启（若 systemd 可用）
if command -v systemctl >/dev/null 2>&1 && [ -x "$BINARY" ]; then
  "$BINARY" service install >/dev/null 2>&1 || true
  systemctl enable --now "$NAME" >/dev/null 2>&1 || true
fi

cat <<EOF
${NAME} 安装完成！

常用命令：
  ${NAME}               启动服务
  ${NAME} --help        查看全部命令行参数
  ${NAME} version       查看版本、Git 提交与构建时间

服务管理：
  systemctl status ${NAME}
  systemctl restart ${NAME}
  systemctl stop ${NAME}

卸载：
  sudo apt remove ${NAME}          # deb 系（Debian/Ubuntu）
  # 连配置一起删除：sudo apt purge ${NAME}

配置文件：${ETC_DIR}/config.yaml（首次启动自动生成）
EOF

exit 0
