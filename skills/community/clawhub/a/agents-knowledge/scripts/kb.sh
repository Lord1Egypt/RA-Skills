#!/usr/bin/env bash
# agents-knowledge — rclone-based access and sync for the shared cross-platform
# agents-knowledge-base stored in an encrypted Cloudflare R2 crypt remote.
# Strictly scoped to ${RCLONE_REMOTE}:${KB_SUBPATH} (never touches parent vault).
#
# Usage:
#   kb.sh setup
#   kb.sh status
#   kb.sh path
#   kb.sh ls [subpath]
#   kb.sh pull [glob] [--dry-run]
#   kb.sh push <glob> [--dry-run]
#   kb.sh init [--force]
#   kb.sh sync | bisync

set -euo pipefail

# ---------- path resolution (relative to this script) -------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
CONFIG_DIR="$SKILL_DIR/config"
STATE_DIR="$SKILL_DIR/state"
LOG_DIR="$SKILL_DIR/logs"
BACKUP_DIR="$SKILL_DIR/backups"
DEFAULT_KB_DIR="$SKILL_DIR/data/agents-knowledge-base"
RCLONE_CONFIG_FILE="$CONFIG_DIR/rclone.conf"
ENV_FILE="$CONFIG_DIR/.env"
FILTER_FILE="$CONFIG_DIR/filter.txt"
BISYNC_WORKDIR="$STATE_DIR/bisync"

mkdir -p "$STATE_DIR" "$LOG_DIR" "$BACKUP_DIR" "$BISYNC_WORKDIR"

# ---------- helpers -----------------------------------------------------------
log() { printf '[agents-knowledge] %s\n' "$*" >&2; }
die() { log "ERROR: $*"; exit 1; }

require_bin() {
  command -v "$1" >/dev/null 2>&1 || die "missing dependency: $1"
}

load_env_if_present() {
  local caller_kb_path="${AGENTS_KB_PATH:-}"
  if [[ -f "$ENV_FILE" ]]; then
    # shellcheck disable=SC1090
    set -a; source "$ENV_FILE"; set +a
  fi
  [[ -n "$caller_kb_path" ]] && AGENTS_KB_PATH="$caller_kb_path"
  : "${AGENTS_KB_PATH:=$DEFAULT_KB_DIR}"
  : "${RCLONE_REMOTE:=notes}"
  : "${KB_SUBPATH:=agents-knowledge-base}"
  : "${BACKUP_KEEP:=1}"
  : "${RCLONE_EXTRA_FLAGS:=}"
}

load_env() {
  load_env_if_present
  : "${RCLONE_REMOTE:?RCLONE_REMOTE must not be empty}"
  : "${KB_SUBPATH:?KB_SUBPATH must not be empty}"
  [[ "$KB_SUBPATH" != *".."* ]] || die "invalid KB_SUBPATH: $KB_SUBPATH"
  KB_SUBPATH="${KB_SUBPATH#/}"
  KB_SUBPATH="${KB_SUBPATH%/}"
  [[ -n "$KB_SUBPATH" ]] || die "KB_SUBPATH must not be empty (refusing to target vault root)"
}

remote_root() {
  printf '%s:%s' "$RCLONE_REMOTE" "$KB_SUBPATH"
}

require_local() {
  local mode="${1:-must-exist}"
  [[ -n "${AGENTS_KB_PATH:-}" ]] || die "AGENTS_KB_PATH is empty"
  if [[ "$mode" == "--create" ]]; then
    if [[ ! -d "$AGENTS_KB_PATH" ]]; then
      mkdir -p "$AGENTS_KB_PATH"
      log "created local KB directory: $AGENTS_KB_PATH"
    fi
  else
    [[ -d "$AGENTS_KB_PATH" ]] || die "local KB directory does not exist yet: $AGENTS_KB_PATH — run: $0 pull"
  fi
}

require_config() {
  [[ -f "$RCLONE_CONFIG_FILE" ]] || die "rclone.conf missing — run: $0 setup"
}

