#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage:
  codex-delegate.sh --prompt TEXT [options]
  command | codex-delegate.sh --prompt TEXT [options]

Options:
  --cwd PATH                  Run Codex from PATH. Default: current directory.
  --prompt TEXT               Task prompt to send to Codex.
  --prompt-file PATH          Read the task prompt from PATH.
  --stdin-file PATH           Read additional context from PATH and pipe it to Codex.
  --sandbox MODE              read-only or workspace-write.
                              Default: read-only.
  --approve-write             Required for workspace-write.
  --json-log PATH             Capture Codex JSONL events to PATH and print final answer.
  --output PATH               Write Codex final message to PATH.
  --ephemeral                 Accepted for compatibility; all sessions are ephemeral.
  -h, --help                  Show this help.

Set CODEX_DELEGATE_BIN to a trusted absolute executable path and
CODEX_DELEGATE_SHA256 to its verified SHA-256. Codex may send task and repository
context to the provider configured in its local settings.
USAGE
}

cwd="."
prompt=""
prompt_file=""
stdin_file=""
sandbox="read-only"
json_log=""
output_file=""
approve_write=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --cwd)
      cwd="${2:?--cwd requires a path}"
      shift 2
      ;;
    --prompt)
      prompt="${2:?--prompt requires text}"
      shift 2
      ;;
    --prompt-file)
      prompt_file="${2:?--prompt-file requires a path}"
      shift 2
      ;;
    --stdin-file)
      stdin_file="${2:?--stdin-file requires a path}"
      shift 2
      ;;
    --sandbox)
      sandbox="${2:?--sandbox requires a mode}"
      shift 2
      ;;
    --json-log)
      json_log="${2:?--json-log requires a path}"
      shift 2
      ;;
    --output)
      output_file="${2:?--output requires a path}"
      shift 2
      ;;
    --ephemeral)
      shift
      ;;
    --approve-write)
      approve_write=true
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

case "$sandbox" in
  read-only) ;;
  workspace-write)
    if [[ "$approve_write" != true ]]; then
      echo "Workspace writes require explicit approval (--approve-write)." >&2
      exit 2
    fi
    ;;
  *)
    echo "--sandbox must be read-only or workspace-write" >&2
    exit 2
    ;;
esac

if [[ -n "$prompt_file" ]]; then
  if [[ -n "$prompt" ]]; then
    echo "Use either --prompt or --prompt-file, not both." >&2
    exit 2
  fi
  prompt="$(<"$prompt_file")"
fi

if [[ -z "$prompt" && -z "$stdin_file" && -t 0 ]]; then
  echo "Provide --prompt, --prompt-file, --stdin-file, or pipe a full prompt on stdin." >&2
  usage >&2
  exit 2
fi

if [[ ! -d "$cwd" ]]; then
  echo "--cwd does not exist or is not a directory: $cwd" >&2
  exit 2
fi

codex_bin="${CODEX_DELEGATE_BIN:-}"
expected_digest="${CODEX_DELEGATE_SHA256:-}"
if [[ "$codex_bin" != /* || ! -f "$codex_bin" || ! -x "$codex_bin" ||
      ! "$expected_digest" =~ ^[0-9a-f]{64}$ ]]; then
  echo "Configure a verified absolute Codex executable and SHA-256 digest." >&2
  exit 2
fi
if command -v sha256sum >/dev/null 2>&1; then
  digest="$(sha256sum <"$codex_bin")"
else
  digest="$(shasum -a 256 <"$codex_bin")"
fi
if [[ "${digest%% *}" != "$expected_digest" ]]; then
  echo "Codex executable digest does not match." >&2
  exit 2
fi

cwd="$(cd "$cwd" && pwd -P)"
repo="$(git -C "$cwd" rev-parse --show-toplevel)"
repo="$(cd "$repo" && pwd -P)"

output_target() {
  local requested="$1" parent base
  if [[ "$requested" != /* ]]; then requested="$cwd/$requested"; fi
  base="$(basename -- "$requested")"
  parent="$(cd "$(dirname -- "$requested")" && pwd -P)" || return 1
  if [[ "$parent" != "$repo" && "$parent" != "$repo/"* ]] ||
     [[ "$parent/" == */.git/* || "$base" == .git || "$base" == . || "$base" == .. ||
        -e "$parent/$base" || -L "$parent/$base" ]]; then
    echo "Output must be a new file in an existing directory inside the repository." >&2
    return 1
  fi
  printf '%s/%s\n' "$parent" "$base"
}

if [[ -n "$json_log" ]]; then json_log="$(output_target "$json_log")"; fi
if [[ -n "$output_file" ]]; then output_file="$(output_target "$output_file")"; fi
if [[ -n "$json_log" && "$json_log" == "$output_file" ]]; then
  echo "JSON log and final output paths must differ." >&2
  exit 2
fi
cmd=("$codex_bin" -a never exec --sandbox "$sandbox" --ephemeral)
umask 077
tmp_dir="$(mktemp -d "${TMPDIR:-/tmp}/openclaw-codex.XXXXXX")"
trap 'rm -f -- "$tmp_dir/final.md" "$tmp_dir/events.jsonl"; rmdir -- "$tmp_dir"' EXIT
if [[ -n "$json_log" ]]; then
  cmd+=(--json)
fi

if [[ -n "$output_file" || -n "$json_log" ]]; then
  cmd+=(-o "$tmp_dir/final.md")
fi

# Force saved Codex CLI auth instead of inline API-key authentication.
unset OPENAI_API_KEY CODEX_API_KEY
echo "Delegating to the configured Codex provider; approved context may leave this machine." >&2

run_codex() {
  if [[ -n "$stdin_file" ]]; then
    if [[ -n "$prompt" ]]; then
      "${cmd[@]}" -- "$prompt" <"$stdin_file"
    else
      "${cmd[@]}" - <"$stdin_file"
    fi
  elif [[ ! -t 0 ]]; then
    if [[ -n "$prompt" ]]; then
      "${cmd[@]}" -- "$prompt"
    else
      "${cmd[@]}" -
    fi
  else
    "${cmd[@]}" -- "$prompt"
  fi
}

if [[ -n "$json_log" ]]; then
  (set -o noclobber; cd "$cwd" && run_codex) >|"$tmp_dir/events.jsonl" || {
    rm -f -- "$tmp_dir/events.jsonl"
    exit 1
  }
  json_log="$(output_target "$json_log")"
  (set -o noclobber; cat "$tmp_dir/events.jsonl" >"$json_log")
  rm -f -- "$tmp_dir/events.jsonl"
  if [[ -s "$tmp_dir/final.md" ]]; then
    cat "$tmp_dir/final.md"
  else
    echo "Codex completed, but no final message was written. JSONL log: $json_log" >&2
  fi
else
  (cd "$cwd" && run_codex)
fi

if [[ -n "$output_file" ]]; then
  output_file="$(output_target "$output_file")"
  (set -o noclobber; cat "$tmp_dir/final.md" >"$output_file")
fi
