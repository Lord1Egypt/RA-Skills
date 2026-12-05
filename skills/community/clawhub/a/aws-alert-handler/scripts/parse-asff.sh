#!/usr/bin/env bash
# Local asff parser; see SKILL.md for stdin, output and error semantics.

set -euo pipefail

if ! command -v jq >/dev/null 2>&1; then
  echo "parse-asff.sh: jq is required but not installed" >&2
  exit 3
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if ! raw=$(jq -ecs --arg family "asff" -f "$SCRIPT_DIR/validate.jq" 2>/dev/null); then
  echo "Invalid or incomplete asff input; retain original delivery for review." >&2
  exit 2
fi

finding="$raw"

product_arn=$(printf '%s\n' "$finding" | jq -r '.ProductArn // ""')
source_subtype=$(case "$product_arn" in
  *"product/aws/inspector"*)         echo "inspector"         ;;
  *"product/aws/guardduty"*)         echo "guardduty"         ;;
  *"product/aws/macie"*)             echo "macie"             ;;
  *"product/aws/access-analyzer"*)   echo "access-analyzer"   ;;
  *"product/aws/config"*)            echo "config"            ;;
  *"product/aws/firewall-manager"*)  echo "firewall-manager"  ;;
  *"product/aws/health"*)            echo "health"            ;;
  *"product/aws/ssm-patch-manager"*) echo "ssm-patch"         ;;
  *)                                 echo "other"             ;;
esac)

severity=$(printf '%s\n' "$finding" | jq -r '
  if .Severity.Label then .Severity.Label
  elif .Severity.Normalized then
    (.Severity.Normalized | if . >= 90 then "CRITICAL"
      elif . >= 70 then "HIGH"
      elif . >= 40 then "MEDIUM"
      elif . >= 1 then "LOW"
      else "INFORMATIONAL" end)
  else "INFORMATIONAL"
  end')

account_id=$(printf '%s\n' "$finding" | jq -r '.AwsAccountId // empty')
if [ -z "$account_id" ]; then
  echo "parse-asff.sh: missing AwsAccountId" >&2
  exit 3
fi

region=$(printf '%s\n' "$finding" | jq -r '.Region // .Resources[0].Region // empty')
title=$(printf '%s\n' "$finding" | jq -r '.Title // "(no title)"')

# Summary: ASFF Description can be long (1k+ chars). Truncate to 500 to
# keep normalized output tidy; full text remains in `raw`.
full_description=$(printf '%s\n' "$finding" | jq -r '.Description // .Title // "(no description)"')
summary=$(printf '%s' "$full_description" | tr '\n' ' ' | tr -s ' ' | cut -c1-500)
[ -z "$summary" ] && summary="$full_description"

detected_at=$(printf '%s\n' "$finding" | jq -r '.CreatedAt // .UpdatedAt // empty')

# Console URL: ignore payload-provided SourceUrl and construct a
# Security Hub console link from the finding id. The search-param URL
# format is current as of 2026-04; AWS may change the console URL shape.
finding_id=$(printf '%s\n' "$finding" | jq -r '.Id // ""')
if [ -n "$finding_id" ] && [ -n "$region" ]; then
  encoded_id=$(printf '%s' "$finding_id" | jq -sRr @uri)
  encoded_region=$(printf '%s' "$region" | jq -sRr @uri)
  console_url="https://console.aws.amazon.com/securityhub/home?region=${encoded_region}#/findings?search=Id%3D${encoded_id}"
else
  console_url=""
fi

# Resource IDs: all non-empty ones (ASFF typically has 1-few).
resource_ids=$(printf '%s\n' "$finding" | jq -c '[.Resources[]?.Id // empty] | map(select(. != ""))')

jq -e \
  --arg source "security-hub" \
  --arg source_subtype "$source_subtype" \
  --arg severity "$severity" \
  --arg title "$title" \
  --arg summary "$summary" \
  --arg account_id "$account_id" \
  --arg region "$region" \
  --argjson resource_ids "$resource_ids" \
  --arg state "ACTIVE" \
  --arg detected_at "$detected_at" \
  --arg console_url "$console_url" \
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
  }' <<<"$finding"
