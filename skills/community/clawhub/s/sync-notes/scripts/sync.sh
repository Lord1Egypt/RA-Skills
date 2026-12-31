#!/usr/bin/env bash
# sync-notes — rclone-based bidirectional sync between $CLOUD_NOTES_PATH and a
# Cloudflare R2 crypt remote. All paths are derived from this script's location.
#
# Usage:
#   sync.sh setup
#   sync.sh init [--force]
#   sync.sh bisync [--dry-run]
#   sync.sh diff
#   sync.sh ls [subpath]
#   sync.sh download <glob> [--dry-run]
#   sync.sh upload <glob> [--dry-run]
#   sync.sh status

set -euo pipefail

# ---------- path resolution (relative to this script) -------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
CONFIG_DIR="$SKILL_DIR/config"
STATE_DIR="$SKILL_DIR/state"
LOG_DIR="$SKILL_DIR/logs"
BACKUP_DIR="$SKILL_DIR/backups"
RCLONE_CONFIG_FILE="$CONFIG_DIR/rclone.conf"
ENV_FILE="$CONFIG_DIR/.env"
FILTER_FILE="$CONFIG_DIR/filter.txt"
BISYNC_WORKDIR="$STATE_DIR/bisync"
LOCK_DIR="$STATE_DIR/.sync.lock"
LOCK_HELD=0
TMP_FILTER_FILE=""

mkdir -p "$STATE_DIR" "$LOG_DIR" "$BACKUP_DIR" "$BISYNC_WORKDIR"

# ---------- helpers -----------------------------------------------------------
log() { printf '[sync-notes] %s\n' "$*" >&2; }
die() { log "ERROR: $*"; exit 1; }

cleanup() {
  if [[ -n "$TMP_FILTER_FILE" && -f "$TMP_FILTER_FILE" ]]; then
    rm -f "$TMP_FILTER_FILE" || true
  fi
  if [[ $LOCK_HELD -eq 1 ]]; then
    rm -rf "$LOCK_DIR" || true
    LOCK_HELD=0
  fi
}
trap cleanup EXIT

acquire_lock() {
  if mkdir "$LOCK_DIR" 2>/dev/null; then
    printf '%s\n' "$$" > "$LOCK_DIR/pid"
    LOCK_HELD=1
    return 0
  fi
  # Recover stale lock if holder PID is no longer running
  if [[ -f "$LOCK_DIR/pid" ]]; then
    local old_pid
    old_pid="$(cat "$LOCK_DIR/pid" 2>/dev/null || true)"
    if [[ -n "$old_pid" ]] && ! kill -0 "$old_pid" 2>/dev/null; then
      log "removing stale lock held by dead PID $old_pid"
      rm -rf "$LOCK_DIR"
      if mkdir "$LOCK_DIR" 2>/dev/null; then
        printf '%s\n' "$$" > "$LOCK_DIR/pid"
        LOCK_HELD=1
        return 0
      fi
    fi
    die "another sync-notes process is already running (PID $old_pid)"
  fi
  die "another sync-notes process is already running (lock: $LOCK_DIR)"
}

require_bin() {
  command -v "$1" >/dev/null 2>&1 || die "missing dependency: $1"
}

load_env() {
  [[ -f "$ENV_FILE" ]] || die "config missing — run: $0 setup"
  local caller_path="${CLOUD_NOTES_PATH:-}"
  # shellcheck disable=SC1090
  set -a; source "$ENV_FILE"; set +a
  # Explicit caller env overrides config/.env
  [[ -n "$caller_path" ]] && CLOUD_NOTES_PATH="$caller_path"
  : "${RCLONE_REMOTE:?RCLONE_REMOTE not set in $ENV_FILE}"
  : "${BACKUP_KEEP:=1}"
  : "${RCLONE_EXTRA_FLAGS:=}"
}

require_local() {
  [[ -n "${CLOUD_NOTES_PATH:-}" ]] || die "CLOUD_NOTES_PATH is not set (export it or set it in $ENV_FILE)"
  [[ -d "$CLOUD_NOTES_PATH" ]]    || die "CLOUD_NOTES_PATH is not a directory: $CLOUD_NOTES_PATH"
}

