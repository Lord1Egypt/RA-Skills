#!/bin/bash
#
# LDR Research CLI - Interface with a Local Deep Research service
#
# REQUIRED BINARIES: curl, jq (declared in skill manifest requires.bins)
# EXPECTED ENV (declared in skill manifest requires.env / primaryEnv):
#   LDR_BASE_URL      - LDR service URL (default http://127.0.0.1:5000)
#   LDR_SERVICE_USER, LDR_SERVICE_PASSWORD (or LDR_USERNAME/LDR_PASSWORD)
#   LDR_DEFAULT_MODE, LDR_DEFAULT_LANGUAGE, LDR_DEFAULT_SEARCH_TOOL (optional)
#   LDR_ALLOW_INSECURE_HTTP - "1" only: opt in to plaintext http off loopback
#
# Actions: start_research, get_status, get_result, poll_until_complete,
#          cancel_research, list_research
#
# Configuration comes from environment variables only. This script reads no
# files, stores no secrets on disk, and persists nothing: the auth cookie jar
# is a temp file deleted on exit. Every curl call also runs with HOME,
# CURL_HOME and XDG_CONFIG_HOME pointed at a fresh empty temp dir, so no
# user-level curl config (~/.curlrc, ~/.config/curl/curlrc, ~/.netrc) or
# other home-derived option files can alter the requests below.
#
# Network policy, enforced before any request:
#   - Every request is pinned to the origin of LDR_BASE_URL; LDR_LOGIN_URL
#     must be the exact same scheme://host:port.
#   - Redirects are never followed, so credentials or cookies can never be
#     carried to a different host.
#   - Plaintext http:// is allowed only to a verified loopback address
#     (127.0.0.0/8, ::1, or localhost). Everything else, including private
#     LAN addresses, must use https:// with curl's default certificate
#     verification. LDR_ALLOW_INSECURE_HTTP=1 is an explicit development
#     override and prints a prominent warning.
#
# Authentication: LDR uses form-based login with a CSRF token (not Basic
# Auth). The script GETs the login page, POSTs credentials once to the pinned
# origin, and carries the short-lived login token for this run only.
#

