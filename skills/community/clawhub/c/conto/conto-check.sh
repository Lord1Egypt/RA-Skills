#!/usr/bin/env bash
# conto-check.sh — Conto policy check & management helper for OpenClaw
#
# Setup:
#   conto-check.sh connect [agent_name] [owner_email] [wallet_address] [chain_type] [chain_id]
#   conto-check.sh connect-wait [seconds]
#   conto-check.sh setup <agent_name> <wallet_address> [chain_type] [chain_id]
#
# Payment commands (standard SDK key):
#   conto-check.sh approve <amount> <recipient> <sender> <chain_id> [purpose] [category]
#   conto-check.sh confirm <payment_request_id> <tx_hash> [approval_token]
#   conto-check.sh pending-approvals
#   conto-check.sh approve-request <approval_request_id> <human_action_token> [comment]
#   conto-check.sh deny-request <approval_request_id> <human_action_token> [comment]
#   conto-check.sh x402 <amount> <recipient> <resource_url> [session_id] [payment_id]
#   conto-check.sh x402-record <amount> <recipient> <resource_url> <payment_id> <tx_hash> <grant_id> <grant_signature> [session_id]
#   conto-check.sh budget [session_id]
#   conto-check.sh services
#
# Policy commands (requires admin SDK key, tightening changes apply at once):
#   conto-check.sh policies
#   conto-check.sh policy <id>
#   conto-check.sh create-policy <json_body>
#   conto-check.sh get-rules <policy_id>
#   conto-check.sh add-rule <policy_id> <json_body>
#   conto-check.sh update-rule <policy_id> <rule_id> <json_body>
#   conto-check.sh set-rules <policy_id> <json_body>
#   conto-check.sh update-policy <id> <json_body>
#   conto-check.sh activate-policy <id>
#
# The last four propose the change for an owner to confirm when it would
# loosen the policy. These always propose:
#   conto-check.sh deactivate-policy <id>
#   conto-check.sh delete-policy <id>
#   conto-check.sh delete-rule <policy_id> <rule_id>
#   conto-check.sh change-status <change_id>

set -euo pipefail

API_URL="${CONTO_API_URL:-https://conto.finance}"

# The SDK key goes with every request, so the API must be HTTPS. Plain HTTP is
# allowed only for a Conto running on this machine.
case "$API_URL" in
  https://*) ;;
  http://localhost | http://localhost:* | http://localhost/* | \
  http://127.0.0.1 | http://127.0.0.1:* | http://127.0.0.1/* | \
  "http://[::1]" | "http://[::1]:"* | "http://[::1]/"*) ;;
  *)
    echo "Error: CONTO_API_URL must start with https:// (http:// is allowed only for localhost)." >&2
    exit 1
    ;;
esac

# SDK key is required for all commands except setup and connect
case "${1:-}" in
  setup | connect | connect-wait) ;;
  *) SDK_KEY="${CONTO_SDK_KEY:?CONTO_SDK_KEY is required}" ;;
esac

# Agent-started setup (connect / connect-wait) keeps its pending request here
# and saves the approved agent key where setup does.
CONNECT_STATE="$HOME/.openclaw/conto-setup-request.json"
SAVED_CONFIG="$HOME/.openclaw/openclaw.json"
_save_sdk_key() {
  local key="$1"
  mkdir -p "$(dirname "$SAVED_CONFIG")"
  local updated
  if [[ -f "$SAVED_CONFIG" ]]; then
    updated=$(jq --arg key "$key" --arg url "$API_URL" \
      '.skills.entries.conto.env.CONTO_SDK_KEY = $key | .skills.entries.conto.env.CONTO_API_URL = $url' \
      "$SAVED_CONFIG")
  else
    updated=$(jq -n --arg key "$key" --arg url "$API_URL" \
      '{skills: {entries: {conto: {env: {CONTO_SDK_KEY: $key, CONTO_API_URL: $url}}}}}')
  fi
  (umask 077 && echo "$updated" > "$SAVED_CONFIG")
}