require_config() {
  [[ -f "$RCLONE_CONFIG_FILE" ]] || die "rclone.conf missing — run: $0 setup"
}

rclone_run() {
  # Always pin --config to our file; never touch ~/.config/rclone.
  local filter_args=()
  [[ -f "$FILTER_FILE" ]] && filter_args=(--filter-from "$FILTER_FILE")
  local extra_args=()
  if [[ -n "${RCLONE_EXTRA_FLAGS:-}" ]]; then
    # shellcheck disable=SC2206
    read -r -a extra_args <<< "$RCLONE_EXTRA_FLAGS"
  fi
  rclone --config "$RCLONE_CONFIG_FILE" \
    ${filter_args[@]+"${filter_args[@]}"} \
    ${extra_args[@]+"${extra_args[@]}"} \
    "$@"
}

rclone_run_with_glob() {
  # Safely combine exclude rules from filter.txt with a single include glob
  # (avoids mixing --filter-from and --include in rclone).
  local glob="$1"; shift
  TMP_FILTER_FILE="$(mktemp "${TMPDIR:-/tmp}/sync-notes-filter.XXXXXX")"
  if [[ -f "$FILTER_FILE" ]]; then
    # Keep exclude rules ("- ...") ahead of the glob include so .obsidian/, .DS_Store, etc. stay excluded.
    grep -E '^[[:space:]]*-' "$FILTER_FILE" > "$TMP_FILTER_FILE" || true
  fi
  printf '+ %s\n- **\n' "$glob" >> "$TMP_FILTER_FILE"
  local extra_args=()
  if [[ -n "${RCLONE_EXTRA_FLAGS:-}" ]]; then
    # shellcheck disable=SC2206
    read -r -a extra_args <<< "$RCLONE_EXTRA_FLAGS"
  fi
  rclone --config "$RCLONE_CONFIG_FILE" \
    --filter-from "$TMP_FILTER_FILE" \
    ${extra_args[@]+"${extra_args[@]}"} \
    "$@"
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
  require_local
  local dest="$BACKUP_DIR/latest"
  if [[ -d "$dest" ]]; then
    rm -rf "$dest"
  fi
  mkdir -p "$dest"
  log "backing up $CLOUD_NOTES_PATH → $dest"
  local filter_args=()
  [[ -f "$FILTER_FILE" ]] && filter_args=(--filter-from "$FILTER_FILE")
  rclone --config "$RCLONE_CONFIG_FILE" ${filter_args[@]+"${filter_args[@]}"} copy "$CLOUD_NOTES_PATH" "$dest" >/dev/null
}

baseline_present() {
  # rclone bisync stores listing files in --workdir keyed off the path pair.
  # A successful resync leaves .lst (not just .lst-new) files behind.
  compgen -G "$BISYNC_WORKDIR/*.lst" >/dev/null 2>&1
}

clean_failed_baseline() {
  # Wipe partial bisync state so --resync can start clean.
  rm -f "$BISYNC_WORKDIR"/*.lst-new "$BISYNC_WORKDIR"/*.lst-err 2>/dev/null || true
}

scan_conflicts() {
  find "$CLOUD_NOTES_PATH" -type f \( -name '*.conflict1*' -o -name '*.conflict2*' \) 2>/dev/null
}

translate_glob() {
  # Pass-through if user already supplied wildcards or a slash;
  # otherwise broaden a bare keyword to **keyword**.
  local g="$1"
  if [[ "$g" == *'*'* || "$g" == *'?'* || "$g" == *'['* || "$g" == */* ]]; then
    printf '%s' "$g"
  else
    printf '**%s**' "$g"
  fi
}

# ---------- subcommands -------------------------------------------------------
cmd_setup() {
  exec bash "$SCRIPT_DIR/setup.sh" "$@"
}

