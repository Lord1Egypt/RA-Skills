#!/usr/bin/env bash
# Local alert parser; see SKILL.md for stdin, output and error semantics.

set -euo pipefail

if ! command -v jq >/dev/null 2>&1; then
  echo "parse-alert.sh: jq is required but not installed" >&2
  exit 3
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if ! raw=$(jq -ecs --arg family "alert" -f "$SCRIPT_DIR/validate.jq" 2>/dev/null); then
  echo "Invalid or incomplete alert input; retain original delivery for review." >&2
  exit 2
fi

# SNS envelope handling.
sns_type=$(printf '%s\n' "$raw" | jq -r '.Type // empty' 2>/dev/null || true)
case "$sns_type" in
  "SubscriptionConfirmation"|"UnsubscribeConfirmation")
    echo "SNS control message: review via independently trusted administration." >&2
    exit 4
    ;;
  "Notification")
    if ! raw=$(jq -erc '.Message | select(type=="string") | fromjson | select(type=="object")' <<<"$raw" 2>/dev/null); then
      echo "Invalid SNS message; retain delivery for review." >&2
      exit 2
    fi
    ;;
esac

# Dispatch to a fixed bundled parser.
if printf '%s\n' "$raw" | jq -e '(.SchemaVersion == "2018-10-08") or (.Findings[0].SchemaVersion == "2018-10-08")' >/dev/null 2>&1; then
  exec bash "$SCRIPT_DIR/parse-asff.sh" <<<"$raw"
fi

# CloudWatch alarm — both shapes dispatch to the same parser.
if printf '%s\n' "$raw" | jq -e '."detail-type" == "CloudWatch Alarm State Change" or (.AlarmName and .NewStateValue)' >/dev/null 2>&1; then
  exec bash "$SCRIPT_DIR/parse-cloudwatch-alarm.sh" <<<"$raw"
fi

# Inspector v2 — three possible shapes (EventBridge envelope, raw finding,
# list-response), all handled by the Inspector parser internally.
if printf '%s\n' "$raw" | jq -e '
  ."detail-type" == "Inspector2 Finding"
  or (.findingArn and .severity and .type)
  or (.findings[0].findingArn and .findings[0].severity and .findings[0].type)
' >/dev/null 2>&1; then
  exec bash "$SCRIPT_DIR/parse-inspector2.sh" <<<"$raw"
fi

echo "parse-alert.sh: payload did not match any known alert shape" >&2
echo "parse-alert.sh: expected one of:" >&2
echo "  - Security Hub ASFF finding or {Findings:[...]} envelope" >&2
echo "  - CloudWatch Alarm State Change (EventBridge envelope or SNS-direct shape)" >&2
echo "  - Inspector v2 finding (EventBridge envelope, raw API finding, or {findings:[...]} list)" >&2
echo "  - SNS Notification envelope wrapping any of the above" >&2
exit 2