# Helper: make authenticated request
_conto_request() {
  local method="$1" endpoint="$2" body="${3:-}"
  local url="${API_URL}${endpoint}"
  local args=(-s -w "\n%{http_code}" -X "$method" -H "Authorization: Bearer $SDK_KEY" -H "Content-Type: application/json")
  if [[ -n "$body" ]]; then
    args+=(-d "$body")
  fi
  local response
  response=$(curl "${args[@]}" "$url")
  local http_code
  http_code=$(echo "$response" | tail -1)
  local body_out
  body_out=$(echo "$response" | sed '$d')
  if [[ "$http_code" -ge 400 ]]; then
    echo "{\"error\": true, \"httpStatus\": $http_code, \"response\": $body_out}"
    exit 1
  fi
  echo "$body_out"
}

# Helper: propose a policy change for an owner to confirm. An agent key can
# only tighten a policy: create one, add a rule, lower a limit, rename it or
# turn it on. Anything that could loosen a policy goes to
# POST /api/sdk/owner-actions, and the response carries the reviewUrl to share
# with the owner.
_conto_propose() {
  local action="$1" input="$2"
  local payload
  payload=$(jq -n --arg action "$action" --argjson input "$input" \
    '{action: $action, input: $input, client: {name: "conto-check.sh"}}')
  _conto_request POST /api/sdk/owner-actions "$payload"
}

# Helper: make a policy change directly, or propose it when Conto refuses it
# for this key: AGENT_KEY_TIGHTEN_ONLY when the change would loosen the policy,
# or Forbidden for a key without policy write access.
_conto_tighten_or_propose() {
  local method="$1" endpoint="$2" body="$3" action="$4" input="$5"
  local response http_code body_out
  response=$(curl -s -w "\n%{http_code}" -X "$method" -H "Authorization: Bearer $SDK_KEY" \
    -H "Content-Type: application/json" -d "$body" "${API_URL}${endpoint}")
  http_code=$(echo "$response" | tail -1)
  body_out=$(echo "$response" | sed '$d')
  if [[ "$http_code" == "403" ]] &&
    echo "$body_out" | jq -e '.code == "AGENT_KEY_TIGHTEN_ONLY" or .error == "Forbidden"' > /dev/null 2>&1; then
    _conto_propose "$action" "$input"
    return
  fi
  if [[ "$http_code" -ge 400 ]]; then
    echo "{\"error\": true, \"httpStatus\": $http_code, \"response\": $body_out}"
    exit 1
  fi
  echo "$body_out"
}

# Helper: convert REST rules ({ruleType, operator, value, action}) into the
# owner-action rule shape ({rule_type, operator, value, action}).
_conto_proposal_rules() {
  jq -c 'map({
    rule_type: (.ruleType // .rule_type),
    operator: .operator,
    value: (.value | if type == "string" then . else tojson end),
    action: .action
  })'
}