set -eu
if (set -o pipefail) 2>/dev/null; then set -o pipefail; fi

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'
log_info() { echo -e "${GREEN}[INFO]${NC} $1" >&2; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1" >&2; }
log_error() { echo -e "${RED}[ERROR]${NC} $1" >&2; }

# ---------------------------------------------------------------------------
# URL helpers
# ---------------------------------------------------------------------------

# Normalize a URL to scheme://host:port (prints nothing if not valid http(s)).
url_origin() {
    local url="$1" scheme hostport host port rest
    if [[ "$url" =~ ^([A-Za-z][A-Za-z0-9+.-]*)://([^/?#]*)(.*)$ ]]; then
        scheme=$(printf '%s' "${BASH_REMATCH[1]}" | LC_ALL=C tr 'A-Z' 'a-z')
        if [ "$scheme" = "http" ] || [ "$scheme" = "https" ]; then
            hostport="${BASH_REMATCH[2]}"
            hostport="${hostport##*@}"
            host="$hostport"
            port=""
            if [[ "$hostport" == \[* ]]; then
                host="${hostport%%]*}]"
                rest="${hostport#*]}"
                port="${rest#:}"
            elif [[ "$hostport" == *:* ]]; then
                host="${hostport%%:*}"
                port="${hostport#*:}"
            fi
            host=$(printf '%s' "$host" | LC_ALL=C tr 'A-Z' 'a-z')
            if [ -z "$port" ]; then
                [ "$scheme" = "http" ] && port="80"
                [ "$scheme" = "https" ] && port="443"
            fi
            printf '%s://%s:%s' "$scheme" "$host" "$port"
        fi
    fi
}

# Strict loopback check: exact "localhost", bracketed ::1, or a valid dotted
# IPv4 quad in 127.0.0.0/8. Hostname-prefix tricks (e.g. "127.example.com")
# are rejected because each octet must be a plain 0-255 number.
is_loopback_host() {
    local host="$1" octet
    [ "$host" = "localhost" ] && return 0
    [ "$host" = "[::1]" ] && return 0
    if [[ "$host" =~ ^127\.([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})$ ]]; then
        for octet in "${BASH_REMATCH[1]}" "${BASH_REMATCH[2]}" "${BASH_REMATCH[3]}"; do
            case "$octet" in
                0|[1-9]|[1-9][0-9]|1[0-9][0-9]|2[0-4][0-9]|25[0-5]) ;;
                *) return 1 ;;
            esac
        done
        return 0
    fi
    return 1
}

# ---------------------------------------------------------------------------
# Configuration (environment variables only; no files are read)
# ---------------------------------------------------------------------------
LDR_BASE_URL="${LDR_BASE_URL:-http://127.0.0.1:5000}"
LDR_USERNAME="${LDR_SERVICE_USER:-${LDR_USERNAME:-}}"
LDR_PASSWORD="${LDR_SERVICE_PASSWORD:-${LDR_PASSWORD:-}}"
LDR_DEFAULT_MODE="${LDR_DEFAULT_MODE:-detailed}"
LDR_DEFAULT_SEARCH_TOOL="${LDR_DEFAULT_SEARCH_TOOL:-auto}"
LDR_DEFAULT_LANGUAGE="${LDR_DEFAULT_LANGUAGE:-}"
LDR_ALLOW_INSECURE_HTTP="${LDR_ALLOW_INSECURE_HTTP:-}"

BASE_ORIGIN=$(url_origin "$LDR_BASE_URL")
if [ -z "$BASE_ORIGIN" ]; then
    log_error "LDR_BASE_URL is not a valid http(s) URL: $LDR_BASE_URL"
    exit 1
fi
BASE_SCHEME="${BASE_ORIGIN%%://*}"
BASE_HOST="${BASE_ORIGIN#*://}"
BASE_HOST="${BASE_HOST%:*}"

if [ "$BASE_SCHEME" = "http" ] && ! is_loopback_host "$BASE_HOST"; then
    if [ "$LDR_ALLOW_INSECURE_HTTP" != "1" ]; then
        log_error "Refusing plaintext http:// to non-loopback host '$BASE_HOST'. Use https:// (required even for private LAN addresses), or set LDR_ALLOW_INSECURE_HTTP=1 to override for development only."
        exit 1
    fi
    log_warn "############################################################"
    log_warn "# INSECURE: credentials and research data travel over      #"
    log_warn "# unencrypted HTTP to '$BASE_HOST'. A network   #"
    log_warn "# intermediary can read or modify them. Development only.  #"
    log_warn "############################################################"
fi

# Login URL must be the same origin as the base URL; credentials can never be
# pointed at a different host.
LDR_LOGIN_URL="${LDR_LOGIN_URL:-${LDR_BASE_URL}/auth/login}"
LOGIN_ORIGIN=$(url_origin "$LDR_LOGIN_URL")
if [ -z "$LOGIN_ORIGIN" ]; then
    log_error "LDR_LOGIN_URL is not a valid http(s) URL: $LDR_LOGIN_URL"
    exit 1
fi
if [ "$LOGIN_ORIGIN" != "$BASE_ORIGIN" ]; then
    log_error "LDR_LOGIN_URL ($LOGIN_ORIGIN) must have the same origin (scheme://host:port) as LDR_BASE_URL ($BASE_ORIGIN)."
    exit 1
fi

HTTP_TIMEOUT="${HTTP_TIMEOUT:-60}"
RETRY_COUNT="${RETRY_COUNT:-3}"
RETRY_DELAY="${RETRY_DELAY:-2}"

# Ephemeral cookie jar for this run only; removed on exit.
COOKIE_JAR=$(mktemp)
# Neutralize curl's automatic config-file loading: without this, user-level
# config files (~/.curlrc, ~/.config/curl/curlrc, ~/.netrc) could silently
# add options (proxy, redirects, extra headers) that bypass the network
# restrictions enforced above. The guard dir is a fresh empty temp dir, and
# EVERY curl call below runs with HOME, CURL_HOME and XDG_CONFIG_HOME pointed
# at it, so no home-derived config location exists to fall back to. The
# exports cover child processes; the inline HOME= prefix covers the calls.
CURL_GUARD_DIR=$(mktemp -d)
cleanup_run_files() {
    rm -f "$COOKIE_JAR"
    rm -rf "$CURL_GUARD_DIR"
}
trap cleanup_run_files EXIT
export CURL_HOME="$CURL_GUARD_DIR"
export XDG_CONFIG_HOME="$CURL_GUARD_DIR"
CSRF_TOKEN=""

# ---------------------------------------------------------------------------
# Login: GET login page (login cookie + CSRF token), then POST the form once.
# No redirects are followed, so credentials stay on the pinned origin.
# ---------------------------------------------------------------------------
login() {
    if [ -z "$LDR_USERNAME" ] || [ -z "$LDR_PASSWORD" ]; then
        return 0
    fi

    log_info "Logging in to LDR (form login + CSRF)..."
    local login_page
    login_page=$(HOME="$CURL_GUARD_DIR" curl -s -c "$COOKIE_JAR" -b "$COOKIE_JAR" --max-time "$HTTP_TIMEOUT" "$LDR_LOGIN_URL" 2>/dev/null) || login_page=""
    if [ -z "$login_page" ]; then
        log_error "Could not fetch login page at $LDR_LOGIN_URL"
        return 1
    fi

    # Extract the CSRF token from the form (common names: csrf_token, _csrf)
    CSRF_TOKEN=$(printf '%s' "$login_page" | sed -n 's/.*name="csrf_token"[^>]*value="\([^"]*\)".*/\1/p' | head -1)
    if [ -z "$CSRF_TOKEN" ]; then
        CSRF_TOKEN=$(printf '%s' "$login_page" | sed -n 's/.*name="_csrf"[^>]*value="\([^"]*\)".*/\1/p' | head -1)
    fi
    if [ -z "$CSRF_TOKEN" ]; then
        CSRF_TOKEN=$(printf '%s' "$login_page" | sed -n 's/.*value="\([^"]*\)"[^>]*name="csrf_token".*/\1/p' | head -1)
    fi
    if [ -z "$CSRF_TOKEN" ]; then
        log_warn "No CSRF token found on login page; POST may still work if LDR uses cookie-only CSRF"
    fi

    # POST the login form. A 302 reply counts as success and is NOT followed,
    # so credentials are never re-sent to a redirect target.
    local post_data
    post_data="username=$(printf '%s' "$LDR_USERNAME" | jq -sRr @uri)&password=$(printf '%s' "$LDR_PASSWORD" | jq -sRr @uri)"
    if [ -n "$CSRF_TOKEN" ]; then
        post_data="csrf_token=$(printf '%s' "$CSRF_TOKEN" | jq -sRr @uri)&$post_data"
    fi

    local http_code
    http_code=$(HOME="$CURL_GUARD_DIR" curl -s -o /dev/null -w "%{http_code}" -c "$COOKIE_JAR" -b "$COOKIE_JAR" --max-redirs 0 --max-time "$HTTP_TIMEOUT" \
        -X POST \
        -H "Content-Type: application/x-www-form-urlencoded" \
        --data-raw "$post_data" \
        "$LDR_LOGIN_URL" 2>/dev/null) || http_code=""

    if [[ "$http_code" =~ ^2[0-9][0-9]$ ]] || [ "$http_code" = "302" ]; then
        log_info "Login successful (HTTP $http_code)"
        return 0
    fi
    log_error "Login failed (HTTP $http_code). Check URL and credentials."
    return 1
}

# ---------------------------------------------------------------------------
# Authenticated request. Only ever targets LDR_BASE_URL; never redirects.
# ---------------------------------------------------------------------------
http_request() {
    local method="$1" endpoint="$2" data="$3"
    local url="${LDR_BASE_URL}${endpoint}"

    local attempt=0 response="" http_code body
    while [ "$attempt" -lt "$RETRY_COUNT" ]; do
        if [ "$method" = "GET" ]; then
            response=$(HOME="$CURL_GUARD_DIR" curl -s -w "\n%{http_code}" -b "$COOKIE_JAR" -c "$COOKIE_JAR" --max-redirs 0 --max-time "$HTTP_TIMEOUT" "$url" 2>/dev/null) || response=""
        elif [ -n "$CSRF_TOKEN" ]; then
            response=$(HOME="$CURL_GUARD_DIR" curl -s -w "\n%{http_code}" -b "$COOKIE_JAR" -c "$COOKIE_JAR" --max-redirs 0 --max-time "$HTTP_TIMEOUT" \
                -H "X-CSRFToken: $CSRF_TOKEN" \
                -H "Content-Type: application/json" \
                --data-raw "$data" -X POST "$url" 2>/dev/null) || response=""
        else
            response=$(HOME="$CURL_GUARD_DIR" curl -s -w "\n%{http_code}" -b "$COOKIE_JAR" -c "$COOKIE_JAR" --max-redirs 0 --max-time "$HTTP_TIMEOUT" \
                -H "Content-Type: application/json" \
                --data-raw "$data" -X POST "$url" 2>/dev/null) || response=""
        fi

        if [ -z "$response" ]; then
            attempt=$((attempt + 1))
            if [ "$attempt" -lt "$RETRY_COUNT" ]; then
                log_warn "Network error talking to $BASE_ORIGIN, retrying in ${RETRY_DELAY}s..."
                sleep "$RETRY_DELAY"
                continue
            fi
            log_error "Network error talking to $BASE_ORIGIN (no response)"
            return 1
        fi

        http_code=$(printf '%s\n' "$response" | tail -n1)
        body=$(printf '%s\n' "$response" | sed '$d')

        if [ "$http_code" = "302" ] || [ "$http_code" = "401" ]; then
            log_warn "Login token expired or unauthorized (HTTP $http_code), re-login..."
            login || { log_error "Re-login failed"; return 1; }
            attempt=$((attempt + 1))
            continue
        fi

        if [[ "$http_code" =~ ^2[0-9][0-9]$ ]]; then
            printf '%s\n' "$body"
            return 0
        fi
        if [[ "$http_code" =~ ^5[0-9][0-9]$ ]]; then
            attempt=$((attempt + 1))
            if [ "$attempt" -lt "$RETRY_COUNT" ]; then
                log_warn "Server error (HTTP $http_code), retrying in ${RETRY_DELAY}s..."
                sleep "$RETRY_DELAY"
                continue
            fi
        fi

        log_error "HTTP request failed with status $http_code"
        printf '%s\n' "$body"
        return 1
    done
    return 1
}

# Echo JSON prettified, or raw text if the reply was not JSON.
pretty_or_raw() {
    printf '%s\n' "$1" | jq . 2>/dev/null || printf '%s\n' "$1"
}

# research_id must be a safe token; it is interpolated into a URL path.
validate_research_id() {
    if [[ ! "$1" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$ ]]; then
        log_error "Invalid research_id (expected alphanumeric UUID): $1"
        return 1
    fi
}

# ---------------------------------------------------------------------------
# API generation mapping.
#
# LDR <= v1.10.x (Flask) mounts its JSON API under /research/api/*;
# LDR >= v2.0 (FastAPI) moved it to /api/* with renamed sub-paths.
# LDR_API_STYLE selects the layout: auto (default) | classic | v2.
# "auto" probes once per run: GET /api/queue/status exists only on v2.
# ---------------------------------------------------------------------------
API_STYLE="${LDR_API_STYLE:-auto}"
if [[ ! "$API_STYLE" =~ ^(auto|classic|v2)$ ]]; then
    log_error "Invalid LDR_API_STYLE '$API_STYLE' (expected auto, classic, or v2)"
    exit 1
fi

detect_api_style() {
    if [ "$API_STYLE" != "auto" ]; then
        return 0
    fi
    local code
    code=$(HOME="$CURL_GUARD_DIR" curl -s -o /dev/null -w "%{http_code}" -b "$COOKIE_JAR" --max-redirs 0 --max-time "$HTTP_TIMEOUT" "$LDR_BASE_URL/api/queue/status" 2>/dev/null) || code="000"
    if [ "$code" = "000" ]; then
        log_error "Cannot reach $BASE_ORIGIN for API style detection"
        return 1
    fi
    if [ "$code" = "404" ]; then
        API_STYLE="classic"
    else
        API_STYLE="v2"
    fi
    log_info "Detected LDR API style: $API_STYLE"
}

# Echo the API path for a logical endpoint. Args: name [research_id].
api_path() {
    local name="$1" rid="${2:-}"
    if [ "$API_STYLE" = "v2" ]; then
        case "$name" in
            start) printf '/api/start_research' ;;
            status) printf '/api/research/%s/status' "$rid" ;;
            report) printf '/api/report/%s' "$rid" ;;
            terminate) printf '/api/terminate/%s' "$rid" ;;
            history) printf '/api/history' ;;
            *) log_error "Unknown api_path name: $name"; return 1 ;;
        esac
    else
        case "$name" in
            start) printf '/research/api/start' ;;
            status) printf '/research/api/status/%s' "$rid" ;;
            report) printf '/research/api/report/%s' "$rid" ;;
            terminate) printf '/research/api/terminate/%s' "$rid" ;;
            history) printf '/research/api/history' ;;
            *) log_error "Unknown api_path name: $name"; return 1 ;;
        esac
    fi
}

