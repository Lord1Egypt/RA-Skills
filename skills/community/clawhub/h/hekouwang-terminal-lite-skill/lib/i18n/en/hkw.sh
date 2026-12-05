#!/bin/bash
# English messages for bin/hkw.

blk_hkw_help() {
  cat <<'EOF'
hekouwang-terminal — unified command-line interface

Usage:
  hkw --help
  hkw --version
  hkw capabilities [--json]
  hkw doctor [--status|--parity|--profile|--fix]
  hkw doctor --json
  hkw theme <list|preview|plan|apply|rollback> [arguments]
  hkw scene [arguments]
  hkw font [arguments]
  hkw workspace [arguments]
  hkw palette [arguments]
  hkw import [arguments]
  hkw sync [arguments]
  hkw install [arguments]
  hkw migrate [arguments]
  hkw update [arguments]
  hkw uninstall [arguments]
  hkw pro install ZIP [--dry-run] [--no-apply] [--allow-downgrade]
  hkw pro rollback [--dry-run]

Global options:
  --lang zh, --lang en       Select CLI and underlying-script language.
  HKW_LANG=zh|en             Set language through the environment.

Theme commands:
  hkw theme list                  List available themes.
  hkw theme preview NAME          Preview a theme without applying it.
  hkw theme plan NAME             Show the apply transaction plan.
  hkw theme apply NAME [options]  Apply a theme explicitly.
  hkw theme rollback [ID]         Roll back the latest or selected transaction.

Other safe theme operations (gallery, pick, history, audit, auto) and existing
long options are forwarded to scripts/theme.sh. scene, font, workspace, palette,
and import require Pro and are available only when their modules are installed.
doctor --json runs the read-only status check and preserves its exit code.
No install, update, theme apply, rollback, or repair runs implicitly.
EOF
}

blk_hkw_theme_help() {
  cat <<'EOF'
Usage:
  hkw theme list
  hkw theme preview NAME
  hkw theme plan NAME
  hkw theme apply NAME [--font POSTSCRIPT_NAME] [--p3|--srgb] [--plain]
  hkw theme rollback [TRANSACTION_ID]
  hkw theme <gallery|pick|history|audit|auto> [arguments]
  hkw theme --help
EOF
}

blk_hkw_pro_help() {
  cat <<'EOF'
Usage:
  hkw pro install ZIP [--dry-run] [--no-apply] [--allow-downgrade]
  hkw pro rollback [--dry-run]
EOF
}

M_HKW_TRY_HELP="Run 'hkw --help' for usage."
M_HKW_UNKNOWN_COMMAND="unknown command '%s'."
M_HKW_UNKNOWN_THEME="unknown theme action '%s'."
M_HKW_UNKNOWN_PRO="unknown pro action '%s'."
M_HKW_NEED_THEME="theme %s requires a theme name."
M_HKW_NEED_ZIP="pro install requires a ZIP path."
M_HKW_NO_VERSION="VERSION is missing from the product root."
M_HKW_NO_PYTHON="python3 is required for this command."
M_HKW_MISSING_HELPER="required CLI helper is missing: %s"
M_HKW_MISSING_SCRIPT="required product script is missing: %s"
M_HKW_PRO_REQUIRED="%s requires Pro; missing module: %s"
M_HKW_CAP_BAD_ARG="capabilities accepts only --json, got '%s'."
M_HKW_DOCTOR_JSON_ARGS="doctor --json does not accept additional options; it always runs read-only --status."

M_HKW_CAP_TITLE="Hekouwang Terminal capabilities"
M_HKW_CAP_CURRENT_THEME="current_theme:"
M_HKW_CAP_NONE="(not deployed)"
M_HKW_CAPABILITIES="Capabilities:"
M_HKW_TARGETS="Targets:"
M_HKW_AVAILABLE="available"
M_HKW_UNAVAILABLE="unavailable"