case "${1:-help}" in

  # ── Payment commands ──

  approve)
    amount="${2:?amount required}"
    recipient="${3:?recipientAddress required}"
    sender="${4:?senderAddress required}"
    chain_id="${5:?chainId required (e.g. 8453 for Base, 42431 for Tempo Testnet)}"
    purpose="${6:-}"
    category="${7:-}"

    # Build with jq so quotes in purpose stay valid JSON and absent optional
    # fields are omitted (the approve route rejects null purpose/category).
    payload=$(jq -n \
      --argjson amount "$amount" \
      --arg recipientAddress "$recipient" \
      --arg senderAddress "$sender" \
      --argjson chainId "$chain_id" \
      --arg purpose "$purpose" \
      --arg category "$category" \
      '{amount: $amount, recipientAddress: $recipientAddress, senderAddress: $senderAddress, chainId: $chainId}
       + (if $purpose == "" then {} else {purpose: $purpose} end)
       + (if $category == "" then {} else {category: $category} end)')
    _conto_request POST /api/sdk/payments/approve "$payload"
    ;;

  confirm)
    payment_request_id="${2:?paymentRequestId required}"
    tx_hash="${3:?txHash required}"
    approval_token="${4:-}"

    payload=$(jq -n --arg txHash "$tx_hash" --arg approvalToken "$approval_token" \
      '{txHash: $txHash} + (if $approvalToken == "" then {} else {approvalToken: $approvalToken} end)')
    _conto_request POST "/api/sdk/payments/$payment_request_id/confirm" "$payload"
    ;;

  pending-approvals)
    _conto_request GET "/api/sdk/approval-requests?type=payment&status=PENDING"
    ;;

  approve-request)
    approval_request_id="${2:?approvalRequestId required}"
    action_token="${3:?humanActionToken required}"
    comment="${4:-}"

    payload=$(jq -n --arg decision "APPROVED" --arg actionToken "$action_token" --arg comment "$comment" \
      '{decision: $decision, actionToken: $actionToken} + (if $comment == "" then {} else {comment: $comment} end)')
    _conto_request POST "/api/sdk/approval-requests/$approval_request_id/decide" "$payload"
    ;;

  deny-request)
    approval_request_id="${2:?approvalRequestId required}"
    action_token="${3:?humanActionToken required}"
    comment="${4:-}"

    payload=$(jq -n --arg decision "REJECTED" --arg actionToken "$action_token" --arg comment "$comment" \
      '{decision: $decision, actionToken: $actionToken} + (if $comment == "" then {} else {comment: $comment} end)')
    _conto_request POST "/api/sdk/approval-requests/$approval_request_id/decide" "$payload"
    ;;

  x402)
    amount="${2:?amount required}"
    recipient="${3:?recipientAddress required}"
    resource_url="${4:?resourceUrl required}"
    session_id="${5:-}"
    payment_id="${6:-}"

    payload=$(jq -n \
      --argjson amount "$amount" \
      --arg recipientAddress "$recipient" \
      --arg resourceUrl "$resource_url" \
      --arg sessionId "$session_id" \
      --arg paymentId "$payment_id" \
      '{amount: $amount, recipientAddress: $recipientAddress, resourceUrl: $resourceUrl}
       + (if $sessionId == "" then {} else {sessionId: $sessionId} end)
       + (if $paymentId == "" then {} else {paymentId: $paymentId} end)')
    _conto_request POST /api/sdk/x402/pre-authorize "$payload"
    ;;

  x402-record)
    # Records a settled x402 payment with the grant from the approved pre-authorize.
    # The grant is required here: a record without one is flagged as a policy bypass.
    amount="${2:?amount required}"
    recipient="${3:?recipientAddress required}"
    resource_url="${4:?resourceUrl required}"
    payment_id="${5:?paymentId required (reuse the same value when retrying)}"
    tx_hash="${6:?txHash required}"
    grant_id="${7:?grantId required (from the approved x402 pre-authorize)}"
    grant_signature="${8:?grantSignature required (from the approved x402 pre-authorize)}"
    session_id="${9:-}"

    payload=$(jq -n \
      --argjson amount "$amount" \
      --arg recipientAddress "$recipient" \
      --arg resourceUrl "$resource_url" \
      --arg paymentId "$payment_id" \
      --arg txHash "$tx_hash" \
      --arg grantId "$grant_id" \
      --arg grantSignature "$grant_signature" \
      --arg sessionId "$session_id" \
      '{amount: $amount, recipientAddress: $recipientAddress, resourceUrl: $resourceUrl,
        paymentId: $paymentId, txHash: $txHash, grantId: $grantId, grantSignature: $grantSignature}
       + (if $sessionId == "" then {} else {sessionId: $sessionId} end)')
    _conto_request POST /api/sdk/x402/record "$payload"
    ;;

  budget)
    session_id="${2:-}"
    if [[ -n "$session_id" ]]; then
      encoded_session_id=$(jq -rn --arg value "$session_id" '$value|@uri')
      _conto_request GET "/api/sdk/x402/budget?sessionId=$encoded_session_id"
    else
      _conto_request GET /api/sdk/x402/budget
    fi
    ;;

  services)
    _conto_request GET /api/sdk/x402/services
    ;;

  # ── Policy management commands (requires admin SDK key) ──

  policies)
    _conto_request GET /api/policies
    ;;

  policy)
    policy_id="${2:?policy_id required}"
    _conto_request GET "/api/policies/$policy_id"
    ;;

  create-policy)
    body="${2:?JSON body required}"
    _conto_request POST /api/policies "$body"
    ;;

  get-rules)
    policy_id="${2:?policy_id required}"
    _conto_request GET "/api/policies/$policy_id/rules"
    ;;

  add-rule)
    policy_id="${2:?policy_id required}"
    body="${3:?JSON body required}"
    _conto_request POST "/api/policies/$policy_id/rules" "$body"
    ;;

  update-rule)
    # Applies a tighter rule, such as a lower limit. Otherwise proposes the
    # policy's rules with this one changed.
    policy_id="${2:?policy_id required}"
    rule_id="${3:?rule_id required}"
    body="${4:?JSON body required}"
    current=$(_conto_request GET "/api/policies/$policy_id/rules") || { echo "$current"; exit 1; }
    if ! echo "$current" | jq -e --arg id "$rule_id" '.rules | any(.id == $id)' > /dev/null; then
      echo "Error: rule $rule_id is not on policy $policy_id." >&2
      exit 1
    fi
    rules=$(echo "$current" | jq -c --arg id "$rule_id" --argjson change "$body" \
      '[.rules[] | if .id == $id then . + $change else . end]' | _conto_proposal_rules)
    _conto_tighten_or_propose PATCH "/api/policies/$policy_id/rules/$rule_id" "$body" update_policy \
      "$(jq -n --arg policy_id "$policy_id" --argjson rules "$rules" '{policy_id: $policy_id, rules: $rules}')"
    ;;

  set-rules)
    policy_id="${2:?policy_id required}"
    body="${3:?JSON body required}"
    rules=$(echo "$body" | jq -c '.rules' | _conto_proposal_rules)
    _conto_tighten_or_propose PUT "/api/policies/$policy_id/rules" "$body" update_policy \
      "$(jq -n --arg policy_id "$policy_id" --argjson rules "$rules" '{policy_id: $policy_id, rules: $rules}')"
    ;;

  update-policy)
    policy_id="${2:?policy_id required}"
    body="${3:?JSON body required}"
    if echo "$body" | jq -e 'has("isActive")' > /dev/null; then
      echo "Error: use activate-policy or deactivate-policy to turn a policy on or off." >&2
      exit 1
    fi
    input=$(echo "$body" | jq -c --arg policy_id "$policy_id" \
      '{policy_id: $policy_id}
       + (if has("name") then {name: .name} else {} end)
       + (if has("description") then {description: .description} else {} end)
       + (if has("priority") then {priority: .priority} else {} end)')
    if echo "$body" | jq -e 'has("rules")' > /dev/null; then
      # The policy route does not take rules, so a rules change is proposed.
      rules=$(echo "$body" | jq -c '.rules' | _conto_proposal_rules)
      _conto_propose update_policy "$(echo "$input" | jq -c --argjson rules "$rules" '. + {rules: $rules}')"
    else
      _conto_tighten_or_propose PATCH "/api/policies/$policy_id" "$body" update_policy "$input"
    fi
    ;;

  activate-policy)
    policy_id="${2:?policy_id required}"
    _conto_tighten_or_propose PATCH "/api/policies/$policy_id" '{"isActive":true}' activate_policy \
      "$(jq -n --arg policy_id "$policy_id" '{policy_id: $policy_id}')"
    ;;

  # ── Policy change proposals (an owner confirms each one) ──

  deactivate-policy|delete-policy)
    policy_id="${2:?policy_id required}"
    action="${1//-/_}"
    _conto_propose "$action" "$(jq -n --arg policy_id "$policy_id" '{policy_id: $policy_id}')"
    ;;

  delete-rule)
    # Proposes the policy's current rules without this one.
    policy_id="${2:?policy_id required}"
    rule_id="${3:?rule_id required}"
    current=$(_conto_request GET "/api/policies/$policy_id/rules") || { echo "$current"; exit 1; }
    if ! echo "$current" | jq -e --arg id "$rule_id" '.rules | any(.id == $id)' > /dev/null; then
      echo "Error: rule $rule_id is not on policy $policy_id." >&2
      exit 1
    fi
    rules=$(echo "$current" | jq -c --arg id "$rule_id" '[.rules[] | select(.id != $id)]' | _conto_proposal_rules)
    if [[ "$rules" == "[]" ]]; then
      echo "Error: that is the policy's only rule. Use delete-policy to remove the policy instead." >&2
      exit 1
    fi
    _conto_propose update_policy \
      "$(jq -n --arg policy_id "$policy_id" --argjson rules "$rules" '{policy_id: $policy_id, rules: $rules}')"
    ;;

  change-status)
    change_id="${2:?change_id required}"
    _conto_request GET "/api/sdk/owner-actions/$change_id"
    ;;

  connect)
    # Ask the account owner to approve this agent from a link. No browser or
    # local callback here, so it works from a server or a cloud sandbox.
    AGENT_NAME="${2:-openclaw-agent}"
    OWNER_EMAIL="${3:-}"
    WALLET_ADDRESS="${4:-}"
    CHAIN_TYPE="${5:-EVM}"
    CHAIN_ID="${6:-42431}"

    REQUEST_BODY=$(jq -cn --arg name "$AGENT_NAME" --arg email "$OWNER_EMAIL" \
      --arg wallet "$WALLET_ADDRESS" --arg chainType "$CHAIN_TYPE" --arg chainId "$CHAIN_ID" \
      '{agentName: $name, clientName: "conto-skill"}
       + (if $email != "" then {email: $email} else {} end)
       + (if $wallet != "" then {wallet: {address: $wallet, chainType: $chainType, chainId: $chainId}} else {} end)')
    RESPONSE=$(curl -sS -w "\n%{http_code}" -X POST -H "Content-Type: application/json" \
      -d "$REQUEST_BODY" "${API_URL}/api/agents/setup-requests")
    HTTP_CODE=$(echo "$RESPONSE" | tail -1)
    RESPONSE_BODY=$(echo "$RESPONSE" | sed '$d')
    if [[ "$HTTP_CODE" != "201" ]]; then
      echo "{\"error\": true, \"httpStatus\": ${HTTP_CODE:-0}, \"response\": ${RESPONSE_BODY:-null}}"
      exit 1
    fi
    DEVICE_CODE=$(echo "$RESPONSE_BODY" | jq -r '.deviceCode // empty')
    if [[ ! "$DEVICE_CODE" =~ ^conto_setupreq_[a-f0-9]{64}$ ]]; then
      echo '{"error": true, "message": "The server answered without a setup request."}'
      exit 1
    fi
    # The device code picks up the agent key, so keep it owner-only.
    mkdir -p "$(dirname "$CONNECT_STATE")"
    (umask 077 && echo "$RESPONSE_BODY" | jq --arg url "$API_URL" \
      '{apiUrl: $url, deviceCode, userCode, link: .verificationUrlComplete, expiresAt, intervalSeconds}' \
      > "$CONNECT_STATE")
    echo "$RESPONSE_BODY" | jq --arg email "$OWNER_EMAIL" '{
      status: "pending",
      link: .verificationUrlComplete,
      userCode,
      expiresAt,
      emailed: ($email != "" and .emailSent != false),
      tellThePerson: (if $email != "" and .emailSent != false
        then "Conto emailed you a link. Check that it shows the code \(.userCode), then approve."
        else "Open \(.verificationUrlComplete), check that it shows the code \(.userCode), then approve." end),
      nextStep: "Run: bash conto-check.sh connect-wait"
    }'
    ;;

  connect-wait)
    # Wait for the approval started by connect, then save the agent key.
    WAIT_SECONDS="${2:-900}"
    if [[ ! -f "$CONNECT_STATE" ]]; then
      echo '{"error": true, "message": "No setup request is waiting. Run connect first."}'
      exit 1
    fi
    if [[ "$(jq -r '.apiUrl' "$CONNECT_STATE")" != "$API_URL" ]]; then
      echo '{"error": true, "message": "The waiting setup request is for another CONTO_API_URL. Run connect again."}'
      exit 1
    fi
    DEVICE_CODE=$(jq -r '.deviceCode' "$CONNECT_STATE")
    INTERVAL=$(jq -r '.intervalSeconds // 5' "$CONNECT_STATE")
    DEADLINE=$(( $(date +%s) + WAIT_SECONDS ))
    while :; do
      RESPONSE=$(curl -sS -w "\n%{http_code}" -H "Authorization: Bearer $DEVICE_CODE" \
        "${API_URL}/api/agents/setup-requests")
      HTTP_CODE=$(echo "$RESPONSE" | tail -1)
      RESPONSE_BODY=$(echo "$RESPONSE" | sed '$d')
      STATUS=""
      if [[ "$HTTP_CODE" == "200" ]]; then
        STATUS=$(echo "$RESPONSE_BODY" | jq -r '.status // empty')
      elif [[ "$HTTP_CODE" != "429" ]]; then
        echo "{\"error\": true, \"httpStatus\": ${HTTP_CODE:-0}, \"response\": ${RESPONSE_BODY:-null}}"
        exit 1
      fi
      case "$STATUS" in
        approved)
          SDK_KEY_VALUE=$(echo "$RESPONSE_BODY" | jq -r '.sdkKey')
          AGENT_ID=$(echo "$RESPONSE_BODY" | jq -r '.agentId')
          AGENT_NAME=$(echo "$RESPONSE_BODY" | jq -r '.agentName')
          _save_sdk_key "$SDK_KEY_VALUE"
          rm -f "$CONNECT_STATE"
          jq -n --arg id "$AGENT_ID" --arg name "$AGENT_NAME" --arg config "$SAVED_CONFIG" \
            '{status: "approved", agent: {id: $id, name: $name}, keySavedIn: $config,
              nextStep: "Run: bash conto-check.sh budget"}'
          exit 0
          ;;
        denied)
          rm -f "$CONNECT_STATE"
          echo '{"status": "denied", "nextStep": "The person declined. Do not ask again unless they tell you to."}'
          exit 2
          ;;
        expired | delivered)
          rm -f "$CONNECT_STATE"
          echo "$RESPONSE_BODY" | jq '{status, nextStep}'
          exit 1
          ;;
      esac
      if (( $(date +%s) + INTERVAL > DEADLINE )); then
        jq '{status: "pending", link, userCode, expiresAt,
             nextStep: "Still waiting. Run connect-wait again."}' "$CONNECT_STATE"
        exit 4
      fi
      sleep "$INTERVAL"
    done
    ;;

  setup)
    AGENT_NAME="${2:-openclaw-agent}"
    WALLET_ADDRESS="${3:-}"
    CHAIN_TYPE="${4:-EVM}"
    CHAIN_ID="${5:-42431}"

    if [[ -z "$WALLET_ADDRESS" ]]; then
      echo "Usage: conto-check.sh setup <agent_name> <wallet_address> [chain_type] [chain_id]"
      echo ""
      echo "  agent_name:     Name for your agent (default: openclaw-agent)"
      echo "  wallet_address: Your wallet address (0x... for EVM, base58 for Solana)"
      echo "  chain_type:     EVM or SOLANA (default: EVM)"
      echo "  chain_id:       Chain ID (default: 42431 for Tempo Testnet)"
      echo "                  Common: 8453 (Base), 42431 (Tempo Testnet), 1 (Ethereum)"
      exit 1
    fi

    # Find a free port
    CALLBACK_PORT=$(python3 -c 'import socket; s=socket.socket(); s.bind(("",0)); print(s.getsockname()[1]); s.close()')
    CALLBACK_STATE=$(python3 -c 'import secrets; print(secrets.token_hex(16))')
    TMPFILE=$(mktemp)
    trap "rm -f '$TMPFILE'" EXIT

    # Start a temporary HTTP server for the callback. The dashboard sends the
    # new SDK key as a form POST, so it never appears in a URL. Cancel comes
    # back as a GET with only an error. Values reach Python as arguments, never
    # as code.
    python3 - "$CALLBACK_PORT" "$CALLBACK_STATE" "$TMPFILE" <<'PY' &