list_research() {
    local limit=""
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --limit) limit="${2:-}"; shift 2 ;;
            *) log_error "Unknown argument: $1"; exit 1 ;;
        esac
    done
    if [ -n "$limit" ] && [[ ! "$limit" =~ ^[0-9]{1,4}$ ]]; then
        log_error "Invalid --limit value (expected a positive integer)"
        exit 1
    fi

    log_info "Listing recent research jobs"
    login || true
    detect_api_style || exit 1
    local endpoint
    endpoint=$(api_path history)
    if [ -n "$limit" ]; then
        endpoint="${endpoint}?limit=${limit}"
    fi
    local response
    if response=$(http_request "GET" "$endpoint" ""); then
        pretty_or_raw "$response"
    else
        log_error "Failed to list research jobs"
        printf '%s\n' "$response"
        exit 1
    fi
}

cancel_research() {
    local research_id=""
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --research_id) research_id="${2:-}"; shift 2 ;;
            *) log_error "Unknown argument: $1"; exit 1 ;;
        esac
    done
    if [ -z "$research_id" ]; then
        log_error "Missing required argument: --research_id"
        exit 1
    fi
    validate_research_id "$research_id" || exit 1

    log_info "Cancelling research: $research_id"
    login || true
    detect_api_style || exit 1
    local response
    if response=$(http_request "POST" "$(api_path terminate "$research_id")" "{}"); then
        log_info "Cancel requested"
        pretty_or_raw "$response"
    else
        log_error "Failed to cancel research"
        printf '%s\n' "$response"
        exit 1
    fi
}

