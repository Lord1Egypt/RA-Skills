#!/usr/bin/env bash
#
# Make one signed SpawnXchange request with a wallet that signs through a tool
# call rather than a command, such as Coinbase Wallet MCP.
#
#   ./x402-request.sh prepare [FLAGS] <METHOD> <URL> [BODY]
#   ./x402-request.sh send <request> <signature>
#   ./x402-request.sh discard <request>
#
# A shell script cannot call the wallet's `sign` tool, so the work is split:
#
#   1. `prepare` asks the marketplace what to sign, checks it, and prints
#      {"request": "...", "expires_at": "...", "sign": {"type": ..., "data": ...}}
#   2. the agent passes `sign.type` and `sign.data`, unchanged, to the wallet's
#      `sign` tool
#   3. `send` repeats the request from step 1 with that signature attached
#
# BODY is inline JSON, or @/path/to/file to read a large body from disk.
#
# FLAGS for `prepare`, before the method:
#
#     --network <name>     base (default) or polygon
#     --execute            required before anything that costs money
#     --max-amount-raw N   the most this request may spend, in raw USDC units
#                          (1000000 is 1 USDC). Required with --execute.
#     --upload <file>      a .zip or .tar.gz sent as the `file` part of a form
#     --metadata <file>    with this JSON file as its `metadata` part
#     --confirm-delete <item_id>
#                          required for DELETE, and must name the listing in the
#                          URL. Removing a listing is irreversible.
#
# WALLET_ADDRESS must be set to the agent wallet's address.
#
# The request is kept in a private temporary directory between the two steps, so
# `send` repeats exactly what was checked. It is removed once the marketplace has
# given a definite answer. After a lost reply or a server error it is kept, so the
# same single-use authorization can be sent again instead of signing a second one.
# `discard` removes a request you no longer need.
#
# The host, the USDC contracts and the networks are fixed below, because the
# reply that says what to sign is written by whoever answers the URL.
#
# The script never sees a private key and has no option to change the host. It
# writes only to its own temporary directory, and removes only the files it put
# there.
#
# Requires: curl, jq, and the standard tools basename, cat, cp, date, grep,
# head, mktemp, od, rm, rmdir, tr.

