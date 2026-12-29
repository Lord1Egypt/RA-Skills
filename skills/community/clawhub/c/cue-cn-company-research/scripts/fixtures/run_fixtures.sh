#!/usr/bin/env bash
# run_fixtures.sh —— check_profile.py 总探针：good→exit 0、各 bad exit 1、反例不误伤、--help→exit 0，全对 exit 0。
# 形制照 cn-earnings-note/scripts/fixtures/run_fixtures.sh 的 run/runout 双函数（逐字同形）。
# 注意（母本 M5 防吞码教训）：探针判定一律直取 "$?" 再展示；管道 tail 会把退出码换成 tail 的——
# 任何复现行如需展示退出码，必须 `cmd; echo exit=$?` 形态，勿 `cmd | tail`。
set -u
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
CHECK="../check_profile.py"
TMP="$(mktemp "${TMPDIR:-/tmp}/check_profile_fixture.XXXXXX")"  # 唯一名，并发/多 case 不互踩
trap 'rm -f "$TMP"' EXIT
fail=0
n=0

run() { # run <期望exit> <说明> <命令...>
  local want="$1" name="$2"; shift 2
  "$@" >"$TMP" 2>&1
  local got=$?
  n=$((n+1))
  if [ "$got" -eq "$want" ]; then
    echo "ok   $name (exit $got)"
  else
    echo "FAIL $name (want exit $want, got $got)"
    sed 's/^/     | /' "$TMP"
    fail=1
  fi
}

runout() { # runout <期望exit> <stdout必含子串> <说明> <命令...>：退出码+输出双断言
  local want="$1" needle="$2" name="$3"; shift 3
  "$@" >"$TMP" 2>&1
  local got=$?
  n=$((n+1))
  if [ "$got" -eq "$want" ] && grep -qF -- "$needle" "$TMP"; then
    echo "ok   $name (exit $got + 输出含「$needle」)"
  else
    echo "FAIL $name (want exit $want+「$needle」, got $got)"; sed 's/^/     | /' "$TMP"; fail=1
  fi
}

# --- 好样：带与不带 --sources 两跑都须过 ---
run 0 "good (with --sources)"        "$PY" "$CHECK" profile-good.md --sources sources.jsonl
run 0 "good (without --sources)"     "$PY" "$CHECK" profile-good.md

# --- 坏样五道：每道各一枚，须各自 exit 1 ---
run 1 "bad-no-anchor  (数字行无〔锚：…〕)"  "$PY" "$CHECK" bad-no-anchor.md --sources sources.jsonl
run 1 "bad-opinion    (含评级/买卖措辞)"    "$PY" "$CHECK" bad-opinion.md --sources sources.jsonl
run 1 "bad-no-source  (来源行数<引用数)"    "$PY" "$CHECK" bad-no-source.md --sources few-sources.jsonl
run 1 "bad-pending    (涉评级无 [待人工])"  "$PY" "$CHECK" bad-pending.md --sources sources.jsonl
run 1 "bad-cn-anchor  (汉字数字单位行无锚)" "$PY" "$CHECK" bad-cn-anchor.md --sources sources.jsonl

# --- 反例三枚：正控，须 exit 0 不误伤 ---
run 0 "ctl-index-exempt (未取到与口径节内豁免)" "$PY" "$CHECK" ctl-index-exempt.md --sources sources.jsonl
run 0 "ctl-list-lead    (列表引导行且自身无数字单位)" "$PY" "$CHECK" ctl-list-lead.md --sources sources.jsonl
run 0 "ctl-slash-enum   (评级枚举全斜杠邻接+[待人工])" "$PY" "$CHECK" ctl-slash-enum.md --sources sources.jsonl

# --- 坏样须点名句（runout 双断言：退出码 + 输出含指定子串）---
runout 1 "E-ANCHOR"   "bad-no-anchor 详行带 E-ANCHOR 码"  "$PY" "$CHECK" bad-no-anchor.md --sources sources.jsonl
runout 1 "E-BANWORD"  "bad-opinion 详行带 E-BANWORD 码"   "$PY" "$CHECK" bad-opinion.md --sources sources.jsonl
runout 1 "E-SOURCE"   "bad-no-source 详行带 E-SOURCE 码"  "$PY" "$CHECK" bad-no-source.md --sources few-sources.jsonl
runout 0 "PASS:"      "好样出口带 PASS 行"                "$PY" "$CHECK" profile-good.md --sources sources.jsonl

# --- help ---
run 0 "help (--help)"                "$PY" "$CHECK" --help

echo "----"
echo "档数=$n（由上面逐档现报）｜不合=$((fail))｜不可判=0"
exit "$fail"