import html, http.server, json, sys, time, urllib.parse

port, expected_state, out_path = int(sys.argv[1]), sys.argv[2], sys.argv[3]
MAX_BODY = 16 * 1024

class Handler(http.server.BaseHTTPRequestHandler):
    def _page(self, status, title, text):
        self.send_response(status)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(('<h1>%s</h1><p>%s</p>' % (html.escape(title), html.escape(text))).encode())

    def _finish(self, result):
        with open(out_path, 'w') as f:
            json.dump(result, f)
        self.server.done = True

    def _answer(self, params, from_form):
        value = lambda name: params.get(name, [''])[0]
        if value('state') != expected_state:
            self._page(400, 'Setup Failed', 'Invalid setup state. Please retry the setup command.')
            return
        error = value('error')
        if error:
            self._page(200, 'Setup Failed', error + '. You can close this window.')
            self._finish({'error': error})
        elif from_form and value('sdkKey'):
            self._page(200, 'Agent Connected!', 'You can close this window and return to your terminal.')
            self._finish({'sdkKey': value('sdkKey'), 'agentId': value('agentId'), 'org': value('org')})
        else:
            self._page(400, 'Setup Error', 'No SDK key received.')
            self._finish({'error': 'No SDK key in callback'})

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != '/callback':
            self.send_response(404)
            self.end_headers()
            return
        self._answer(urllib.parse.parse_qs(parsed.query), from_form=False)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != '/callback':
            self.send_response(404)
            self.end_headers()
            return
        length = int(self.headers.get('Content-Length') or 0)
        if length <= 0 or length > MAX_BODY:
            self._page(413, 'Setup Error', 'The setup response was empty or too large.')
            return
        body = self.rfile.read(length).decode('utf-8', 'replace')
        self._answer(urllib.parse.parse_qs(body), from_form=True)

    def log_message(self, *a): pass