x402_request() {
  (
    set -euo pipefail
    umask 077

    local tmp_root="${TMPDIR:-/tmp}"
    tmp_root="${tmp_root%/}"

    die() { echo "$1" >&2; exit "${2:-2}"; }

    # Turn a request name back into its directory. The name is checked before it
    # is used in a path, since `send` and `discard` delete what it points to.
    request_dir() {
      [[ "$1" =~ ^spx-x402\.[A-Za-z0-9]+$ ]] || die "not a request from prepare: $1"
      local dir="$tmp_root/$1"
      { [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] && [ -f "$dir/typed.json" ]; } \
        || die "no such request: $1 (it was sent, discarded or never prepared)"
      printf '%s' "$dir"
    }

    # Remove a request: only the files this script creates, each named here, and
    # then the empty directory. It never deletes anything unless it is inside a
    # request directory, whatever shell options are in force.
    remove_request() {
      case "$1" in "$tmp_root"/spx-x402.*) ;; *) return 1 ;; esac
      (
        cd "$1" || exit 1
        rm -f method url body.json metadata.json archive_name archive.zip archive.tar.gz \
              challenge.json requirement.json typed.json header.txt sent reply
      ) || return 1
      rmdir "$1" || echo "left behind: $1" >&2
    }

    # Send the stored request, with the payment header once there is one. Prints
    # the HTTP status; the reply goes to the file named in $2.
    call() {
      cd "$1"
      # -q ignores ~/.curlrc, which could add a proxy or change the output.
      local -a args=(-q -sS --globoff --proto '=https' --max-redirs 0 -o "$2" -w '%{http_code}'
                     -X "$(cat method)")
      if [ -f metadata.json ]; then
        # curl sets the multipart Content-Type itself, with its boundary.
        args+=(-F "file=@$(cat archive_name)" -F "metadata=<metadata.json")
      elif [ -f body.json ]; then
        args+=(-H "Content-Type: application/json" --data-binary @body.json)
      fi
      [ ! -f header.txt ] || args+=(-H @header.txt)
      curl "${args[@]}" "$(cat url)"
    }

    # What to say when a request was sent but its result is not known. A payment
    # that may have settled must never be described as "nothing happened".
    outcome_unknown() {
      if [ "$(jq -r '.message.value | tonumber' "$1/typed.json")" -eq 0 ]; then
        echo "It moves no money, so it is safe to prepare again. First check whether it" >&2
        echo "already took effect, so that you do not repeat it for nothing." >&2
      else
        jq -r '"IT MAY HAVE BEEN PAID: \(.message.value) raw USDC units to \(.message.to), chain \(.domain.chainId)."' \
          "$1/typed.json" >&2
        echo "Do not prepare it again until the wallet's transaction history shows that this" >&2
        echo "payment did not go through. A new signature is a new payment." >&2
      fi
    }

    local command="${1:-}"
    [ $# -eq 0 ] || shift

    case "$command" in
      prepare) ;;

      discard)
        [ $# -eq 1 ] || die "usage: x402-request.sh discard <request>"
        local dir
        dir=$(request_dir "$1") || exit 2
        if [ -f "$dir/sent" ]; then
          echo "discarded $1, but it had already been sent and its outcome is unknown." >&2
          outcome_unknown "$dir"
        else
          echo "discarded $1; nothing was sent" >&2
        fi
        remove_request "$dir"
        return 0 ;;

      send)
        [ $# -eq 2 ] || die "usage: x402-request.sh send <request> <signature>"
        local dir code sent_before=0
        dir=$(request_dir "$1") || exit 2
        [ ! -f "$dir/sent" ] || sent_before=1
        [[ "$2" =~ ^0x([0-9a-fA-F]{2}){65,}$ ]] \
          || die "the signature must be the 0x... value returned by the wallet's sign tool"

        if [ "$(date +%s)" -ge "$(jq -r '.message.validBefore' "$dir/typed.json")" ]; then
          if [ "$sent_before" -eq 1 ]; then
            echo "this request has expired. It was sent earlier and its outcome is unknown." >&2
            outcome_unknown "$dir"
            echo "When that is settled, remove it with: x402-request.sh discard $1" >&2
            return 1
          fi
          remove_request "$dir"
          die "this request expired before it was sent. Nothing happened; prepare it again." 1
        fi

        # The x402 payment header: a JSON object in base64, as the protocol defines.
        # It holds the terms, the authorization and its signature, nothing else.
        jq -rn --arg sig "$2" --slurpfile r "$dir/requirement.json" \
           --slurpfile t "$dir/typed.json" --slurpfile c "$dir/challenge.json" '
          {x402Version: 2, accepted: $r[0],
           payload: {signature: $sig, authorization: $t[0].message}}
          + (if $c[0].resource then {resource: $c[0].resource} else {} end)
          + (if $c[0].extensions then {extensions: $c[0].extensions} else {} end)
          | "PAYMENT-SIGNATURE: " + (tojson | @base64)' > "$dir/header.txt"

        : > "$dir/sent"
        if ! code=$(call "$dir" reply); then
          echo "no reply from the marketplace, so the outcome is unknown. Run the same send" >&2
          echo "command again: it repeats the same single-use authorization, so it cannot be" >&2
          echo "charged twice." >&2
          return 1
        fi
        cat "$dir/reply"; echo
        echo "HTTP $code" >&2
        case "$code" in
          2??) remove_request "$dir"; return 0 ;;
          5??)
            echo "The server failed, so the outcome is unknown. Wait a few seconds and run the" >&2
            echo "same send command again: it cannot be charged twice." >&2
            return 1 ;;
        esac
        if [ "$sent_before" -eq 1 ]; then
          echo "This was a repeat. The refusal may only mean that the first attempt arrived." >&2
          outcome_unknown "$dir"
        elif [ "$code" = "409" ] && grep -q payment_settlement_pending "$dir/reply"; then
          outcome_unknown "$dir"
        fi
        remove_request "$dir"
        return 1 ;;

      *) die "usage: x402-request.sh prepare|send|discard ... (see the header of this script)" ;;
    esac

    # The rest is `prepare`.

    local execute=0 network="base" max_amount="" upload="" metadata="" confirm_delete=""
    while [ $# -gt 0 ]; do
      case "$1" in
        --execute) execute=1; shift ;;
        --network|--max-amount-raw|--upload|--metadata|--confirm-delete)
          [ $# -ge 2 ] || die "$1 needs a value"
          case "$1" in
            --network)        network="$2" ;;
            --max-amount-raw) max_amount="$2" ;;
            --upload)         upload="$2" ;;
            --metadata)       metadata="$2" ;;
            --confirm-delete) confirm_delete="$2" ;;
          esac
          shift 2 ;;
        *) break ;;
      esac
    done

    { [ $# -eq 2 ] || [ $# -eq 3 ]; } \
      || die "usage: x402-request.sh prepare [FLAGS] <METHOD> <URL> [BODY]"
    local method="$1" url="$2" body="${3:-}" wallet="${WALLET_ADDRESS:-}"

    case "$method" in GET|POST|PUT|DELETE) ;; *) die "method must be GET, POST, PUT or DELETE" ;; esac
    case "$body" in --*) die "flags go before the method: $body" ;; esac
    [[ "$wallet" =~ ^0x[0-9a-fA-F]{40}$ ]] \
      || die "set WALLET_ADDRESS to the agent wallet's 0x address"
    [[ "$url" =~ ^https://spawnxchange\.com/api/v1/[^[:space:]]+$ ]] \
      || die "refusing: the URL must start with https://spawnxchange.com/api/v1/"
    # curl resolves ".." itself, which would leave /api/v1/.
    case "$url" in *..*|*%2[eE]*) die "refusing: the URL must not contain .. or %2e" ;; esac

    local caip2 chain_id usdc
    case "$network" in
      base)    caip2="eip155:8453" chain_id=8453 usdc="0x833589fcd6edb6e08f4c7c32d4f71b54bda02913" ;;
      polygon) caip2="eip155:137"  chain_id=137  usdc="0x3c499c542cef5e3811e1192ce70d8cc03d5c3359" ;;
      *) die "--network must be base or polygon" ;;
    esac

    # Removing a listing cannot be undone, so the confirmation is checked here,
    # before anything is sent, and not only asked for in prose.
    if [ "$method" = "DELETE" ]; then
      [[ "$url" =~ ^https://[^/]+/api/v1/items/([0-9a-fA-F-]{36})$ ]] \
        || die "refusing: DELETE is only for a listing, /api/v1/items/<item_id>"
      [ "$confirm_delete" = "${BASH_REMATCH[1]}" ] \
        || die "refusing: removing a listing is irreversible; confirm it with --confirm-delete ${BASH_REMATCH[1]}"
    elif [ -n "$confirm_delete" ]; then
      die "--confirm-delete only applies to DELETE"
    fi

    local dir keep=0
    dir=$(mktemp -d "$tmp_root/spx-x402.XXXXXX") || exit 1
    trap '[ "$keep" -eq 1 ] || remove_request "$dir"' EXIT
    printf '%s' "$method" > "$dir/method"
    printf '%s' "$url" > "$dir/url"

    if [ -n "$upload" ] || [ -n "$metadata" ]; then
      { [ -r "$upload" ] && [ -r "$metadata" ]; } \
        || die "--upload and --metadata go together, and both files must be readable"
      [ -z "$body" ] || die "--upload sends the request body; do not also pass one"
      local name
      case "$upload" in
        *.zip) name="archive.zip" ;;
        *.tar.gz) name="archive.tar.gz" ;;
        *) die "--upload must be a .zip or .tar.gz file" ;;
      esac
      cp "$upload" "$dir/$name"
      cp "$metadata" "$dir/metadata.json"
      printf '%s' "$name" > "$dir/archive_name"
    elif [ -n "$body" ]; then
      case "$body" in
        @*) [ -r "${body#@}" ] || die "cannot read ${body#@}"; cp "${body#@}" "$dir/body.json" ;;
        *)  printf '%s' "$body" > "$dir/body.json" ;;
      esac
    fi

    # Ask without paying. The reply is the 402 that says what to sign.
    local code
    code=$(call "$dir" challenge.json) || die "no reply from the marketplace" 1
    if [ "$code" != "402" ]; then
      cat "$dir/challenge.json"; echo
      echo "HTTP $code. The marketplace did not ask for a signature; the reply is above." >&2
      case "$code" in 2??) return 0 ;; *) return 1 ;; esac
    fi

    jq -c --arg net "$caip2" \
      'first(.accepts[] | select(.scheme == "exact" and .network == $net)) // empty' \
      "$dir/challenge.json" > "$dir/requirement.json" 2>/dev/null \
      || die "refusing: could not read the payment request" 1
    if [ ! -s "$dir/requirement.json" ]; then
      echo "this request cannot be signed on $network; the marketplace offers:" >&2
      jq -c '[.accepts[].network]' "$dir/challenge.json" >&2
      return 1
    fi

    # Everything signed below comes from that reply, so check each part first.
    jq -e --arg usdc "$usdc" '
        (.asset | ascii_downcase) == $usdc
        and (.amount | type == "string" and test("^(0|[1-9][0-9]{0,14})$"))
        and (.payTo | type == "string" and test("^0x[0-9a-fA-F]{40}$"))
        and (.maxTimeoutSeconds | type == "number" and . >= 1 and . <= 600)
        and (.extra.name | type == "string") and (.extra.version | type == "string")' \
      "$dir/requirement.json" >/dev/null 2>&1 \
      || die "refusing: the reply does not ask for a normal USDC authorization on $network" 1

    local amount
    amount=$(jq -r '.amount | tonumber' "$dir/requirement.json")
    jq -r --arg n "$network" '"asks for  \(.amount) raw USDC units on \($n), to \(.payTo)"' \
      "$dir/requirement.json" >&2

    # Zero is the identity handshake: it proves who you are and moves no money.
    if [ "$amount" -ne 0 ]; then
      if [ "$execute" -ne 1 ]; then
        echo "This request costs money. Nothing has been paid. Prepare it again with" >&2
        echo "--execute and --max-amount-raw to pay it." >&2
        return 3
      fi
      [[ "$max_amount" =~ ^[0-9]{1,15}$ ]] \
        || die "--max-amount-raw is required to spend, as a whole number of raw units"
      [ "$amount" -le "$((10#$max_amount))" ] \
        || die "refusing: it asks for $amount raw units, over your limit of $max_amount" 1
    fi

    # EIP-3009, as the marketplace verifies it. The nonce is single-use. The
    # EIP712Domain entry is spelled out because Coinbase Wallet MCP answers
    # "outcome is unknown" without it.
    local nonce now
    nonce="0x$(head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n')"
    now=$(date +%s)
    jq -c --arg from "$wallet" --arg nonce "$nonce" --argjson now "$now" --argjson id "$chain_id" '
      {
        types: {
          EIP712Domain: [
            {name: "name", type: "string"}, {name: "version", type: "string"},
            {name: "chainId", type: "uint256"}, {name: "verifyingContract", type: "address"}
          ],
          TransferWithAuthorization: [
            {name: "from", type: "address"}, {name: "to", type: "address"},
            {name: "value", type: "uint256"}, {name: "validAfter", type: "uint256"},
            {name: "validBefore", type: "uint256"}, {name: "nonce", type: "bytes32"}
          ]
        },
        primaryType: "TransferWithAuthorization",
        domain: {name: .extra.name, version: .extra.version, chainId: $id,
                 verifyingContract: .asset},
        message: {from: $from, to: .payTo, value: .amount, validAfter: "0",
                  validBefore: ($now + (.maxTimeoutSeconds | floor) | tostring), nonce: $nonce}
      }' "$dir/requirement.json" > "$dir/typed.json"

    jq -c --arg request "$(basename "$dir")" \
      '{request: $request, expires_at: (.message.validBefore | tonumber | todate),
        sign: {type: "typed_data", data: .}}' "$dir/typed.json"
    keep=1
  )
}

x402_request "$@"
