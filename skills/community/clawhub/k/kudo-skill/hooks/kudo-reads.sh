#!/bin/sh
# Claude Code runs this before somebody reads or searches a file. An agent of a kudo review may open its brief and the
# files that the brief names, and nothing else: no restricted folder, no other client, no answer of another agent.
# It writes every try into reads.log, and "kudo prepare" checks that file. Nobody else is affected.
# Exit code 2 refuses the call, and the agent gets the text as the reason.
set -u
umask 077
input=$(tr '\n' ' ')

# A value of the JSON on the input. One with a quote or a backslash is empty here, and so it is refused
value() { printf '%s' "$input" | sed -n "s/.*[{,][[:space:]]*\"$1\"[[:space:]]*:[[:space:]]*\"\([^\"\\\\]*\)\".*/\1/p"; }

# Everybody else may go on. A field inside of a text has a backslash before its quotes, so it does not count
printf '%s' "$input" | grep -qE '"agent_type"[[:space:]]*:[[:space:]]*"(kudo-scan:)?kudo-(log-reader|analyst|validator)"' || exit 0
agent=$(value agent_type) agent=${agent#kudo-scan:}          # in a skill, Claude Code puts the name of the skill first

# Each of these stands once in a call. A second one would be a trick, because only one of them can be checked
once() { [ "$(printf '%s' "$input" | grep -oE "[{,][[:space:]]*\"($1)\"[[:space:]]*:" | wc -l)" -le 1 ]; }

id=$(value agent_id) file='' brief='' review=''
case $(value tool_name) in Read) file=$(value file_path) ;; Grep) file=$(value path) ;; esac

answer() {          # answer WORD: into the log of this review
  [ -z "$review" ] || printf '%s\t%s\t%s\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$id" "$agent" "$1" "${file:-a path that cannot be read}" >> "$review/reads.log"
}
refuse() {
  answer refused
  echo "Refused: $1 Read your brief, and only the files that it names." >&2
  exit 2
}

case $id in '' | *[!A-Za-z0-9_-]*) refuse "This agent has no usable ID." ;; esac
memory=${XDG_CACHE_HOME:-$HOME/.cache}/kudo-review
if [ -f "$memory/$id" ]; then
  brief=$(cat "$memory/$id") review=${brief%/briefs/*}
fi
for field in agent_type agent_id tool_name 'file_path|path'; do once "$field" || refuse "This call has a field twice."; done
case $file in '' | [!/]* | */../* | */./* | *//*) refuse "This is not the complete path of one file." ;; esac

if [ -z "$brief" ]; then
  # The first file must be the brief. Until then, nothing from a scanned system has reached the agent
  case $agent:${file##*/} in
    kudo-log-reader:logs-*.md | kudo-analyst:combine.md | kudo-analyst:write-*.md | kudo-validator:claims-*.md | kudo-validator:again-*.md) ;;
    *) refuse "The first file is not a brief for $agent." ;;
  esac
  case $file in */assessments/AS-[0-9]*/briefs/*) ;; *) refuse "The first file is not a brief." ;; esac
  if [ -L "$file" ] || [ ! -f "$file" ]; then refuse "There is no such brief."; fi
  review=${file%/briefs/*}
  mkdir -p "$memory" && printf '%s' "$file" > "$memory/$id" || exit 2
  find "$memory" -type f -mtime +1 -exec rm -f {} + 2> /dev/null      # the path holds the name of the engagement
elif [ "$file" != "$brief" ] && ! grep -qF -- "\`$file\`" "$brief"; then
  refuse "Your brief does not name $file."
fi
answer read
