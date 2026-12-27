#!/usr/bin/env bash
set -euo pipefail

head=$(git rev-parse HEAD)
[[ "$SOURCE_COMMIT" =~ ^[0-9a-f]{40}$ && "$head" == "$SOURCE_COMMIT" ]] || {
  echo "::error::Use the full source commit SHA and check out that exact commit"
  exit 1
}
git ls-files --error-unmatch src-tauri/tauri.conf.json >/dev/null
keys=$(git ls-files -- ':(icase)src-tauri/*.key')
if [[ -n "$keys" ]]; then
  echo "::error::Private signing keys must not be tracked. Stop publication and review key exposure."
  exit 1
fi