start_research() {
    local query="" mode="$LDR_DEFAULT_MODE" search_tool="$LDR_DEFAULT_SEARCH_TOOL"
    local language="$LDR_DEFAULT_LANGUAGE" iterations="" questions_per_iteration=""
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --query) query="${2:-}"; shift 2 ;;
            --mode) mode="${2:-}"; shift 2 ;;
            --search_tool) search_tool="${2:-}"; shift 2 ;;
            --language) language="${2:-}"; shift 2 ;;
            --iterations) iterations="${2:-}"; shift 2 ;;
            --questions_per_iteration) questions_per_iteration="${2:-}"; shift 2 ;;
            *) log_error "Unknown argument: $1"; exit 1 ;;
        esac
    done

    if [ -z "$query" ]; then
        log_error "Missing required argument: --query"
        exit 1
    fi
    if [[ ! "$mode" =~ ^(quick|detailed)$ ]]; then
        log_error "Invalid --mode '$mode' (expected quick or detailed)"
        exit 1
    fi
    if [[ ! "$search_tool" =~ ^[A-Za-z0-9_-]{1,64}$ ]]; then
        log_error "Invalid --search_tool value"
        exit 1
    fi
    if [ -n "$language" ] && [[ ! "$language" =~ ^[A-Za-z0-9_-]{1,16}$ ]]; then
        log_error "Invalid --language value"
        exit 1
    fi
    if [ -n "$iterations" ] && [[ ! "$iterations" =~ ^[0-9]{1,4}$ ]]; then
        log_error "Invalid --iterations value (expected a small positive integer)"
        exit 1
    fi
    if [ -n "$questions_per_iteration" ] && [[ ! "$questions_per_iteration" =~ ^[0-9]{1,4}$ ]]; then
        log_error "Invalid --questions_per_iteration value (expected a small positive integer)"
        exit 1
    fi

    login || { log_error "Authentication failed"; exit 1; }

    # Build the JSON payload with jq so values are always properly escaped.
    local payload
    payload=$(jq -n \
        --arg query "$query" \
        --arg mode "$mode" \
        --arg search_tool "$search_tool" \
        --arg language "$language" \
        --arg iterations "$iterations" \
        --arg questions_per_iteration "$questions_per_iteration" \
        '{query: $query, mode: $mode, search_tool: $search_tool}
         + (if $language == "" then {} else {language: $language} end)
         + (if $iterations == "" then {} else {iterations: ($iterations | tonumber)} end)
         + (if $questions_per_iteration == "" then {} else {questions_per_iteration: ($questions_per_iteration | tonumber)} end)')

    log_info "Starting research: $query (mode: $mode, search_tool: $search_tool${language:+, language: $language})"
    detect_api_style || { log_error "API style detection failed"; exit 1; }
    local response
    if response=$(http_request "POST" "$(api_path start)" "$payload"); then
        log_info "Research started successfully"
        pretty_or_raw "$response"
    else
        log_error "Failed to start research"
        printf '%s\n' "$response"
        exit 1
    fi
}

