#!/usr/bin/env python3
"""AI Agent Procurement Approval Gate & Anti-Price-Drift Guard (Zero-Dependency Python 3).

Demonstrates how to wire an AI coding or sourcing agent safely to Shanjing Ecommerce API
(https://ecommerce-api.shanjing-inc.com) without letting the model trigger uncontrolled
production orders:

  Phase 1 (Read-Only Quote):
    - product/get   -> Resolve mp_id / mp_skuId and stock
    - order/render  -> Dry-run payable amount (fen) + domestic shipping fee
    - Emit a deterministic Quote Fingerprint (SHA-256) and human approval summary.
    - Stop here unless a human explicitly approves the exact fingerprint.

  Phase 2 (Human-Approved Execution with Anti-Price-Drift Double-Check):
    - Verify the supplied --approve-token matches the quote fingerprint AND
      --confirm-human-approval is explicitly passed.
    - Re-run order/render right before order/create to verify:
        (a) SKU is still available (`unavailable_sku_list == []`)
        (b) Live payable amount did NOT drift above `--approved-max-fen`
    - Execute idempotent order/create with deterministic outer_purchase_id.

Usage (Phase 1 - Read-only quote):
  export ECOMMERCE_API_TOKEN="<your_token>"
  python3 examples/agent_approval_gate.py quote \
      --item-id 955611004382 --quantity 1 --address-file address.json

Usage (Phase 2 - Execute after human approval):
  python3 examples/agent_approval_gate.py execute \
      --item-id 955611004382 --quantity 1 --address-file address.json \
      --outer-purchase-id AG202612160001 \
      --approved-max-fen 7110 \
      --approve-token "<fingerprint_from_phase_1>" \
      --confirm-human-approval
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from client import DEFAULT_BASE_URL, EcommerceApiClient  # noqa: E402

ALNUM_RE = re.compile(r"^[A-Za-z0-9]+$")


def compute_quote_fingerprint(
    *,
    item_id: str,
    mp_id: int,
    mp_sku_id: int,
    quantity: int,
    payable_fen: int,
    receiver_city: str,
) -> str:
    """Deterministic SHA-256 prefix binding human approval to exact quote terms."""
    canonical = json.dumps(
        {
            "item_id": str(item_id),
            "mp_id": int(mp_id),
            "mp_skuId": int(mp_sku_id),
            "quantity": int(quantity),
            "payable_fen": int(payable_fen),
            "receiver_city": receiver_city,
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def fetch_quote(
    client: EcommerceApiClient,
    *,
    item_id: str,
    sku_id: Optional[str],
    quantity: int,
    address: Dict[str, Any],
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    """Run read-only product/get + order/render and return (quote, error)."""
    status, prod_resp = client.get_product(item_id)
    if status != 200 or not isinstance(prod_resp, dict) or not prod_resp.get("data"):
        return None, {"step": "product/get", "http_status": status, "response": prod_resp}

    product_data = prod_resp["data"]
    mp_id = int(product_data["mp_id"])
    sku_list = product_data.get("sku_list") or []
    if not sku_list:
        return None, {"step": "product/get", "error": "empty sku_list"}

    selected = None
    if sku_id is not None:
        for sku in sku_list:
            if str(sku.get("sku_id")) == str(sku_id) or str(sku.get("mp_skuId")) == str(sku_id):
                selected = sku
                break
    if selected is None:
        selected = next((s for s in sku_list if s.get("mp_skuId") and int(s.get("quantity", 0)) > 0), sku_list[0])

    mp_sku_id = int(selected["mp_skuId"])
    render_items = [{"itemId": mp_id, "skuId": mp_sku_id, "quantity": str(quantity)}]
    status, render_resp = client.render_order(
        items=render_items,
        receiver_address=address,
        warehouse_address=address,
        need_supplychain_service=False,
    )
    if status != 200 or not isinstance(render_resp, dict):
        return None, {"step": "order/render", "http_status": status, "response": render_resp}

    result = render_resp.get("result") or {}
    render_data = result.get("data") or {}
    unavailable = render_data.get("unavailable_sku_list") or []
    if not result.get("success") or unavailable:
        return None, {
            "step": "order/render",
            "error": "sku_unavailable",
            "unavailable_sku_list": unavailable,
            "response": render_resp,
        }

    payable_fen = int((render_data.get("total_real_pay_price") or {}).get("amount", 0))
    rendered_lines = render_data.get("render_item_list") or []
    shipping_fen = 0
    if rendered_lines:
        shipping_fen = int(((rendered_lines[0].get("mainland_shipping_fee") or {}).get("amount") or 0))

    receiver_city = f"{address.get('state', '')}/{address.get('city', '')}"
    fingerprint = compute_quote_fingerprint(
        item_id=item_id,
        mp_id=mp_id,
        mp_sku_id=mp_sku_id,
        quantity=quantity,
        payable_fen=payable_fen,
        receiver_city=receiver_city,
    )

    return {
        "item_id": str(item_id),
        "title": str(product_data.get("title") or f"Taobao Item {item_id}")[:120],
        "mp_id": mp_id,
        "mp_skuId": mp_sku_id,
        "quantity": quantity,
        "payable_fen": payable_fen,
        "payable_cny": round(payable_fen / 100.0, 2),
        "mainland_shipping_fee_fen": shipping_fen,
        "receiver_city": receiver_city,
        "quote_fingerprint": fingerprint,
    }, None


def cmd_quote(client: EcommerceApiClient, args: argparse.Namespace, address: Dict[str, Any]) -> int:
    quote, err = fetch_quote(
        client,
        item_id=args.item_id,
        sku_id=args.sku_id,
        quantity=args.quantity,
        address=address,
    )
    if err is not None:
        print(json.dumps({"status": "quote_failed", "detail": err}, ensure_ascii=False, indent=2))
        return 1

    packet = {
        "status": "awaiting_human_approval",
        "quote": quote,
        "human_approval_instruction": (
            "Review item, quantity, destination, and total CNY amount. "
            "To authorize order creation, pass --approve-token "
            f"{quote['quote_fingerprint']} --approved-max-fen {quote['payable_fen']} "
            "--confirm-human-approval to the `execute` subcommand."
        ),
    }
    print(json.dumps(packet, ensure_ascii=False, indent=2))
    return 0


def cmd_execute(client: EcommerceApiClient, args: argparse.Namespace, address: Dict[str, Any]) -> int:
    if not args.confirm_human_approval:
        print(
            json.dumps(
                {
                    "status": "blocked_missing_human_approval",
                    "reason": "Autonomous order creation is disabled. Pass --confirm-human-approval after human sign-off.",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2

    if not ALNUM_RE.match(args.outer_purchase_id):
        print("Error: --outer-purchase-id must be alphanumeric only", file=sys.stderr)
        return 2

    # Anti-price-drift re-verification right before calling order/create
    live_quote, err = fetch_quote(
        client,
        item_id=args.item_id,
        sku_id=args.sku_id,
        quantity=args.quantity,
        address=address,
    )
    if err is not None:
        print(json.dumps({"status": "aborted_reverify_failed", "detail": err}, ensure_ascii=False, indent=2))
        return 1

    assert live_quote is not None
    if live_quote["payable_fen"] > args.approved_max_fen:
        print(
            json.dumps(
                {
                    "status": "aborted_price_drift_detected",
                    "approved_max_fen": args.approved_max_fen,
                    "live_payable_fen": live_quote["payable_fen"],
                    "live_quote": live_quote,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    # Verify the human approved either the exact current quote or the approved ceiling quote
    expected_approved_fp = compute_quote_fingerprint(
        item_id=args.item_id,
        mp_id=live_quote["mp_id"],
        mp_sku_id=live_quote["mp_skuId"],
        quantity=args.quantity,
        payable_fen=args.approved_max_fen,
        receiver_city=live_quote["receiver_city"],
    )
    if args.approve_token not in (live_quote["quote_fingerprint"], expected_approved_fp):
        print(
            json.dumps(
                {
                    "status": "aborted_approval_token_mismatch",
                    "provided_token": args.approve_token,
                    "live_fingerprint": live_quote["quote_fingerprint"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    order_lines = [
        {
            "itemId": live_quote["mp_id"],
            "skuId": live_quote["mp_skuId"],
            "orderLineNo": "1",
            "quantity": str(args.quantity),
            "price": live_quote["payable_fen"],
            "currency": "CNY",
            "title": live_quote["title"],
            "orderRemark": "",
        }
    ]
    create_status, create_resp = client.create_order(
        outer_purchase_id=args.outer_purchase_id,
        purchase_amount_fen=live_quote["payable_fen"],
        order_lines=order_lines,
        receiver=address,
        warehouse_address_info=address,
        channel_order_type="PANAMA",
        support_partial_success=False,
        order_remark="",
    )
    print(
        json.dumps(
            {
                "status": "executed" if create_status == 200 else "create_failed",
                "http_status": create_status,
                "verified_quote": live_quote,
                "outer_purchase_id": args.outer_purchase_id,
                "response": create_resp,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if create_status == 200 else 1


def main() -> int:
    parser = argparse.ArgumentParser(
        description="AI Agent human-approval gate and anti-price-drift wrapper for Shanjing Ecommerce API"
    )
    parser.add_argument("--base-url", default=os.environ.get("ECOMMERCE_API_BASE_URL", DEFAULT_BASE_URL))
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_quote = sub.add_parser("quote", help="Phase 1: Read-only quote & approval fingerprint")
    p_quote.add_argument("--item-id", required=True)
    p_quote.add_argument("--sku-id", default=None)
    p_quote.add_argument("--quantity", type=int, default=1)
    p_quote.add_argument("--address-file", required=True)

    p_exec = sub.add_parser("execute", help="Phase 2: Re-verify price & create order after human approval")
    p_exec.add_argument("--item-id", required=True)
    p_exec.add_argument("--sku-id", default=None)
    p_exec.add_argument("--quantity", type=int, default=1)
    p_exec.add_argument("--address-file", required=True)
    p_exec.add_argument("--outer-purchase-id", required=True)
    p_exec.add_argument("--approved-max-fen", type=int, required=True)
    p_exec.add_argument("--approve-token", required=True)
    p_exec.add_argument("--confirm-human-approval", action="store_true")

    args = parser.parse_args()
    token = os.environ.get("ECOMMERCE_API_TOKEN", "").strip()
    if not token:
        print("Error: set ECOMMERCE_API_TOKEN in environment", file=sys.stderr)
        return 2

    with open(args.address_file, encoding="utf-8") as fh:
        address = json.load(fh)
    if "mobile_phone" not in address and "phone" not in address:
        print("Error: address JSON must include `mobile_phone`", file=sys.stderr)
        return 2

    client = EcommerceApiClient(access_token=token, base_url=args.base_url)
    if args.cmd == "quote":
        return cmd_quote(client, args, address)
    return cmd_execute(client, args, address)


if __name__ == "__main__":
    raise SystemExit(main())
