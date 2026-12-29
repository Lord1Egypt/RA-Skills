#!/bin/sh
# Claude Code runs this before it reads, changes or starts something. It protects what belongs to kudo or to the user:
#   - the original output of the tools, because it can hold passwords
#   - the results, the approvals and the report, which only kudo changes
#   - the final report, which only a person makes
# Before kudo contacts a target, the user is asked, in auto mode too. Everything else is left alone: this runs in every
# session. It stops mistakes and simple tricks. It is no sandbox, because a shell has too many ways.
set -u
input=$(cat)
case $input in *[kK][uU][dD][oO]* | *[rR][eE][sS][tT][rR][iI][cC][tT]* | *[aA][sS]-[0-9]* | *[rR]-[0-9]* | *[sS][cC][oO][pP][eE]/* | *[eE][nN][gG][aA][gG][eE][mM][eE][nN][tT][sS]* | *grep* | *rg\ * | *xargs* | *find\ * | *clean*) ;; *) exit 0 ;; esac

# The jobs of kudo in a folder "engagements", here or above. Others have a folder with this name too, and the user can
# have more in it than jobs. That is none of our business. A job has the mark of kudo, or an approval
jobs_at() {
  home=$1 up=0 jobs=''                      # up: how many folders above
  while :; do
    if [ -d "$home/engagements" ]; then
      for job in "$home"/engagements/*; do
        if [ -f "$job/scope/1/approval.json" ] || { [ -f "$job/.ignore" ] && [ "$(head -c 12 "$job/.ignore")" = restricted/ ]; }; then
          jobs="$jobs ${job##*/}"
        fi
      done
      [ -z "$jobs" ] || return 0
    fi
    case $home in */*) home=${home%/*} up=$((up + 1)) ;; *) return 1 ;; esac
  done
}
used=0 all='' homes=''                      # all jobs, and the folders that hold them, one for each line
if jobs_at "$PWD"; then used=1 all=$jobs homes="up:$up"; fi
case $input in *[eE][nN][gG][aA][gG][eE][mM][eE][nN][tT][sS]*)       # the command can also name another folder
  names=$(printf '%s' "$input" | LC_ALL=C sed 's/"transcript_path": *"[^"]*"//' | LC_ALL=C tr "\"' \\\\;|&()<>=," '\n' \
    | LC_ALL=C awk 'length($0) < 4000 && (/[eE][nN][gG][aA][gG][eE][mM][eE][nN][tT][sS]/ || before ~ /^n?(cd|pushd|-C|cwd|:)$/); $0 != "" { before = $0 }' | LC_ALL=C sort -u)
  while IFS= read -r name; do
    case $name in '~/'*) name=${HOME:-}/${name#??} ;; esac
    if jobs_at "$name"; then
      used=1 all="$all $jobs" homes="$homes
$home"
    fi
  done <<EOF
$names
EOF
esac

decision=$(printf '%s' "$input" | tr '\n' ' ' | KUDO_HOMES=$homes KUDO_JOBS=$all LC_ALL=C awk -v q="'" -v used="$used" '
function decoded(s) {                       # \001 and \002 stand for an escaped backslash and an escaped quote
  gsub(/\\n/, "\n", s); gsub(/\\[tr]/, " ", s); gsub(/\\\//, "/", s); gsub(/\002/, "\"", s); gsub(/\001/, "\\", s)
  return s
}
function straight(s, many) {                # one way to write a path, in small letters, as a Mac does not tell them apart
  s = tolower(s); gsub(/\/\/+/, "/", s)
  while (s ~ /\/\.(\/|$)/) if (!sub(/\/\.\//, "/", s)) sub(/\/\.$/, "", s)
  if (many) while (match(s, /\/[^\/ ]+\/\.\.(\/|$)/)) s = substr(s, 1, RSTART) substr(s, RSTART + RLENGTH)     # a whole command
  else while (match(s, /\/[^\/]+\/\.\.(\/|$)/)) s = substr(s, 1, RSTART) substr(s, RSTART + RLENGTH)
  return s
}
function full(base, s) { return straight(s ~ /^[\/~]/ ? s : base "/" s) }
function of_a_job(s,   name) {              # does it name a job of kudo? A name with a star can be one too
  while (match(s, /engagements\/[^ \/]+/)) {
    name = substr(s, RSTART + 12, RLENGTH - 12); s = substr(s, RSTART + RLENGTH)
    if (name ~ /[*?[]/) return used
    if (name in job) return 1
  }
  return 0
}
function closed(s) { return s ~ CLOSED || s ~ /scope\/restricted\/c-[0-9a-f]+/ }
function output(s) { return s ~ OUTPUT || (s ~ /engagements\/[^ \/]+\/runs(\/|$)/ && of_a_job(s)) }
function ours(s) {                          # what only kudo changes. The answers of the agents are not among them
  if (s ~ /assessments\/as-[0-9]+\/answers(\/[a-z0-9_-]+\.json)?$/) return 0
  return s ~ OURS || s ~ /scope\/[0-9]+\/(approval\.json|register\.csv|exclusions\.txt|dns-answers\.txt|targets\.(txt|csv))/ || (s ~ /engagements\/[^ \/]+\/(results|runs|assessments|scope|\.(git)?ignore)(\/|$|[^a-z0-9_.-])/ && of_a_job(s))
}
function inside(path) { return ours(path) || (used && path ~ /\/engagements\/?$/) || of_a_job(path) }
function above(path,   h) {                 # a search in this folder would also come to the original output
  sub(/\/+$/, "", path)
  if (!used) return 0
  for (h = 1; h <= homes; h++) if (index(home[h] "/engagements/", path "/") == 1) return 1
  return path ~ /\/engagements\/[^\/]+(\/(results|scope|runs)(\/.*)?)?$/ && of_a_job(path)
}
function could_be_ours(s) { return s ~ /assessments|results|runs|scope/ || (used && s ~ /engagements/) }      # part of every path that is protected
function say(what, why) { if (!finished) print what " " why; finished = 1; exit }
function refuse_ours() { say("deny", "Only kudo changes its results and approvals, and findings.csv belongs to the user. Read these files with the Read tool or a plain command such as cat, head, grep or jq. Save the answer of an agent with the Write tool.") }
function refuse_unclear() { say("deny", "This command is about a job of kudo, and it has a part that the guard cannot follow, such as $( ) in quotes or a text after <<. Split it into plain commands, or use the Read and Write tools.") }
function refuse_loss() { say("deny", "This would delete or move the evidence of a job, and nobody can get it back. If the user wants that, give them the command for their own terminal.") }
function refuse_closed() { say("deny", "This folder holds the original output of the tools, which can contain passwords. What you need is in file-a-results.jsonl and file-b-logs.jsonl, without them.") }
function refuse_search() { say("deny", "This would also read the original output of the tools, which can contain passwords. For the results of kudo, name file-a-results.jsonl or file-b-logs.jsonl. For other files, use the Grep tool, or leave the jobs out: grep --exclude-dir=engagements, or find with -not -path and engagements.") }

function word_ends() { if (filled) { count++; words[count] = word; kinds[count] = kind; kind = "" } word = ""; filled = 0 }
function command_ends() { word_ends(); if (count) one_command(); count = 0; kind = "" }

function read_command(text,   i, n, c, d, quote) {     # as a shell does. Returns 0 if a part of it cannot be understood
  n = length(text)
  for (i = 1; i <= n && !finished; i++) {
    c = substr(text, i, 1); d = substr(text, i + 1, 1)
    if (quote == q) { if (c == q) quote = ""; else word = word c }
    else if (c == "\\") { i++; if (d != "\n") { word = word d; filled = 1 } }
    else if (quote == "\"") { if (c == "\"") quote = ""; else if (c == "`" || (c == "$" && d == "(")) return 0; else word = word c }
    else if (c == q || c == "\"") { quote = c; filled = 1 }
    else if (c == " ") word_ends()
    else if (c == "#" && !filled) { while (i < n && substr(text, i + 1, 1) != "\n") i++ }
    else if (c == ">" || c == "<") {
      if (c == "<" && d == "<") return 0
      if (word ~ /^[0-9]*$/) { word = ""; filled = 0 } else word_ends()
      kind = c
      while ((d = substr(text, i + 1, 1)) ~ /[<>|&]/) { if (d == ">") kind = ">"; i++ }
    }
    else if (index(";|&()`\n", c)) command_ends()
    else { word = word c; filled = 1 }
  }
  command_ends()
  return quote == ""
}

function add_base(path) {                   # returns 0 if there are too many folders to follow
  if (path in known) return 1
  if (bases >= 20) { lost = 1; return 0 }
  known[path] = 1; base[++bases] = path
  if (could_be_ours(path)) look = 1
  return 1
}

function check_deep_search(first, start,   k, b, deep, narrow, other, places, w) {     # grep -r, and rg without its rules
  for (k = start + 1; k <= count; k++) {
    w = words[k]
    if (w == "--") break
    if (w == "--exclude-dir" || w == "--include") w = w "=" words[++k]
    if (w ~ /^--exclude-dir=(.*[{,])?(restricted|engagements)([,}].*)?$/) narrow = 1
    if (w ~ /^--include=/) { if (w ~ ("^--include=" SOURCE)) narrow = 1; else other = 1 }
    if (first == "rg" ? w ~ /^(-[a-z]*u|--no-ignore$|--unrestricted$)/ : w ~ /^(-[a-zA-Z]*[rR]|--(dereference-)?recursive$)/ || (w == "recurse" && words[k - 1] == "-d")) deep = 1
    if (w ~ /^-[ef]$/) k++
  }
  if (!deep || (narrow && !other)) return
  for (k = start + 1; k <= count; k++) if (kinds[k] == "" && words[k] !~ /^-/) {
    if (++places == 1) continue                          # the first word is the pattern
    for (b = 1; b <= bases; b++) if (above(full(base[b], words[k]))) refuse_search()
  }
  if (places < 2) for (b = 1; b <= bases; b++) if (above(base[b])) refuse_search()
}

function reaches(from,   k, b, places, hit) {          # whether one of the places from here on, or this folder, holds a job
  for (k = from; k <= count && words[k] !~ /^(-|\(|!)/; k++) if (kinds[k] == "") {
    places++
    for (b = 1; b <= bases; b++) if (above(full(base[b], words[k]))) hit = 1
  }
  if (!places) for (b = 1; b <= bases; b++) if (above(base[b])) hit = 1
  return hit
}
function check_find(start,   k, w, no, depth, group, tests, good, bad, pruned, program, action) {     # with a program behind it, find reads like grep -r
  if (!reaches(start + 1)) return
  for (k = start + 1; k <= count; k++) {
    w = words[k]; no = words[k - 1] ~ /^(-not|!)$/
    if (program) { if (w == ";" || w == "+") program = 0; continue }             # the words of -exec belong to another program
    if (w ~ /^-(exec|ok)/) { program = 1; action = "program" }
    else if (w == "-delete") action = "delete"
    else if (w == "(") { if (depth++) bad = 1; group = !no; tests = 0 }
    else if (w == ")") { depth--; if (group && tests) good = 1 }
    else if (w ~ /^(-o|-or|,)$/) {                     # every alternative needs a limit of its own
      if (depth) { if (!tests) group = 0 } else if (!good) bad = 1
      if (depth) tests = 0; else good = 0
    }
    else if ((w ~ /^-i?name$/ && !no && words[k + 1] ~ ("^" SOURCE)) || (w ~ /^-(i?name|i?path|i?wholename)$/ && no && words[k + 1] ~ /(restricted|engagements)/)) { if (depth) tests = 1; else good = 1 }
    else if (w ~ /^-(i?name|i?path|i?wholename)$/ && words[k + 1] ~ /(restricted|engagements)/ && words[k + 2] == "-prune") pruned = 1
  }
  if (pruned || (good && !bad)) return                 # it leaves the jobs out, or it finds only sources of programs
  seen = 1
  if (action == "delete") refuse_loss()
  if (action) refuse_search()
}
function check_clean(start,   k, all_files) {          # Git ignores the jobs, and with x it deletes what it ignores
  for (k = start + 2; k <= count && words[k] ~ /^-/; k++) if (words[k] ~ /^-[a-zA-Z]*[xX]/) all_files = 1
  if (all_files && reaches(k)) refuse_loss()
}

function one_command(   k, b, n, v, first, start, last, name, path, touches, within, at_the_end) {
  for (last = count; last > 1 && kinds[last] != ""; last--);       # the word before a redirection such as 2>&1
  for (start = 1; start <= count; start++)
    if (kinds[start] == "" && words[start] !~ /^([A-Za-z_][A-Za-z0-9_]*=.*|sudo|env|command|exec|nohup|time|do|then|else|if|while|until|!|\{)$/) break
  first = words[start]; sub(/^.*\//, "", first)
  if (first == "cd" || first == "pushd") {             # it can fail, or count only inside of brackets, so every folder stays
    for (k = start + 1; k < count && words[k] ~ /^-/; k++);
    if (alert && words[k] ~ /\$/) refuse_ours()
    n = bases
    for (b = 1; b <= n; b++) {
      path = full(base[b], words[k])
      if (closed(path)) refuse_closed()
      if (inside(path)) alert = 1
      if (!add_base(path)) return
    }
    return
  }
  if (first ~ /^([efz]?grep|rg)$/) check_deep_search(first, start)
  if (first == "find") check_find(start)
  if (first == "xargs" && seen) refuse_search()        # it reads whatever the command before it has found
  if (first == "git" && words[start + 1] == "-C") { add_base(full(base[1], words[start + 2])); start += 2 }
  if (first == "git" && words[start + 1] == "clean") check_clean(start)
  for (k = 1; k <= count; k++) {
    if (k == start || (first == "find" && kinds[k] == "" && words[k - 1] ~ /^-i?(name|path|wholename|regex|lname)$/)) continue      # a pattern is no path
    name = words[k]
    if (!look && !could_be_ours(tolower(name)) && name !~ /\$/) continue          # nothing of kudo, and this saves time
    if (alert && name ~ /\$/) { if (kinds[k] == ">") refuse_ours(); touches = 1 }     # nobody knows where this leads
    for (v = 1; v <= 3; v++) {                         # as it is, and the value of --option=value or -ovalue
      if (v == 2 && !sub(/^-?-?[A-Za-z0-9_-]+=/, "", name)) continue
      if (v == 3 && !((name = words[k]) ~ /^-[A-Za-z]./ && sub(/^-./, "", name))) continue
      for (b = 1; b <= bases; b++) {
        if (++work > 20000) { lost = 1; return }       # Claude Code goes on without a guard that takes too long
        path = full(base[b], name)
        if (closed(path) || path ~ GLOB) refuse_closed()
        if (inside(path)) { within = 1; seen = 1 }
        if (!ours(path)) continue
        if (output(path) && first !~ /^(rm|mv|rmdir)$/) refuse_closed()
        if (kinds[k] == ">") refuse_ours()
        touches = 1
        if (k == last) at_the_end = 1
      }
    }
  }
  if (within && (first ~ /^(rm|rmdir|mv|unlink|shred|trash)$/ || (first == "git" && words[start + 1] ~ /^(clean|rm|mv)$/))) refuse_loss()
  for (k = start + 1; k <= count; k++) if (within && first == "find" && words[k] ~ /^-(delete|exec|ok|fprint|fls)/) refuse_loss()
  if (!touches || first == "" || first == "kudo") return
  if (first == "cp" && !at_the_end && words[last] !~ /^-|\$/) {     # a copy of the report for the user
    for (k = start + 1; k <= count; k++) if (words[k] ~ /^(-[A-Za-z]*t|--t)/) refuse_ours()
    return
  }
  if (first !~ /^(cat|head|tail|wc|grep|egrep|fgrep|rg|jq|ls|stat|file|diff|cmp|sort|cut|column|nl|tr|basename|dirname|realpath|readlink|sha256sum|shasum|md5|md5sum|cksum|echo|printf|test|\[|true|for|find|du|tree|open)$/) refuse_ours()
  for (k = start + 1; k <= count; k++)
    if ((first == "sort" && words[k] ~ /^(-[a-zA-Z]*o|--o)/) || (first == "tree" && words[k] ~ /^-o/)) refuse_ours()
}

function check_command(text,   all, understood) {
  all = text; gsub(/\\\n/, " ", all); gsub("[\"" q "\\\\]", "", all); gsub(/[ \t\n]+/, " ", all); all = " " tolower(all) " "
  if (all ~ /kudo/ && all ~ / report / && all ~ / --final/) say("deny", "The final report belongs to a person. The user reads the draft, and then runs this command in their own terminal.")
  if (length(text) > 30000) {                          # to read it like a shell would take too much time
    if (inside(base[1]) || all ~ ("assessments/+as-[0-9]|/" RUN) || (used && all ~ /engagements\/|restricted\//)) refuse_ours()
    return ask_user(all)
  }
  all = straight(all, 1)
  if (closed(all)) refuse_closed()
  alert = ours(all) || inside(base[1])                 # from here on, nothing may happen that nobody can predict
  understood = read_command(text)
  if (alert && !understood) refuse_unclear()
  if (used && lost && all ~ /engagements|(assessments|results|runs|scope)\/|findings\.csv|approval\.json/) refuse_ours()
  ask_user(all)
}
function ask_user(all) {
  if (all !~ /kudo/) return
  if (all ~ / recheck / || (all ~ / (scan|approve) / && (all ~ / (--(confirm|approval)[ =]|[a-z0-9_-]+\/c-[0-9a-f][0-9a-f][0-9a-f][0-9a-f])/ || all ~ /[ ;|&(](script|expect|unbuffer|tmux|screen|socat) / || all ~ /claudecode/)))
    say("ask", "kudo will now contact systems of the client. Say yes only if you have seen the list of targets, and if their owner has authorised this in writing.")
}

function check_search(path, more,   where) {           # more: the pattern for the names of files
  where = path == "" ? straight(cwd) : full(cwd, path)
  if (closed(where) || closed(full(where, more))) refuse_closed()
  if (tolower(more) !~ /restrict/) return
  if (of_a_job(full(where, more))) refuse_closed()
  say("look", path == "" ? cwd : (path ~ /^\// ? path : cwd "/" path))
}

BEGIN {                                     # kudo gives its runs a complete date: R-20261228-01
  D = "[0-9]"; RUN = "r-" D D D D D D D D "-" D D "+"
  CLOSED = "(" RUN "(/a[0-9]+)?|engagements/[^ /]+/scope)/restricted(/|$|[^a-z0-9_.-])"
  GLOB = "(results/" RUN "|runs/[^ /]+/" RUN "(/a[0-9]+)?|engagements/[^ /]+/scope)/[^ /]*[*?[][^ /]*/"
  OUTPUT = "runs/[^ /]+/" RUN "(/|$)"
  OURS = "(results|runs/[^ /]+)/" RUN "|assessments/as-[0-9]+"
  SOURCE = "\\*\\.(py|js|jsx|mjs|ts|tsx|go|rs|c|h|cc|cpp|hpp|java|kt|rb|php|sh|css|scss|vue|swift|cs|md|tf|sql)$"      # no tool writes such files
  split(tolower(ENVIRON["KUDO_JOBS"]), names, " "); for (one in names) job[names[one]] = 1
}
{ text = text $0 " " }
END {
  gsub(/\\\\/, "\001", text); gsub(/\\"/, "\002", text)
  while (1) {                               # one JSON value after the other
    sub(/^[ \t\r]+/, "", text)
    c = substr(text, 1, 1)
    if (c == "") break
    if (c == "\"") {
      if (!match(text, /^"[^"]*"/)) break
      s = substr(text, 2, RLENGTH - 2); text = substr(text, RLENGTH + 1); sub(/^[ \t\r]+/, "", text)
      if (substr(text, 1, 1) == ":") { key[depth] = s; text = substr(text, 2); continue }
      if (depth == 1 && key[1] == "tool_name") tool = s
      if (depth == 1 && key[1] == "cwd") cwd = decoded(s)
      if (depth == 2 && key[1] == "tool_input") field[key[2]] = decoded(s)
    } else if (c == "{" || c == "[") { depth++; key[depth] = ""; text = substr(text, 2) }
    else if (c == "}" || c == "]") { depth--; text = substr(text, 2) }
    else if (c == "," || !match(text, /^[^][{},": \t\r]+/)) text = substr(text, 2)
    else text = substr(text, RLENGTH + 1)
  }
  if (field["command"] != "" && field["cwd"] != "") cwd = field["cwd"] ~ /^\// ? field["cwd"] : cwd "/" field["cwd"]
  bases = 1; base[1] = straight(cwd); look = could_be_ours(base[1]); file = field["file_path"] field["notebook_path"]
  homes = split(ENVIRON["KUDO_HOMES"], home, "\n")
  for (h = 1; h <= homes; h++) {
    if (home[h] !~ /^up:/) { home[h] = home[h] == "" ? "?" : full(base[1], home[h]); continue }
    up = substr(home[h], 4); home[h] = base[1]
    while (up-- > 0) sub(/\/[^\/]*$/, "", home[h])
  }
  if (tool == "Grep") check_search(field["path"], field["glob"])
  else if (tool == "Glob") check_search(field["path"], field["pattern"])
  else if (file != "" && tool ~ /^(Read|Edit|Write|NotebookEdit)$/) {
    if (closed(full(cwd, file))) refuse_closed()
    if (tool != "Read" && ours(full(cwd, file))) refuse_ours()
  }
  else if (field["command"] != "") check_command(field["command"])     # Bash, and other tools that run a command
}' 2> /dev/null)

case $decision in
  "look "*)                                 # a pattern for closed folders. Does it start in or above a folder of kudo?
    place=${decision#look }
    if jobs_at "$place"; then
      case $place/ in "$home"/engagements/?*)          # in a folder of the user beside the jobs
        name=${place#"$home"/engagements/}
        case " $jobs " in *" ${name%%/*} "*) ;; *) exit 0 ;; esac ;;
      esac
    else
      found=''
      for mark in $(find -L "$place" -maxdepth 5 -path '*/engagements/*/.ignore' -print 2> /dev/null | head -n 20 | tr ' ' '?'); do
        if [ "$(head -c 12 "$mark" 2> /dev/null)" = restricted/ ]; then found=1; fi
      done
      [ -n "$found" ] || exit 0
    fi
    decision="deny The closed folders of kudo hold the original output of the tools, which can contain passwords. Search in the other files." ;;
esac
case $decision in
  "deny "*) echo "Refused: ${decision#deny }" >&2; exit 2 ;;
  "ask "*) printf '{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": "%s"}}\n' "${decision#ask }" ;;
esac
exit 0