get_status() {
    local research_id=""
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --research_id) research_id="${2:-}"; shift 2 ;;
            *) log_error "Unknown argument: $1"; exit 1 ;;
        esac
    done
    if [ -z "$research_id" ]; then
        log_error "Missing required argument: --research_id"
        exit 1
    fi
    validate_research_id "$research_id" || exit 1

    log_info "Checking status for research: $research_id"
    login || true
    detect_api_style || exit 1
    local response
    if response=$(http_request "GET" "$(api_path status "$research_id")" ""); then
        pretty_or_raw "$response"
    else
        log_error "Failed to get status"
        printf '%s\n' "$response"
        exit 1
    fi
}

get_result() {
    local research_id=""
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --research_id) research_id="${2:-}"; shift 2 ;;
            *) log_error "Unknown argument: $1"; exit 1 ;;
        esac
    done
    if [ -z "$research_id" ]; then
        log_error "Missing required argument: --research_id"
        exit 1
    fi
    validate_research_id "$research_id" || exit 1

    log_info "Fetching result for research: $research_id"
    login || true
    detect_api_style || exit 1
    local response
    if response=$(http_request "GET" "$(api_path report "$research_id")" ""); then
        pretty_or_raw "$response"
    else
        log_error "Failed to get result"
        printf '%s\n' "$response"
        exit 1
    fi
}

