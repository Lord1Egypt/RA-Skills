#!/usr/bin/env bash
# Helps an agent set up a private site with cloudflare-private-site. This helper changes nothing on
# Cloudflare. It never installs or downloads Wrangler, and never runs npx.
#   private-site.sh requirements [<folder>]   check Node.js, the cf CLI and sign-in, Zero Trust, and (given a site
#                                             folder) its installed Wrangler and sign-in. Read-only: installs nothing.
#   private-site.sh new <folder>              show what making a site folder would do; changes nothing
#   private-site.sh new <folder> --yes        make it (only after the user said yes to that plan; never overwrites)
#   private-site.sh where                     print where the template is (downloads nothing)
set -euo pipefail

# The commit of cloudflare-private-site this skill uses. The project has no release tags yet:
# bump this to the release commit (or switch to a tag) on every release.
COMMIT="be813de3be432425dc7a6d8ef6aa42d2cacfbde1"
REPO="https://github.com/macman321/cloudflare-private-site.git"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CACHE="${PRIVATE_SITE_HOME:-$HOME/.cache/private-site}"
ME="private-site.sh"
# The one Wrangler version the template pins (package.json devDependencies + package-lock.json).
WRANGLER_VERSION="4.172.1"

# The template, file by file. Nothing else is ever copied: in particular not site.config.json,
# wrangler.jsonc, .wrangler/, .dev.vars or .env, which may sit in a checkout and name real people.
TEMPLATE_FILES=(
  package.json package-lock.json site.config.example.json .gitignore README.md SECURITY.md LICENSE
  src/worker.js src/access.js
  scripts/setup.mjs scripts/doctor.mjs scripts/lib.mjs scripts/wrangler.mjs
  public/_headers public/index.html public/site.css public/site.js
  test/access.test.js test/lib.test.js test/worker.test.js test/gates.test.js
)

say() { printf '%s\n' "$*"; }
fail() { printf '%s\n' "$*" >&2; exit 1; }

# Where the template is (or will be). Prints a path; downloads nothing.
template_dir() {
  # Installed from the project's own repository (scripts/ at its root, or openclaw-skill/scripts/
  # in a checkout): the template is right here.
  local root
  for root in "$HERE/.." "$HERE/../.."; do
    if [ -f "$root/scripts/setup.mjs" ] && [ -f "$root/src/worker.js" ] && [ -f "$root/site.config.example.json" ]; then
      (cd "$root" && pwd)
      return
    fi
  done
  say "$CACHE/app-${COMMIT:0:12}"
}

download() {
  local app="$1"
  [ -f "$app/scripts/setup.mjs" ] && return
  command -v git >/dev/null 2>&1 || fail "git is needed to download the template. Install git and try again."
  mkdir -p "$CACHE"
  rm -rf "$app.tmp"
  say "Downloading cloudflare-private-site ($COMMIT) into $app"
  {
    git init --quiet "$app.tmp" \
      && git -C "$app.tmp" fetch --quiet --depth 1 "$REPO" "$COMMIT" \
      && git -C "$app.tmp" -c advice.detachedHead=false checkout --quiet FETCH_HEAD
  } >&2 || { rm -rf "$app.tmp"; fail "Could not download the template from $REPO. Check the internet connection and try again."; }
  mv "$app.tmp" "$app"
}

new_site() {
  local target="$1" approved="$2"
  [ -n "$target" ] || fail "Usage: $ME new <folder> [--yes]     for example: $ME new ~/private-sites/notes"
  if [ -e "$target" ] && { [ ! -d "$target" ] || [ -n "$(ls -A "$target" 2>/dev/null)" ]; }; then
    fail "$target already exists and is not empty. Choose another folder, or work in that one if it is already a site folder."
  fi
  local app file
  app="$(template_dir)"
  if [ "$approved" != "--yes" ]; then
    say "Plan: make the site folder $target on this computer. Nothing on Cloudflare is touched."
    if [ -f "$app/scripts/setup.mjs" ]; then
      say "   Template: $app (already on this computer)"
    else
      say "   Download the template with git from $REPO at commit $COMMIT into $app"
    fi
    say "   Copy ${#TEMPLATE_FILES[@]} template files into $target (no config, keys or other people's files)."
    say "   Then, in $target, npm ci installs Wrangler $WRANGLER_VERSION (the deploy tool) and its dependencies"
    say "   from npm, exactly as listed in package-lock.json, into $target/node_modules."
    say "Nothing was changed. After the user says yes, run: $ME new $target --yes   then: cd $target && npm ci"
    return
  fi
  download "$app"
  for file in "${TEMPLATE_FILES[@]}"; do
    [ -f "$app/$file" ] || fail "The template in $app is incomplete ($file is missing). Delete that folder and try again."
  done
  mkdir -p "$target"
  for file in "${TEMPLATE_FILES[@]}"; do
    mkdir -p "$target/$(dirname "$file")"
    cp "$app/$file" "$target/$file"
  done
  say "Site folder ready: $(cd "$target" && pwd)"
  say "Next: write site.config.json there, put the pages in public/, then run: npm run check"
}