validate_relpath() {
  local p="$1"
  [[ "$p" != /* && "$p" != *".."* ]] || die "path must be relative inside agents-knowledge-base (no leading / or ..): $p"
}

rclone_base() {
  # Always pin --config to this skill's own config file; never touch ~/.config/rclone.
  # shellcheck disable=SC2086
  rclone --config "$RCLONE_CONFIG_FILE" $RCLONE_EXTRA_FLAGS "$@"
}

rclone_filtered() {
  local filter_args=()
  [[ -f "$FILTER_FILE" ]] && filter_args=(--filter-from "$FILTER_FILE")
  rclone_base ${filter_args[@]+"${filter_args[@]}"} "$@"
}

ts() { date -u +'%Y%m%dT%H%M%SZ'; }

per_run_log() {
  local name="$1"
  echo "$LOG_DIR/$(ts)-${name}.log"
}

append_master_log() {
  printf '%s [%s] %s\n' "$(date -u +'%Y-%m-%dT%H:%M:%SZ')" "$1" "$2" >> "$LOG_DIR/sync.log"
}

backup_local() {
  [[ -d "$AGENTS_KB_PATH" ]] || return 0
  # Skip backup if local directory has no files yet (fresh first pull)
  if [[ -z "$(ls -A "$AGENTS_KB_PATH" 2>/dev/null || true)" ]]; then
    return 0
  fi
  local dest="$BACKUP_DIR/latest"
  if [[ -d "$dest" ]]; then
    rm -rf "$dest"
  fi
  mkdir -p "$dest"
  log "backing up $AGENTS_KB_PATH → $dest"
  rclone --config "$RCLONE_CONFIG_FILE" copy "$AGENTS_KB_PATH" "$dest" >/dev/null
}

baseline_present() {
  compgen -G "$BISYNC_WORKDIR/*.lst" >/dev/null 2>&1
}

clean_failed_baseline() {
  rm -f "$BISYNC_WORKDIR"/*.lst-new "$BISYNC_WORKDIR"/*.lst-err 2>/dev/null || true
}

scan_conflicts() {
  find "$AGENTS_KB_PATH" -type f \( -name '*.conflict1*' -o -name '*.conflict2*' \) 2>/dev/null
}

translate_glob() {
  local g="$1"
  g="${g#./}"
  validate_relpath "$g"
  if [[ "$g" == *'*'* || "$g" == *'?'* || "$g" == *'['* ]]; then
    printf '%s' "$g"
  elif [[ "$g" == */ ]]; then
    printf '/%s**' "$g"
  elif [[ -n "${AGENTS_KB_PATH:-}" && -d "$AGENTS_KB_PATH/$g" ]]; then
    printf '/%s/**' "$g"
  elif [[ -n "${AGENTS_KB_PATH:-}" && -f "$AGENTS_KB_PATH/$g" ]]; then
    printf '/%s' "$g"
  elif [[ "$g" == */* ]]; then
    printf '/%s' "$g"
  else
    printf '**%s**' "$g"
  fi
}

# ---------- subcommands -------------------------------------------------------
cmd_setup() {
  exec bash "$SCRIPT_DIR/setup.sh" "$@"
}

cmd_path() {
  load_env_if_present
  printf '%s\n' "$AGENTS_KB_PATH"
}

cmd_ls() {
  require_bin rclone; require_config; load_env
  local sub="${1:-}"
  local target
  target="$(remote_root)"
  if [[ -n "$sub" ]]; then
    sub="${sub#./}"
    sub="${sub#/}"
    sub="${sub%/}"
    validate_relpath "$sub"
    target="${target}/${sub}"
  fi
  rclone_filtered lsf -R --files-only "$target" | sort
}

cmd_pull() {
  require_bin rclone; require_config; load_env
  local raw=""
  local dry=()
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --dry-run) dry=(--dry-run) ;;
      *)
        [[ -z "$raw" ]] || die "unexpected extra argument: $1"
        raw="$1"
        ;;
    esac
    shift
  done

  if [[ ${#dry[@]} -eq 0 ]]; then
    require_local --create
    backup_local
  fi

  local filter_args=()
  [[ -f "$FILTER_FILE" ]] && filter_args=(--filter-from "$FILTER_FILE")

  local label="all"
  if [[ -n "$raw" ]]; then
    local glob
    glob="$(translate_glob "$raw")"
    label="$glob"
    filter_args+=(--filter "+ $glob" --filter "- **")
  fi

  local logf; logf="$(per_run_log pull)"
  log "pull '$label' from $(remote_root) → $AGENTS_KB_PATH (log: $logf)"
  rclone_base ${filter_args[@]+"${filter_args[@]}"} copy "$(remote_root)" "$AGENTS_KB_PATH" \
    --create-empty-src-dirs \
    --log-file "$logf" --log-level INFO \
    ${dry[@]+"${dry[@]}"}
  append_master_log PULL "glob='$label' dry=${#dry[@]}"
  if [[ ${#dry[@]} -gt 0 ]]; then
    cat "$logf"
  fi
}

cmd_push() {
  require_bin rclone; require_config; load_env; require_local
  [[ $# -ge 1 ]] || die "usage: $0 push <glob-or-relative-path> [--dry-run]"
  local raw=""
  local dry=()
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --dry-run) dry=(--dry-run) ;;
      *)
        [[ -z "$raw" ]] || die "unexpected extra argument: $1"
        raw="$1"
        ;;
    esac
    shift
  done
  [[ -n "$raw" ]] || die "push requires an explicit relative path or glob inside $AGENTS_KB_PATH"

  local glob
  glob="$(translate_glob "$raw")"
  local filter_args=()
  [[ -f "$FILTER_FILE" ]] && filter_args=(--filter-from "$FILTER_FILE")
  filter_args+=(--filter "+ $glob" --filter "- **")

  local logf; logf="$(per_run_log push)"
  log "push '$glob' from $AGENTS_KB_PATH → $(remote_root) (log: $logf)"
  rclone_base ${filter_args[@]+"${filter_args[@]}"} copy "$AGENTS_KB_PATH" "$(remote_root)" \
    --create-empty-src-dirs \
    --log-file "$logf" --log-level INFO \
    ${dry[@]+"${dry[@]}"}
  append_master_log PUSH "glob='$glob' dry=${#dry[@]}"
  if [[ ${#dry[@]} -gt 0 ]]; then
    cat "$logf"
  fi
}

cmd_init() {
  require_bin rclone; require_config; load_env; require_local --create
  local force=0
  [[ "${1:-}" == "--force" ]] && force=1
  if baseline_present && [[ $force -eq 0 ]]; then
    die "bisync baseline already exists in $BISYNC_WORKDIR — pass --force to recreate"
  fi
  clean_failed_baseline
  backup_local
  local logf; logf="$(per_run_log init)"
  log "establishing bisync baseline ($(remote_root)) → $logf"
  rclone_filtered bisync "$AGENTS_KB_PATH" "$(remote_root)" \
    --workdir "$BISYNC_WORKDIR" \
    --resync \
    --create-empty-src-dirs \
    --modify-window 1s \
    --log-file "$logf" \
    --log-level INFO
  append_master_log INIT "ok"
  log "baseline created"
}

cmd_sync() {
  require_bin rclone; require_config; load_env; require_local
  baseline_present || die "no bisync baseline — run: $0 init"
  local existing_conflicts; existing_conflicts="$(scan_conflicts || true)"
  if [[ -n "$existing_conflicts" ]]; then
    log "UNRESOLVED CONFLICTS exist — resolve before running bisync:"
    printf '%s\n' "$existing_conflicts" | sed 's/^/  /' >&2
    exit 2
  fi
  backup_local
  local logf; logf="$(per_run_log bisync)"
  log "bidirectional sync ($AGENTS_KB_PATH <-> $(remote_root)) → $logf"
  if ! rclone_filtered bisync "$AGENTS_KB_PATH" "$(remote_root)" \
        --workdir "$BISYNC_WORKDIR" \
        --create-empty-src-dirs \
        --modify-window 1s \
        --conflict-resolve none \
        --conflict-loser pathname \
        --conflict-suffix conflict1,conflict2 \
        --log-file "$logf" \
        --log-level INFO; then
    append_master_log BISYNC "rclone returned non-zero — see $logf"
  else
    append_master_log BISYNC "ok"
  fi
  local conflicts; conflicts="$(scan_conflicts || true)"
  if [[ -n "$conflicts" ]]; then
    log "CONFLICTS detected — surface to owner before next sync:"
    printf '%s\n' "$conflicts" | sed 's/^/  /' >&2
    exit 2
  fi
  log "bisync complete"
}

cmd_status() {
  load_env_if_present
  local local_note=""
  if [[ "$AGENTS_KB_PATH" == "$DEFAULT_KB_DIR" ]]; then
    local_note=" (default)"
  fi
  local local_exists="missing (will auto-create on pull)"
  [[ -d "$AGENTS_KB_PATH" ]] && local_exists="exists"
  echo "skill dir : $SKILL_DIR"
  echo "config    : $RCLONE_CONFIG_FILE $( [[ -f $RCLONE_CONFIG_FILE ]] && echo OK || echo MISSING )"
  echo "env       : $ENV_FILE $( [[ -f $ENV_FILE ]] && echo OK || echo 'OPTIONAL (using defaults)' )"
  echo "filter    : $FILTER_FILE $( [[ -f $FILTER_FILE ]] && echo OK || echo MISSING )"
  echo "remote    : ${RCLONE_REMOTE}:${KB_SUBPATH}"
  echo "local     : ${AGENTS_KB_PATH}${local_note} [${local_exists}]"
  echo "baseline  : $( baseline_present && echo present || echo absent )"
  echo "backup    : $( [[ -d $BACKUP_DIR/latest ]] && echo present || echo none )"
  if [[ -d "${AGENTS_KB_PATH}" ]]; then
    local c; c="$(scan_conflicts || true)"
    if [[ -n "$c" ]]; then
      echo "conflicts :"
      printf '%s\n' "$c" | sed 's/^/  /'
    else
      echo "conflicts : none"
    fi
  fi
  if [[ -f "$LOG_DIR/sync.log" ]]; then
    echo "last log  :"
    tail -n 5 "$LOG_DIR/sync.log" | sed 's/^/  /'
  fi
}

# ---------- dispatcher --------------------------------------------------------
main() {
  local sub="${1:-status}"; shift || true
  case "$sub" in
    setup)             cmd_setup  "$@" ;;
    status)            cmd_status "$@" ;;
    path)              cmd_path   "$@" ;;
    ls|list)           cmd_ls     "$@" ;;
    pull|download|get) cmd_pull   "$@" ;;
    push|upload|put)   cmd_push   "$@" ;;
    init)              cmd_init   "$@" ;;
    sync|bisync)       cmd_sync   "$@" ;;
    -h|--help|help)
      sed -n '2,17p' "$0"
      ;;
    *)
      die "unknown subcommand: $sub (try: setup | status | path | ls | pull | push | init | sync)"
      ;;
  esac
}

main "$@"