poll_until_complete() {
    local research_id="" interval="${INTERVAL:-15}" max_wait="${MAX_WAIT:-1800}"
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --research_id) research_id="${2:-}"; shift 2 ;;
            --interval) interval="${2:-}"; shift 2 ;;
            --max_wait) max_wait="${2:-}"; shift 2 ;;
            *) log_error "Unknown argument: $1"; exit 1 ;;
        esac
    done
    if [ -z "$research_id" ]; then
        log_error "Missing required argument: --research_id"
        exit 1
    fi
    validate_research_id "$research_id" || exit 1
    if [[ ! "$interval" =~ ^[0-9]{1,4}$ ]] || [[ ! "$max_wait" =~ ^[0-9]{1,6}$ ]]; then
        log_error "Invalid --interval/--max_wait (expected positive integers)"
        exit 1
    fi

    log_info "Polling research $research_id (interval: ${interval}s, max_wait: ${max_wait}s)"
    login || true
    detect_api_style || exit 1
    local elapsed=0
    while [ "$elapsed" -lt "$max_wait" ]; do
        local status_response
        if ! status_response=$(http_request "GET" "$(api_path status "$research_id")" "" 2>/dev/null); then
            log_error "Failed to get status"
            exit 1
        fi

        local state message progress
        state=$(printf '%s\n' "$status_response" | jq -r '.state // "unknown"' 2>/dev/null) || state="unknown"
        message=$(printf '%s\n' "$status_response" | jq -r '.message // ""' 2>/dev/null) || message=""
        progress=$(printf '%s\n' "$status_response" | jq -r '.progress // "N/A"' 2>/dev/null) || progress="N/A"
        if [ -z "$state" ]; then state="unknown"; fi

        log_info "Status: $state - $message (Progress: $progress%)"

        case "$state" in
            completed) log_info "Research completed!"; printf '%s\n' "$status_response"; return 0 ;;
            failed|timeout) log_error "Research $state"; printf '%s\n' "$status_response"; return 1 ;;
            pending|running) sleep "$interval"; elapsed=$((elapsed + interval)) ;;
            *) log_warn "Unknown state: $state"; sleep "$interval"; elapsed=$((elapsed + interval)) ;;
        esac
    done

    log_error "Max wait time ($max_wait seconds) exceeded"
    echo '{"state": "timeout", "message": "Max wait time exceeded"}' | jq .
    return 1
}