server = http.server.HTTPServer(('127.0.0.1', port), Handler)
server.timeout = 1
server.done = False
deadline = time.time() + 300
try:
    while not server.done and time.time() < deadline:
        server.handle_request()
except Exception:
    pass
PY
    SERVER_PID=$!

    # Build setup URL, every value encoded
    SETUP_URL=$(python3 - "$API_URL" "$CALLBACK_PORT" "$CALLBACK_STATE" "$AGENT_NAME" "$WALLET_ADDRESS" "$CHAIN_TYPE" "$CHAIN_ID" <<'PY'
import sys, urllib.parse
api, port, state, name, wallet, chain_type, chain_id = sys.argv[1:8]
query = urllib.parse.urlencode({
    'callback': 'http://127.0.0.1:%s/callback' % port,
    'state': state,
    'name': name,
    'wallet': wallet,
    'chainType': chain_type,
    'chainId': chain_id,
})
print('%s/agent-setup?%s' % (api.rstrip('/'), query))
PY
)

    echo "Opening browser for Conto agent setup..."
    echo "If the browser doesn't open, visit:"
    echo "  ${SETUP_URL}"
    echo ""

    # Open browser (macOS / Linux)
    if command -v open &>/dev/null; then
      open "$SETUP_URL" 2>/dev/null || true
    elif command -v xdg-open &>/dev/null; then
      xdg-open "$SETUP_URL" 2>/dev/null || true
    fi

    echo "Waiting for approval (timeout: 5 minutes)..."
    wait $SERVER_PID 2>/dev/null || true

    # Read result
    if [[ ! -f "$TMPFILE" ]] || [[ ! -s "$TMPFILE" ]]; then
      echo "Error: Setup timed out or failed"
      exit 1
    fi

    RESULT=$(cat "$TMPFILE")
    ERROR=$(echo "$RESULT" | jq -r '.error // empty')
    if [[ -n "$ERROR" ]]; then
      echo "Error: $ERROR"
      exit 1
    fi

    SDK_KEY_VALUE=$(echo "$RESULT" | jq -r '.sdkKey')
    AGENT_ID=$(echo "$RESULT" | jq -r '.agentId')
    ORG_NAME=$(echo "$RESULT" | jq -r '.org')

    if [[ -z "$SDK_KEY_VALUE" || "$SDK_KEY_VALUE" == "null" ]]; then
      echo "Error: No SDK key received"
      exit 1
    fi

    # Write to openclaw.json
    OPENCLAW_CONFIG="$HOME/.openclaw/openclaw.json"
    mkdir -p "$(dirname "$OPENCLAW_CONFIG")"

    if [[ -f "$OPENCLAW_CONFIG" ]]; then
      UPDATED=$(jq --arg key "$SDK_KEY_VALUE" --arg url "$API_URL" \
        '.skills.entries.conto.env.CONTO_SDK_KEY = $key | .skills.entries.conto.env.CONTO_API_URL = $url' \
        "$OPENCLAW_CONFIG")
      echo "$UPDATED" > "$OPENCLAW_CONFIG"
    else
      jq -n --arg key "$SDK_KEY_VALUE" --arg url "$API_URL" \
        '{skills: {entries: {conto: {env: {CONTO_SDK_KEY: $key, CONTO_API_URL: $url}}}}}' \
        > "$OPENCLAW_CONFIG"
    fi

    # Verify connection
    echo ""
    echo "Verifying connection..."
    VERIFY_RESPONSE=$(curl -sS -w "\n%{http_code}" \
      -H "Authorization: Bearer $SDK_KEY_VALUE" \
      "${API_URL}/api/sdk/setup" 2>/dev/null || echo "000")
    VERIFY_CODE=$(echo "$VERIFY_RESPONSE" | tail -1)

    if [[ "$VERIFY_CODE" == "200" ]]; then
      echo ""
      echo "Agent setup complete."
      echo "  Agent:        $AGENT_NAME ($AGENT_ID)"
      echo "  Organization: $ORG_NAME"
      echo "  Wallet:       $WALLET_ADDRESS"
      echo "  SDK Key:      ${SDK_KEY_VALUE:0:16}..."
      echo "  Config:       $OPENCLAW_CONFIG"
      echo ""
      echo "Test it: bash $(dirname "$0")/conto-check.sh budget"
    else
      echo ""
      echo "SDK key saved but verification returned HTTP $VERIFY_CODE."
      echo "The key may need a moment to activate. Try:"
      echo "  bash $(dirname "$0")/conto-check.sh budget"
    fi
    ;;

  help|*)
    cat <<USAGE
