#!/usr/bin/env bash
# Local inspector2 parser; see SKILL.md for stdin, output and error semantics.

set -euo pipefail

if ! command -v jq >/dev/null 2>&1; then
  echo "parse-inspector2.sh: jq is required but not installed" >&2
  exit 3
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if ! raw=$(jq -ecs --arg family "inspector2" -f "$SCRIPT_DIR/validate.jq" 2>/dev/null); then
  echo "Invalid or incomplete inspector2 input; retain original delivery for review." >&2
  exit 2
fi

# Capture outer EventBridge context before unwrapping (may fall back to resource-local values later).
outer_region=$(printf '%s\n' "$raw" | jq -r 'select(."detail-type" == "Inspector2 Finding") | .region // empty' 2>/dev/null || true)
outer_time=$(printf '%s\n' "$raw" | jq -r 'select(."detail-type" == "Inspector2 Finding") | .time // empty' 2>/dev/null || true)

# Unwrap EventBridge envelope; handle list-response after singleton validation.
if printf '%s\n' "$raw" | jq -e '."detail-type" == "Inspector2 Finding"' >/dev/null 2>&1; then
  finding=$(printf '%s\n' "$raw" | jq -c '.detail')
elif printf '%s\n' "$raw" | jq -e 'has("findings")' >/dev/null 2>&1; then
  finding=$(printf '%s\n' "$raw" | jq -c '.findings[0]')
else
  finding=$(printf '%s\n' "$raw" | jq -c '.')
fi

# Validate.
if ! printf '%s\n' "$finding" | jq -e 'has("findingArn") and has("severity") and has("type")' >/dev/null 2>&1; then
  echo "parse-inspector2.sh: input does not look like an Inspector v2 finding (missing findingArn/severity/type)" >&2
  exit 2
fi

# Severity: Inspector labels are already CRITICAL/HIGH/MEDIUM/LOW/INFORMATIONAL.
# UNTRIAGED → INFORMATIONAL (not a real signal until scored).
raw_severity=$(printf '%s\n' "$finding" | jq -r '.severity // "INFORMATIONAL"')
case "$raw_severity" in
  CRITICAL|HIGH|MEDIUM|LOW|INFORMATIONAL) severity="$raw_severity" ;;
  UNTRIAGED) severity="INFORMATIONAL" ;;
  *)         exit 2 ;;
esac

# Source subtype: lowercase the Inspector type directly (no redundant prefix;
# `source` already carries "inspector2").
finding_type=$(printf '%s\n' "$finding" | jq -r '.type // ""')
source_subtype=$(printf '%s' "$finding_type" | tr '[:upper:]_' '[:lower:]-')
[ -z "$source_subtype" ] && source_subtype="unknown"

account_id=$(printf '%s\n' "$finding" | jq -r '.awsAccountId // empty')
if [ -z "$account_id" ]; then
  echo "parse-inspector2.sh: missing awsAccountId" >&2
  exit 3
fi

title=$(printf '%s\n' "$finding" | jq -r '.title // "(no title)"')

# Summary: description can be multi-paragraph. Take first 500 chars after
# collapsing whitespace — portable across awk implementations.
full_description=$(printf '%s\n' "$finding" | jq -r '.description // .title // "(no description)"')
summary=$(printf '%s' "$full_description" | tr '\n' ' ' | tr -s ' ' | cut -c1-500)
[ -z "$summary" ] && summary="$full_description"

# Region: prefer finding's first resource, fall back to EventBridge outer region.
region=$(printf '%s\n' "$finding" | jq -r '.resources[0].region // empty')
[ -z "$region" ] && region="$outer_region"

# Resource IDs: all of them.
resource_ids=$(printf '%s\n' "$finding" | jq -c '[.resources[]?.id // empty] | map(select(. != ""))')

# State: ACTIVE / SUPPRESSED / CLOSED in the Inspector world.
inspector_status=$(printf '%s\n' "$finding" | jq -r '.status // "ACTIVE"')
case "$inspector_status" in
  ACTIVE)              state="ACTIVE"   ;;
  SUPPRESSED|CLOSED)   state="RESOLVED" ;;
  *)                   state="$inspector_status" ;;
esac

# Detected at: prefer finding's firstObservedAt, fall back to EventBridge time.
detected_at=$(printf '%s\n' "$finding" | jq -r '.firstObservedAt // .updatedAt // empty')
[ -z "$detected_at" ] && detected_at="$outer_time"

# Inspector score (CVSS-derived); optional field, emit as `inspector_score`.
inspector_score=$(printf '%s\n' "$finding" | jq -r '.inspectorScore // empty')

# Console URL. The search-param URL format here is current as of 2026-04;
# AWS may change it — fall back to the generic findings list if we can't
# construct a deep link.
finding_arn=$(printf '%s\n' "$finding" | jq -r '.findingArn // ""')
if [ -n "$region" ] && [ -n "$finding_arn" ]; then
  encoded_arn=$(printf '%s' "$finding_arn" | jq -sRr @uri)
  encoded_region=$(printf '%s' "$region" | jq -sRr @uri)
  console_url="https://console.aws.amazon.com/inspector/v2/home?region=${encoded_region}#/findings/all?search=%7B%22findingArn%22%3A%5B%22${encoded_arn}%22%5D%7D"
elif [ -n "$region" ]; then
  encoded_region=$(printf '%s' "$region" | jq -sRr @uri)
  console_url="https://console.aws.amazon.com/inspector/v2/home?region=${encoded_region}#/findings/all"
else
  encoded_region=$(printf '%s' "$region" | jq -sRr @uri)
  console_url="https://console.aws.amazon.com/inspector/v2/home"
fi

jq -e \
  --arg source "inspector2" \
  --arg source_subtype "$source_subtype" \
  --arg severity "$severity" \
  --arg title "$title" \
  --arg summary "$summary" \
  --arg account_id "$account_id" \
  --arg region "$region" \
  --argjson resource_ids "$resource_ids" \
  --arg state "$state" \
  --arg detected_at "$detected_at" \
  --arg console_url "$console_url" \
  --arg inspector_score "$inspector_score" \
  '{
    source: $source,
    source_subtype: $source_subtype,
    severity: $severity,
    title: ($title | gsub("[[:cntrl:]]"; " ")),
    summary: ($summary | gsub("[[:cntrl:]]"; " ") | .[:500]),
    account_id: $account_id,
    region: $region,
    resource_ids: $resource_ids,
    state: $state,
    detected_at: $detected_at,
    console_url: $console_url,
    raw: .
  } + (if $inspector_score != "" then {inspector_score: ($inspector_score | tonumber)} else {} end)' <<<"$finding"
