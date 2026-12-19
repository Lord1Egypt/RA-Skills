#!/usr/bin/env bash
# Offline end-to-end demonstration for mad-bounty-qa.
#   bash skill/mad-bounty-qa/scripts/demo.sh
# Nothing here signs, posts, funds or touches the network. `git show` reads the local repository only.
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_ROOT="$(cd "$SKILL_DIR/../.." && pwd)"
CASE="$SKILL_DIR/examples/ci-repro-failed.json"
NOW="${NOW:-1797552000}" # 2026-12-18T00:00:00Z
OUT="$(mktemp -d)"
trap 'rm -rf "$OUT"' EXIT

echo "== 1. spec (hash-bound) =="
node "$SKILL_DIR/qa.mjs" spec --case "$CASE" --out "$OUT/bundle.json" > /dev/null
node -e '
const b = require(process.argv[1]);
console.log("specHash  ", b.specHash);
console.log("specSha256", b.specSha256);
console.log("specBytes ", b.specBytes, "(max 16384)");
console.log("steps/criteria", b.stepsCount, "/", b.criteriaCount);
console.log("backup    ", b.reviewer.backup, "active from submittedAt +", b.reviewer.backupActiveAfterSeconds + "s, may", b.reviewer.backupPermissions.may.join("/"), "mayNot", b.reviewer.backupPermissions.mayNot.join("/"));
' "$OUT/bundle.json"

echo
echo "== 2. verify bundle =="
node "$SKILL_DIR/qa.mjs" verify --bundle "$OUT/bundle.json" | node -e 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>{const v=JSON.parse(s);console.log("ok", v.ok, "|", v.checks.map(c=>c.id+":"+c.ok).join(" "))})'

echo
echo "== 3. unsigned post preview (now=$NOW) =="
node "$SKILL_DIR/qa.mjs" preview --case "$CASE" --now "$NOW" --out "$OUT/preview.json" > /dev/null
node -e '
const p = require(process.argv[1]);
console.log("ok", p.ok, "| unsigned", p.unsigned, "| signable", p.signable, "| broadcast", p.broadcast);
console.log("checks", p.checks.filter(c => c.ok).length + "/" + p.checks.length, "passed");
console.log("params keys:", Object.keys(p.params).join(", "));
console.log("verifierInit (first 66 chars):", p.params.verifierInit.slice(0, 66) + "…");
console.log("fingerprint", p.fingerprint.hash);
console.log("warnings:", p.warnings.length);
for (const w of p.warnings) console.log("  -", w);
console.log();
for (const line of p.humanSummary) console.log(line);
' "$OUT/preview.json"

echo
echo "== 4. invalid case is rejected (backup == primary, reward 0) =="
node -e '
const fs = require("fs");
const c = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
c.reviewer.backup = c.reviewer.primary; c.bounty.reward = "0";
fs.writeFileSync(process.argv[2], JSON.stringify(c));
' "$CASE" "$OUT/invalid.json"
if node "$SKILL_DIR/qa.mjs" spec --case "$OUT/invalid.json" > "$OUT/invalid.out" 2> "$OUT/invalid.err"; then
  echo "UNEXPECTED: invalid case accepted"; exit 1
else
  node -e 'const fs=require("fs"); const e=JSON.parse(fs.readFileSync(process.argv[1],"utf8")); console.log("exit 1, code", e.error.code, "|", e.error.details.map(d=>d.path).join(", "))' "$OUT/invalid.err"
fi

echo
echo "== 5. sample criteria against the real public commit (local git objects) =="
COMMIT="$(node -e 'console.log(require(process.argv[1]).repo.commit)' "$CASE")"
if git -C "$REPO_ROOT" cat-file -e "$COMMIT^{commit}" 2>/dev/null; then
  echo "commit   $COMMIT"
  echo "subject  $(git -C "$REPO_ROOT" log -1 --format=%s "$COMMIT")"
  echo "manifest $(git -C "$REPO_ROOT" show "$COMMIT:deployments/base-mainnet-v2.json" | sha256sum | cut -d' ' -f1)"
  echo "skill    $(git -C "$REPO_ROOT" show "$COMMIT:skill/mad-bounty/SKILL.md" | sha256sum | cut -d' ' -f1)"
  echo "(compare with C2/C3/C4 expects in examples/ci-repro-failed.json)"
else
  echo "commit $COMMIT not present in $REPO_ROOT — skipping git object check (the test suite skips it too)"
fi

echo
echo "== 6. test suite =="
node --test "$SKILL_DIR/test/qa.test.mjs" 2>&1 | tail -8
