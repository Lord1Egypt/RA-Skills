#!/usr/bin/env bash
# Prepare the OpenClaw skill cache beside this script.
set -euo pipefail

usage() {
    cat <<'HELP'
Usage: bash setup.sh [--check-only | --install | --force] [--with-extras] [--with-agentshield]
  --check-only        Check the selected local files and PATH. Default, offline, read-only.
  --install           Install a missing Specify CLI and prepare missing skills.
  --force             Regenerate selected skills. Keep the currently installed CLI version.
  --with-extras       Include ECC, Superpowers, Matt Pocock and UI/UX reference skills.
  --with-agentshield  Include the local AgentShield CLI for reviewing agent configuration.
  --help              Show this text.
Exit status: 0 ready, 1 unavailable or setup failed, 2 invalid arguments.
HELP
}

fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }
mode=''
extras=false
shield=false
for arg in "$@"; do
    case "$arg" in
        --check-only|--install|--force)
            if [[ -n $mode && $mode != "$arg" ]]; then usage >&2; exit 2; fi
            mode=$arg ;;
        --with-extras) extras=true ;;
        --with-agentshield) shield=true ;;
        -h|--help) usage; exit 0 ;;
        *) printf 'Unknown option: %s\n' "$arg" >&2; usage >&2; exit 2 ;;
    esac
done
mode=${mode:---check-only}
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
cache=$root/external-skills
core=(constitution specify clarify checklist plan tasks analyze implement)
ecc=(cpp-coding-standards cpp-testing python-patterns python-testing pytorch-patterns
     dart-flutter-patterns flutter-dart-code-review java-coding-standards kotlin-patterns
     kotlin-testing golang-patterns golang-testing rust-patterns rust-testing coding-standards
     api-design error-handling git-workflow accessibility security-scan swiftui-patterns
     swift-protocol-di-testing dotnet-patterns csharp-testing fsharp-testing fastapi-patterns
     nestjs-patterns nuxt4-patterns frontend-patterns docker-patterns deployment-patterns
     springboot-patterns springboot-security springboot-tdd springboot-verification
     postgres-patterns redis-patterns)
aux=(superpowers-requesting-code-review superpowers-systematic-debugging mattpocock-diagnose
     mattpocock-grill-with-docs mattpocock-improve-codebase-architecture mattpocock-codebase-design
     mattpocock-domain-modeling mattpocock-grilling ui-ux-pro-max-skill)
for name in "${ecc[@]}"; do aux+=("ecc-$name"); done
shield_bin=agentshield-cli/node_modules/.bin/agentshield

skill_file() {
    local file=$1/$2/SKILL.md first
    if [[ $2 == ui-ux-pro-max-skill && ! -s $file ]]; then
        file=$1/$2/.claude/skills/ui-ux-pro-max/SKILL.md
    fi
    [[ -f $file ]] && IFS= read -r first < "$file" && [[ ${first%$'\r'} == --- ]]
}

missing() { printf 'Missing: %s\n' "$1" >&2; }
check_core() {
    local name status=0
    for name in "${core[@]}"; do
        skill_file "$1" "speckit-$name" || { missing "speckit-$name"; status=1; }
    done
    return "$status"
}
check_extras() {
    local name file status=0
    for name in "${aux[@]}"; do
        skill_file "$1" "$name" || { missing "$name"; status=1; }
    done
    for file in superpowers-requesting-code-review/code-reviewer.md mattpocock-improve-codebase-architecture/HTML-REPORT.md; do
        [[ -s $1/$file ]] || { missing "$file"; status=1; }
    done
    return "$status"
}
check_guidance() {
    local file status=0
    for file in TopLevelCodingGuidance.md CppCodingStyle.md DesignPattern/DesignPattern.md \
        CppEngineeringFrameworkReference/{AppContext.h,AppContext.cpp,Module.h,Module.cpp}; do
        [[ -s $root/CodingGuidance/$file ]] || { missing "CodingGuidance/$file"; status=1; }
    done
    return "$status"
}
check_selected() {
    local status=0
    command -v specify >/dev/null || { missing 'specify on PATH'; status=1; }
    check_guidance || status=1
    check_core "$1" || status=1
    if $extras; then check_extras "$1" || status=1; fi
    if $shield; then
        command -v node >/dev/null || { missing "node on PATH"; status=1; }
        [[ -f $1/$shield_bin && -x $1/$shield_bin ]] || { missing "$shield_bin"; status=1; }
    fi
    return "$status"
}