cmd_init() {
  require_bin rclone; require_config; load_env; require_local
  acquire_lock
  local force=0
  [[ "${1:-}" == "--force" ]] && force=1
  if baseline_present && [[ $force -eq 0 ]]; then
    die "bisync baseline already exists in $BISYNC_WORKDIR — pass --force to recreate"
  fi
  clean_failed_baseline
  backup_local
  local logf; logf="$(per_run_log init)"
  log "establishing bisync baseline (--resync) → $logf"
  rclone_run bisync "$CLOUD_NOTES_PATH" "${RCLONE_REMOTE}:" \
    --workdir "$BISYNC_WORKDIR" \
    --resync \
    --create-empty-src-dirs \
    --modify-window 1s \
    --log-file "$logf" \
    --log-level INFO
  append_master_log INIT "ok"
  log "baseline created"
}

cmd_bisync() {
  require_bin rclone; require_config; load_env; require_local
  acquire_lock
  baseline_present || die "no bisync baseline — run: $0 init"
  local dry=() dry_label=""
  if [[ "${1:-}" == "--dry-run" ]]; then
    dry=(--dry-run)
    dry_label=" (dry-run)"
  fi

  local existing_conflicts; existing_conflicts="$(scan_conflicts || true)"
  if [[ -n "$existing_conflicts" ]]; then
    log "REFUSING bisync — unresolved conflict files present:"
    printf '%s\n' "$existing_conflicts" | sed 's/^/  /' >&2
    exit 2
  fi

  if [[ ${#dry[@]} -eq 0 ]]; then
    backup_local
  fi

  local logf; logf="$(per_run_log bisync)"
  log "bidirectional sync${dry_label} → $logf"
  local rc=0
  if ! rclone_run bisync "$CLOUD_NOTES_PATH" "${RCLONE_REMOTE}:" \
        --workdir "$BISYNC_WORKDIR" \
        --create-empty-src-dirs \
        --modify-window 1s \
        --conflict-resolve none \
        --conflict-loser pathname \
        --conflict-suffix conflict1,conflict2 \
        --log-file "$logf" \
        --log-level INFO \
        ${dry[@]+"${dry[@]}"}; then
    rc=$?
    append_master_log BISYNC "rclone returned non-zero ($rc) — see $logf"
  else
    append_master_log BISYNC "ok${dry_label}"
  fi

  if [[ ${#dry[@]} -gt 0 ]]; then
    cat "$logf" >&2
    return "$rc"
  fi

  local conflicts; conflicts="$(scan_conflicts || true)"
  if [[ -n "$conflicts" ]]; then
    log "CONFLICTS detected — review before next sync:"
    printf '%s\n' "$conflicts" | sed 's/^/  /' >&2
    exit 2
  fi
  if [[ $rc -ne 0 ]]; then
    log "bisync failed (exit $rc) — see $logf"
    return "$rc"
  fi
  log "bisync complete"
}

cmd_diff() {
  require_bin rclone; require_config; load_env; require_local
  log "checking differences between $CLOUD_NOTES_PATH and ${RCLONE_REMOTE}: (read-only)"
  echo "=== Size & presence check (rclone check) ==="
  rclone_run check "$CLOUD_NOTES_PATH" "${RCLONE_REMOTE}:" --one-way 2>&1 | sed 's/^/  /' || true
  echo "=== Reverse check (remote → local) ==="
  rclone_run check "${RCLONE_REMOTE}:" "$CLOUD_NOTES_PATH" --one-way 2>&1 | sed 's/^/  /' || true
  if baseline_present; then
    echo "=== Planned bisync actions (--dry-run) ==="
    rclone_run bisync "$CLOUD_NOTES_PATH" "${RCLONE_REMOTE}:" \
      --workdir "$BISYNC_WORKDIR" \
      --create-empty-src-dirs \
      --modify-window 1s \
      --dry-run 2>&1 | grep -E 'Queue|Path|ERROR|NOTICE|Skipped|copy|delete|rename' || true
  else
    echo "=== Bisync preview skipped (no baseline yet — run: $0 init) ==="
  fi
}

cmd_ls() {
  require_bin rclone; require_config; load_env
  local sub="${1:-}"
  sub="${sub#/}"
  local target="${RCLONE_REMOTE}:"
  [[ -n "$sub" ]] && target="${RCLONE_REMOTE}:${sub}"
  rclone_run lsf -R --files-only "$target"
}

cmd_download() {
  require_bin rclone; require_config; load_env; require_local
  acquire_lock
  [[ $# -ge 1 ]] || die "usage: $0 download <glob> [--dry-run]"
  local raw="$1"; shift || true
  local glob; glob="$(translate_glob "$raw")"
  local dry=() dry_label=""
  if [[ "${1:-}" == "--dry-run" ]]; then
    dry=(--dry-run)
    dry_label=" (dry-run)"
  fi
  if [[ ${#dry[@]} -eq 0 ]]; then
    backup_local
  fi
  local logf; logf="$(per_run_log download)"
  log "download '$glob'${dry_label} → $CLOUD_NOTES_PATH (log: $logf)"
  rclone_run_with_glob "$glob" copy "${RCLONE_REMOTE}:" "$CLOUD_NOTES_PATH" \
    --create-empty-src-dirs \
    --log-file "$logf" --log-level INFO \
    ${dry[@]+"${dry[@]}"}
  if [[ ${#dry[@]} -gt 0 ]]; then
    cat "$logf" >&2
  fi
  append_master_log DOWNLOAD "glob='$glob' dry=${#dry[@]}"
}

cmd_upload() {
  require_bin rclone; require_config; load_env; require_local
  acquire_lock
  [[ $# -ge 1 ]] || die "usage: $0 upload <glob> [--dry-run]"
  local raw="$1"; shift || true
  local glob; glob="$(translate_glob "$raw")"
  local dry=() dry_label=""
  if [[ "${1:-}" == "--dry-run" ]]; then
    dry=(--dry-run)
    dry_label=" (dry-run)"
  fi
  local logf; logf="$(per_run_log upload)"
  log "upload '$glob'${dry_label} → ${RCLONE_REMOTE}: (log: $logf)"
  rclone_run_with_glob "$glob" copy "$CLOUD_NOTES_PATH" "${RCLONE_REMOTE}:" \
    --create-empty-src-dirs \
    --log-file "$logf" --log-level INFO \
    ${dry[@]+"${dry[@]}"}
  if [[ ${#dry[@]} -gt 0 ]]; then
    cat "$logf" >&2
  fi
  append_master_log UPLOAD "glob='$glob' dry=${#dry[@]}"
}

cmd_status() {
  load_env 2>/dev/null || true
  echo "skill dir : $SKILL_DIR"
  echo "config    : $RCLONE_CONFIG_FILE $( [[ -f $RCLONE_CONFIG_FILE ]] && echo OK || echo MISSING )"
  echo "env       : $ENV_FILE $( [[ -f $ENV_FILE ]] && echo OK || echo MISSING )"
  echo "filter    : $FILTER_FILE $( [[ -f $FILTER_FILE ]] && echo OK || echo MISSING )"
  echo "remote    : ${RCLONE_REMOTE:-<unset>}:"
  echo "local     : ${CLOUD_NOTES_PATH:-<unset>}"
  echo "baseline  : $( baseline_present && echo present || echo absent )"
  echo "lock      : $( [[ -d $LOCK_DIR ]] && echo "locked (PID $(cat "$LOCK_DIR/pid" 2>/dev/null || echo '?'))" || echo free )"
  echo "backup    : $( [[ -d $BACKUP_DIR/latest ]] && echo present || echo none )"
  if [[ -n "${CLOUD_NOTES_PATH:-}" && -d "${CLOUD_NOTES_PATH:-}" ]]; then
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
  local sub="${1:-bisync}"; shift || true
  case "$sub" in
    setup)             cmd_setup    "$@" ;;
    init)              cmd_init     "$@" ;;
    bisync|sync|"")    cmd_bisync   "$@" ;;
    diff|check)        cmd_diff     "$@" ;;
    ls|list)           cmd_ls       "$@" ;;
    download|pull|get) cmd_download "$@" ;;
    upload|push|put)   cmd_upload   "$@" ;;
    status)            cmd_status   "$@" ;;
    -h|--help|help)
      sed -n '2,15p' "$0"
      ;;
    *)
      die "unknown subcommand: $sub (try: setup | init | bisync | diff | ls | download | upload | status)"
      ;;
  esac
}

main "$@"
