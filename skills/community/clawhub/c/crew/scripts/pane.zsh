#!/bin/zsh
# Runs inside a fresh terminal pane: pane.zsh <tmux-session> <dir> <agent argv...>
# Panes may start with a minimal PATH, so add the usual CLI locations.
emulate -LR zsh
path+=("$HOME/.local/bin" /opt/homebrew/bin /usr/local/bin)
session=$1 dir=$2
shift 2

# Still running (only its window was closed): attach, the agent keeps its environment.
tmux has-session -t "=$session" 2>/dev/null && exec tmux attach-session -t "=$session"

# The tmux server hands every session the environment of whichever pane started it, so
# a second member would see the first one's CMUX_SURFACE_ID, and a member in an iTerm2
# pane could inherit cmux variables that are not its own. Give the agent this pane's
# CMUX_* and nothing else. A private file (mktemp: 0600), not `tmux -e`: some of them
# are credentials, which must not show up in a process's arguments.
# CREW_NO_CMUX_HOOKS=1 (set for reviewers) withholds them: the agent then runs as it
# would outside cmux, without cmux's wrappers, hooks or status reports.
envfile=$(mktemp "${TMPDIR:-/tmp}/crew-env.XXXXXX") || exit 1
{
  print -r -- "unset -m 'CMUX_*'"
  if [[ -n ${CMUX_SURFACE_ID:-} && -z ${CREW_NO_CMUX_HOOKS:-} && ${TERM_PROGRAM:-} != iTerm.app ]]; then
    for v in ${(k)parameters[(I)CMUX_*]}; do
      [[ $v == CMUX_CUA_* && -n ${CMUX_COMPUTER_USE_MCP_DISABLED:-} ]] && continue
      [[ ${(Pt)v} == *export* ]] && print -r -- "export $v=${(qq)${(P)v}}"
    done
  fi
} > "$envfile"

# A login shell gives the agent the same environment as a normal terminal. In cmux the
# login shell drops cmux's wrappers from the front of PATH; put them back, so that cmux
# sees the agent's state (running, idle, waiting for you).
tmux new-session -s "$session" -c "$dir" /bin/zsh -lic '
  [[ -f $1 ]] && source "$1" && rm -f -- "$1"
  shift
  if [[ -n ${CMUX_SURFACE_ID:-} ]]; then
    [[ -d ${CMUX_AGENT_COMMAND_SHIM_ROOT:-} ]] && path=("$CMUX_AGENT_COMMAND_SHIM_ROOT" $path)
    [[ $1 == agy && -x ${CMUX_BUNDLED_CLI_PATH:h}/agy ]] && argv[1]=${CMUX_BUNDLED_CLI_PATH:h}/agy
  fi
  exec "$@"' zsh "$envfile" "$@"
rc=$?
rm -f -- "$envfile"   # normally deleted by the agent's shell as soon as it has read it
exit $rc