if [[ $mode == --check-only ]]; then
    check_selected "$cache" || exit 1
    printf 'Selected dependencies ready.\n'
    exit 0
fi
check_guidance || fail 'Restore the bundled files before installing.'
if [[ $mode != --force ]] && check_selected "$cache" >/dev/null 2>&1; then
    printf 'Selected dependencies already ready.\n'
    exit 0
fi

# Keep the old cache until a whole replacement has passed validation. Serialize writers.
[[ ! -L $cache && ( ! -e $cache || -d $cache ) ]] || fail "Expected a local directory at $cache"
work=$root/.setup.lock
mkdir -- "$work" || fail "Setup is active or was interrupted. Inspect $work before retrying."
scratch=''
cleanup() {
    local rc=$?
    trap - EXIT
    if [[ -d $work/previous && ! -e $cache ]]; then
        mv -- "$work/previous" "$cache" || { printf 'Recover the previous cache from %s/previous\n' "$work" >&2; exit 1; }
    fi
    if [[ -n $scratch ]]; then rm -rf -- "$scratch"; fi
    rm -rf -- "$work"
    if [[ $rc != 0 ]]; then exit 1; fi
    exit 0
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
scratch=$(mktemp -d "${TMPDIR:-/tmp}/spec-kit-setup.XXXXXXXX")
next=$work/next
mkdir -- "$next"
if [[ -d $cache ]]; then cp -Rp -- "$cache/." "$next/"; fi

if ! command -v specify >/dev/null; then
    if command -v uv >/dev/null; then uv tool install specify-cli
    elif command -v pipx >/dev/null; then pipx install specify-cli
    else fail 'Install uv or pipx with approval, or supply specify on PATH.'; fi
    command -v specify >/dev/null || fail 'Add the installer bin directory to PATH and retry.'
fi

copy_skill() {
    local source=$1 name=$2 origin=$3
    [[ -s $source/SKILL.md ]] || fail "Missing SKILL.md for $name at $source"
    rm -rf -- "${next:?}/${name:?}"
    cp -R -- "$source" "$next/$name"
    rm -f -- "$next/$name/SOURCE.md"
    printf 'Source: %s\n' "$origin" > "$next/$name/SOURCE.md"
}

if [[ $mode == --force ]] || ! check_core "$next" 2>/dev/null; then
    # Generate outside both the user's project and the skill installation.
    init_help=$(specify init --help)
    args=(--script sh)
    if [[ $init_help == *--ignore-agent-tools* ]]; then args+=(--ignore-agent-tools); fi
    if [[ $init_help == *--no-git* ]]; then args+=(--no-git); fi
    generated=''
    if [[ $init_help == *--integration-options* ]]; then
        if (cd -- "$scratch" && specify init workspace "${args[@]}" --integration generic \
            --integration-options="--commands-dir skills --skills") >"$scratch/generic.log" 2>&1; then
            generated=$scratch/workspace/skills
            # Older generic adapters write flat commands even when given --skills.
            if [[ -s $generated/speckit.specify.md && ! -e $generated/speckit-specify/SKILL.md ]]; then generated=''; fi
        elif ! grep -Eiq '(unknown|unsupported|unrecognized|no such|unexpected).*(--skills|generic)' "$scratch/generic.log"; then
            cat "$scratch/generic.log" >&2
            fail 'Spec Kit failed to generate the phase skills.'
        fi
    fi
    if [[ -z $generated ]]; then
        printf 'Using the legacy Claude-format generator for the shared cache.\n'
        (cd -- "$scratch" && specify init legacy "${args[@]}" --integration claude)
        generated=$scratch/legacy/.claude/skills
    fi
    check_core "$generated" || fail 'The generated project is missing required Spec Kit phase skills.'
    for name in "${core[@]}" converge; do
        if skill_file "$generated" "speckit-$name"; then
            copy_skill "$generated/speckit-$name" "speckit-$name" 'https://github.com/github/spec-kit (generated by local specify)'
        fi
    done
fi

clone() {
    git clone --quiet --depth 1 "https://github.com/$1.git" "$scratch/$2"
}

if $extras && { [[ $mode == --force ]] || ! check_extras "$next" 2>/dev/null; }; then
    command -v git >/dev/null || fail 'Git is required for --with-extras.'
    clone affaan-m/ECC ecc
    clone obra/superpowers sp
    clone mattpocock/skills mp
    clone nextlevelbuilder/ui-ux-pro-max-skill ui
    for name in "${ecc[@]}"; do
        copy_skill "$scratch/ecc/skills/$name" "ecc-$name" \
            "https://github.com/affaan-m/ECC/tree/$(git -C "$scratch/ecc" rev-parse HEAD)/skills/$name"
    done
    for name in requesting-code-review systematic-debugging; do
        copy_skill "$scratch/sp/skills/$name" "superpowers-$name" \
            "https://github.com/obra/superpowers/tree/$(git -C "$scratch/sp" rev-parse HEAD)/skills/$name"
    done
    for name in diagnose grill-with-docs improve-codebase-architecture codebase-design domain-modeling grilling; do
        path=skills/engineering/$name
        if [[ $name == diagnose && ! -s $scratch/mp/$path/SKILL.md ]]; then path=skills/engineering/diagnosing-bugs; fi
        if [[ $name == grilling ]]; then path=skills/productivity/grilling; fi
        copy_skill "$scratch/mp/$path" "mattpocock-$name" \
            "https://github.com/mattpocock/skills/tree/$(git -C "$scratch/mp" rev-parse HEAD)/$path"
    done
    # Some UI entry points reference assets outside their skill folder.
    origin="https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/$(git -C "$scratch/ui" rev-parse HEAD)"
    rm -rf -- "$scratch/ui/.git" "$next/ui-ux-pro-max-skill"
    mv -- "$scratch/ui" "$next/ui-ux-pro-max-skill"
    rm -f -- "$next/ui-ux-pro-max-skill/SOURCE.md"
    printf 'Source: %s\n' "$origin" > "$next/ui-ux-pro-max-skill/SOURCE.md"
fi

if $shield && { [[ $mode == --force ]] || [[ ! -x $next/$shield_bin ]]; }; then
    command -v npm >/dev/null || fail 'Node.js and npm are required for --with-agentshield.'
    rm -rf -- "$next/agentshield-cli"
    mkdir -- "$next/agentshield-cli"
    npm install --prefix "$next/agentshield-cli" --ignore-scripts --no-audit --no-fund ecc-agentshield
    "$next/$shield_bin" --version
fi

check_selected "$next" || fail 'Validation failed. The existing skill cache is still in place.'
rm -f -- "$next/MANIFEST.md"
{
    printf '# Installed skills\n\n'
    for path in "$next"/*/; do
        name=$(basename -- "$path")
        if skill_file "$next" "$name"; then printf -- '- %s\n' "$name"; fi
    done
} > "$next/MANIFEST.md"
if [[ -d $cache ]]; then mv -- "$cache" "$work/previous"; fi
mv -- "$next" "$cache"
printf 'Ready: %s\n' "$cache"