show_usage() {
    cat << EOF
LDR Research CLI - Local Deep Research service (form login + CSRF)

Usage: $0 <action> [options]

Actions:
  start_research      Start a new research job
  get_status          Check status of a research job
  get_result          Fetch completed research report
  poll_until_complete Poll until research completes (blocking)
  cancel_research     Request cancellation/termination of a running job
  list_research       List recent research jobs from LDR history

Options for start_research:
  --query <text>              Research query (required)
  --mode <quick|detailed>     quick = Quick Summary, detailed = Detailed Report (default: $LDR_DEFAULT_MODE)
  --search_tool <tool>        Search tool (default: $LDR_DEFAULT_SEARCH_TOOL)
  --language <code>           Output language, e.g. en, es, fr, de, zh, ja (default: $LDR_DEFAULT_LANGUAGE)
  --iterations <n>            Number of research cycles
  --questions_per_iteration <n> Questions per cycle

Options for get_status/get_result/cancel_research:
  --research_id <uuid>        Research job ID (required)

Options for list_research:
  --limit <n>                 Max jobs to return (server default applies)

Options for poll_until_complete:
  --research_id <uuid>        Research job ID (required)
  --interval <seconds>        Polling interval (default: 15)
  --max_wait <seconds>        Maximum wait time (default: 1800)

Environment (set via your shell or runtime; no config files are read):
  LDR_BASE_URL              LDR service URL (default: http://127.0.0.1:5000).
                            http:// is allowed only to loopback; use https:// elsewhere.
  LDR_LOGIN_URL             Login page URL; MUST be same origin as LDR_BASE_URL
                            (default: \$LDR_BASE_URL/auth/login)
  LDR_SERVICE_USER          LDR account username (or LDR_USERNAME)
  LDR_SERVICE_PASSWORD      LDR account password (or LDR_PASSWORD)
  LDR_ALLOW_INSECURE_HTTP   "1" = allow plaintext http to a non-loopback host
                            (development override; prints a warning; not recommended)
  LDR_DEFAULT_MODE          Default mode: quick | detailed
  LDR_DEFAULT_LANGUAGE      Default output language code (e.g. en, es, fr)
  LDR_API_STYLE             API layout: auto (default) | classic (LDR <= 1.10)
                            | v2 (LDR >= 2.0). "auto" probes once per run.

Examples:
  $0 start_research --query "quantum computing" --mode quick
  $0 start_research --query "AI trends" --mode detailed --language es
  $0 get_status --research_id abc-123
  $0 poll_until_complete --research_id abc-123 --interval 10
EOF
}

main() {
    if [ "$#" -lt 1 ]; then
        show_usage
        exit 1
    fi
    local action="$1"
    shift
    case "$action" in
        start_research) start_research "$@" ;;
        get_status) get_status "$@" ;;
        get_result) get_result "$@" ;;
        poll_until_complete) poll_until_complete "$@" ;;
        cancel_research) cancel_research "$@" ;;
        list_research) list_research "$@" ;;
        help|--help|-h) show_usage ;;
        *) log_error "Unknown action: $action"; show_usage; exit 1 ;;
    esac
}

main "$@"