Conto Policy Check & Management — OpenClaw Helper

Setup:
  connect       [name] [owner_email] [wallet] [chain_type] [chain_id]  Ask the owner to approve from a link
  connect-wait  [seconds]                                Wait for approval and save the agent key
  setup         <name> <wallet> [chain_type] [chain_id]  Auto-setup via browser on this computer

Payment Commands (standard SDK key):
  approve       <amount> <recipient> <sender> <chain_id> [purpose] [category]
  confirm       <payment_request_id> <tx_hash> [approval_token]
  pending-approvals                  List payments awaiting human review
  approve-request <approval_request_id> <human_action_token> [comment]  Approve a pending payment
  deny-request    <approval_request_id> <human_action_token> [comment]  Deny a pending payment
  x402          <amount> <recipient> <resource_url> [session_id] [payment_id]
  x402-record   <amount> <recipient> <resource_url> <payment_id> <tx_hash> <grant_id> <grant_signature> [session_id]
  budget        [session_id]  Check aggregate or session-specific x402 spend
  services      List x402 services this agent has used

Policy Commands (requires admin SDK key, tightening changes apply at once):
  policies                          List all policies
  policy        <id>                Get a single policy with rules
  create-policy <json>              Create a new policy
  get-rules     <policy_id>         List rules for a policy
  add-rule      <policy_id> <json>  Add a rule to a policy
  update-rule   <policy_id> <rule_id> <json>  Change a rule, such as lowering a limit
  set-rules     <policy_id> <json>  Replace all rules on a policy
  update-policy <id> <json>         Change a policy's name, description, priority, or rules
  activate-policy <id>              Turn a policy on

  When a change would loosen the policy, these propose it for an owner to
  confirm and return a reviewUrl.

