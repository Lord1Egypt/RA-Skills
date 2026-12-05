#!/bin/bash
# bin/hkw 的中文词条。

blk_hkw_help() {
  cat <<'EOF'
会勇禾口王·终端工作台 — 统一命令行入口

用法：
  hkw --help
  hkw --version
  hkw capabilities [--json]
  hkw doctor [--status|--parity|--profile|--fix]
  hkw doctor --json
  hkw theme <list|preview|plan|apply|rollback> [参数]
  hkw scene [参数]
  hkw font [参数]
  hkw workspace [参数]
  hkw palette [参数]
  hkw import [参数]
  hkw sync [参数]
  hkw install [参数]
  hkw migrate [参数]
  hkw update [参数]
  hkw uninstall [参数]
  hkw pro install ZIP [--dry-run] [--no-apply] [--allow-downgrade]
  hkw pro rollback [--dry-run]

全局选项：
  --lang zh、--lang en       选择 CLI 与底层脚本语言。
  HKW_LANG=zh|en             通过环境变量设置语言。

主题命令：
  hkw theme list                  列出可用主题。
  hkw theme preview NAME          只预览，不应用主题。
  hkw theme plan NAME             显示应用事务计划。
  hkw theme apply NAME [选项]     显式应用主题。
  hkw theme rollback [ID]         回滚最近一次或指定事务。

其他安全主题操作（gallery、pick、history、audit、auto）与现有长选项会转发给
scripts/theme.sh。scene、font、workspace、palette 和 import 需要 Pro，仅在对应模块
安装后可用。doctor --json 执行只读状态检查并保留退出码。
不会隐式执行安装、更新、换肤、回滚或修复。
EOF
}

blk_hkw_theme_help() {
  cat <<'EOF'
用法：
  hkw theme list
  hkw theme preview NAME
  hkw theme plan NAME
  hkw theme apply NAME [--font POSTSCRIPT_NAME] [--p3|--srgb] [--plain]
  hkw theme rollback [TRANSACTION_ID]
  hkw theme <gallery|pick|history|audit|auto> [参数]
  hkw theme --help
EOF
}

blk_hkw_pro_help() {
  cat <<'EOF'
用法：
  hkw pro install ZIP [--dry-run] [--no-apply] [--allow-downgrade]
  hkw pro rollback [--dry-run]
EOF
}

M_HKW_TRY_HELP="运行 'hkw --help' 查看用法。"
M_HKW_UNKNOWN_COMMAND="未知命令“%s”。"
M_HKW_UNKNOWN_THEME="未知主题操作“%s”。"
M_HKW_UNKNOWN_PRO="未知 Pro 操作“%s”。"
M_HKW_NEED_THEME="theme %s 需要主题名。"
M_HKW_NEED_ZIP="pro install 需要 ZIP 路径。"
M_HKW_NO_VERSION="产品根目录缺少 VERSION。"
M_HKW_NO_PYTHON="此命令需要 python3。"
M_HKW_MISSING_HELPER="缺少必需的 CLI 辅助文件：%s"
M_HKW_MISSING_SCRIPT="缺少必需的产品脚本：%s"
M_HKW_PRO_REQUIRED="%s 需要 Pro；缺少模块：%s"
M_HKW_CAP_BAD_ARG="capabilities 只接受 --json，收到“%s”。"
M_HKW_DOCTOR_JSON_ARGS="doctor --json 不接受其他选项；它固定执行只读 --status。"

M_HKW_CAP_TITLE="会勇禾口王·终端工作台能力"
M_HKW_CAP_CURRENT_THEME="当前主题："
M_HKW_CAP_NONE="（尚未部署）"
M_HKW_CAPABILITIES="能力："
M_HKW_TARGETS="目标："
M_HKW_AVAILABLE="可用"
M_HKW_UNAVAILABLE="不可用"