requirements() {
  local folder="${1:-}" missing=0
  if command -v node >/dev/null 2>&1 && node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 20 ? 0 : 1)' 2>/dev/null; then
    say "ok       Node.js $(node -v)"
  else
    say "MISSING  Node.js 20 or newer. Fix: install it from https://nodejs.org"
    missing=1
  fi
  if ! command -v cf >/dev/null 2>&1; then
    say "MISSING  the Cloudflare CLI (cf). Fix: npm install -g cf   then the user runs: cf auth login"
    say "         (not checked until cf is installed: the cf sign-in and Zero Trust)"
    missing=1
  elif ! cf auth whoami >/dev/null 2>&1; then
    say "ok       cf is installed"
    say "MISSING  cf is not signed in. Fix: the user runs  cf auth login  (it opens their browser)"
    say "         (not checked until cf is signed in: Zero Trust)"
    missing=1
  else
    say "ok       cf is installed and signed in"
    local organization
    organization="$(cf zero-trust organization get 2>/dev/null || true)"
    if [[ "$organization" == *'"auth_domain"'* ]]; then
      say "ok       Cloudflare Zero Trust is switched on"
    else
      say "MISSING  Cloudflare Zero Trust is not set up on this account. Fix: the user opens https://one.dash.cloudflare.com once and picks a team name (the free plan is enough)"
      missing=1
    fi
  fi
  # Wrangler: only the copy npm ci installed in the site folder, run from there. Never npx, never a download.
  if [ -z "$folder" ]; then
    say "later    Wrangler $WRANGLER_VERSION (the deploy tool) is installed into the site folder in step 3 (npm ci, with the user's yes)."
    say "         Its sign-in is checked then: $ME requirements <site folder>"
  elif [ ! -f "$folder/node_modules/wrangler/package.json" ]; then
    say "MISSING  Wrangler $WRANGLER_VERSION is not installed in $folder. Fix: cd $folder && npm ci   (installs exactly the versions in package-lock.json)"
    missing=1
  else
    local version who
    version="$(node -p 'require(process.argv[1]).version' "$folder/node_modules/wrangler/package.json" 2>/dev/null || true)"
    if [ "$version" != "$WRANGLER_VERSION" ]; then
      say "MISSING  $folder has Wrangler ${version:-of unknown version}, the template pins $WRANGLER_VERSION. Fix: cd $folder && npm ci"
      missing=1
    else
      who="$(cd "$folder" && node node_modules/wrangler/bin/wrangler.js whoami 2>&1 || true)"
      if [[ "$who" == *"You are logged in"* ]]; then
        say "ok       Wrangler $WRANGLER_VERSION is installed in the site folder and signed in"
      else
        say "MISSING  Wrangler (the deploy tool) is not signed in. Fix: the user runs  cd $folder && npm run wrangler -- login  (it opens their browser)"
        missing=1
      fi
    fi
  fi
  say "Not checked here: that the hostname's domain is in this Cloudflare account. 'npm run check' in the site folder checks that."
  if [ "$missing" = 0 ]; then
    say "Ready."
  else
    say "Not ready yet: fix the lines marked MISSING, then run $ME requirements again."
    return 1
  fi
}

case "${1:-}" in
  requirements) requirements "${2:-}" ;;
  new) new_site "${2:-}" "${3:-}" ;;
  where) template_dir ;;
  *) fail "Usage: $ME requirements [<folder>] | new <folder> [--yes] | where" ;;
esac