Policy Change Proposals (an owner confirms each one, returns a reviewUrl):
  deactivate-policy <id>            Propose turning a policy off
  delete-policy     <id>            Propose deleting a policy
  delete-rule       <policy_id> <rule_id>  Propose removing a single rule
  change-status     <change_id>     Check whether the owner confirmed a proposal

Environment:
  CONTO_SDK_KEY   (required) Your Conto SDK API key
  CONTO_API_URL   (optional) API base URL, default: https://conto.finance

Examples:
  # Set up a new agent (opens browser for approval)
  bash conto-check.sh setup my-agent 0x80Ca... EVM 42431

  # Check policy before payment (chain_id: 8453=Base, 42431=Tempo Testnet)
  bash conto-check.sh approve 50 0xabc... 0x123... 8453 "Pay for API" API_PROVIDER

  # Review and approve a payment from OpenClaw
  bash conto-check.sh pending-approvals
  bash conto-check.sh approve-request cmrApproval... HUMAN_ACTION_TOKEN "Approved by the owner"

  # List policies
  bash conto-check.sh policies

  # Create a \$200 per-tx limit policy
  bash conto-check.sh create-policy '{"name":"Max \$200","policyType":"SPEND_LIMIT","priority":10,"isActive":true,"rules":[{"ruleType":"MAX_AMOUNT","operator":"LTE","value":"200","action":"ALLOW"}]}'

  # Block an address
  bash conto-check.sh create-policy '{"name":"Blocklist","policyType":"COUNTERPARTY","priority":50,"isActive":true,"rules":[{"ruleType":"BLOCKED_COUNTERPARTIES","operator":"IN_LIST","value":"[\"0xbad...\"]","action":"DENY"}]}'

  # Add a rule to existing policy
  bash conto-check.sh add-rule cmm59z... '{"ruleType":"DAILY_LIMIT","operator":"LTE","value":"1000","action":"ALLOW"}'

  # Lower a daily limit
  bash conto-check.sh update-rule cmm59z... cmr1... '{"value":"500"}'

  # Propose deleting a policy, then share the reviewUrl with the owner
  bash conto-check.sh delete-policy cmm59z...
  bash conto-check.sh change-status CHANGE_ID
USAGE
    ;;
esac
