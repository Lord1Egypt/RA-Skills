#!/usr/bin/env python3
"""ERP Idempotent Taobao Purchase Order Workflow (Zero-Dependency Python 3).

Demonstrates the production-safe ERP ordering pipeline for Shanjing Ecommerce API
(https://ecommerce-api.shanjing-inc.com):

  1. product/get      -> Resolve orderable mp_id / mp_skuId, status, and MOQ
  2. order/render     -> Zero-side-effect dry-run pricing (with ISP timeout retry)
  3. Approval Check   -> Enforce caller-side budget ceiling (--max-amount-fen)
  4. Pre-Create Check -> Query existing orders by deterministic outer_purchase_id
  5. order/create     -> Idempotent purchase order creation (requires --execute)
  6. Reconciliation   -> On timeout/network error, query by the SAME outer_purchase_id
                         before deciding whether to retry (never mint a duplicate key)

Default mode is DRY-RUN (read-only). Pass --execute to submit a real order.

Usage:
  export ECOMMERCE_API_TOKEN="<your_token>"
  python3 examples/erp_idempotent_order.py \
      --item-id 955611004382 \
      --quantity 1 \
      --outer-purchase-id PO202612160001 \
      --max-amount-fen 15000 \
      --address-file address.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

# Import the zero-dependency client from ../scripts/client.py
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from client import DEFAULT_BASE_URL, EcommerceApiClient  # noqa: E402


ALNUM_RE = re.compile(r"^[A-Za-z0-9]+$")


def _is_transient_isp_timeout(status: int, body: Any) -> bool:
    """Detect transient upstream ISP ServiceTimeout responses."""
    if status in (502, 503, 504):
        return True
    if isinstance(body, dict):
        code = str(body.get("code") or "")
        err_type = str(body.get("type") or "")
        msg = str(body.get("message") or body.get("msg") or "")
        if "ServiceTimeout" in code or (err_type == "ISP" and "timeout" in msg.lower()):
            return True
    return False


def call_with_backoff(
    fn: Callable[[], Tuple[int, Any]],
    *,
    max_attempts: int = 3,
    base_delay_sec: float = 1.0,
) -> Tuple[int, Any]:
    """Run a read-only or idempotent API call with bounded exponential backoff."""
    last_status = 0
    last_body: Any = None
    for attempt in range(1, max_attempts + 1):
        try:
            status, body = fn()
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_status, last_body = 0, {"network_error": str(exc)}
            if attempt < max_attempts:
                time.sleep(base_delay_sec * (2 ** (attempt - 1)))
                continue
            return last_status, last_body

        last_status, last_body = status, body
        if not _is_transient_isp_timeout(status, body) or attempt == max_attempts:
            return status, body
        time.sleep(base_delay_sec * (2 ** (attempt - 1)))
    return last_status, last_body


def select_sku(product_data: Dict[str, Any], sku_id: Optional[str]) -> Dict[str, Any]:
    """Select matching SKU entry and verify it carries mp_skuId."""
    sku_list = product_data.get("sku_list") or []
    if not sku_list:
        raise RuntimeError("product/get returned an empty sku_list")
    if sku_id is not None:
        for sku in sku_list:
            if str(sku.get("sku_id")) == str(sku_id) or str(sku.get("mp_skuId")) == str(sku_id):
                return sku
        raise RuntimeError(f"Requested SKU {sku_id} not found in product/get sku_list")
    for sku in sku_list:
        if sku.get("mp_skuId") and int(sku.get("quantity", 0)) > 0:
            return sku
    return sku_list[0]


def find_existing_order(
    client: EcommerceApiClient, outer_purchase_id: str
) -> Optional[Dict[str, Any]]:
    """Query gateway to check whether outer_purchase_id already exists."""
    status, body = call_with_backoff(
        lambda: client.query_orders(outer_purchase_id=outer_purchase_id)
    )
    if status != 200 or not isinstance(body, dict):
        return None
    data = body.get("data") or {}
    orders = data.get("purchase_orders") or []
    for order in orders:
        if str(order.get("outer_purchase_id")) == outer_purchase_id:
            return order
    return None


def reconcile_after_uncertain_create(
    client: EcommerceApiClient,
    outer_purchase_id: str,
    *,
    polls: int = 3,
    interval_sec: float = 2.0,
) -> Optional[Dict[str, Any]]:
    """Reconcile an uncertain order/create response using the SAME outer_purchase_id."""
    for idx in range(polls):
        existing = find_existing_order(client, outer_purchase_id)
        if existing is not None:
            return existing
        if idx < polls - 1:
            time.sleep(interval_sec * (idx + 1))
    return None


def run_workflow(args: argparse.Namespace) -> int:
    if not ALNUM_RE.match(args.outer_purchase_id):
        print(
            "Error: --outer-purchase-id must be alphanumeric only (e.g. PO202612160001)",
            file=sys.stderr,
        )
        return 2

    token = os.environ.get("ECOMMERCE_API_TOKEN", "").strip()
    if not token:
        print("Error: set ECOMMERCE_API_TOKEN in environment", file=sys.stderr)
        return 2

    with open(args.address_file, encoding="utf-8") as fh:
        address = json.load(fh)
    if "mobile_phone" not in address and "phone" not in address:
        print(
            "Error: address JSON must include `mobile_phone` (not camelCase `mobilePhone`)",
            file=sys.stderr,
        )
        return 2

    client = EcommerceApiClient(access_token=token, base_url=args.base_url)

    # Step 1: Resolve orderable mp_id & mp_skuId
    status, prod_resp = call_with_backoff(lambda: client.get_product(args.item_id))
    if status != 200 or not isinstance(prod_resp, dict) or not prod_resp.get("data"):
        print(json.dumps({"step": "product/get", "http_status": status, "response": prod_resp}, ensure_ascii=False, indent=2))
        return 1

    product_data = prod_resp["data"]
    mp_id = int(product_data["mp_id"])
    begin_amount = int(product_data.get("begin_amount") or 0) or 1
    if args.quantity < begin_amount:
        print(f"Error: quantity {args.quantity} is below MOQ begin_amount={begin_amount}", file=sys.stderr)
        return 1

    sku = select_sku(product_data, args.sku_id)
    mp_sku_id = int(sku["mp_skuId"])
    title = str(product_data.get("title") or f"Taobao Item {args.item_id}")[:120]

    # Step 2: Zero-side-effect order/render dry-run
    render_items = [{"itemId": mp_id, "skuId": mp_sku_id, "quantity": str(args.quantity)}]
    status, render_resp = call_with_backoff(
        lambda: client.render_order(
            items=render_items,
            receiver_address=address,
            warehouse_address=address,
            need_supplychain_service=False,
        )
    )
    if status != 200 or not isinstance(render_resp, dict):
        print(json.dumps({"step": "order/render", "http_status": status, "response": render_resp}, ensure_ascii=False, indent=2))
        return 1

    result = render_resp.get("result") or {}
    render_data = result.get("data") or {}
    unavailable = render_data.get("unavailable_sku_list") or []
    if not result.get("success") or unavailable:
        print(
            json.dumps(
                {
                    "step": "order/render",
                    "status": "blocked_unavailable",
                    "unavailable_sku_list": unavailable,
                    "response": render_resp,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    payable_fen = int((render_data.get("total_real_pay_price") or {}).get("amount", 0))
    if payable_fen <= 0:
        print("Error: render returned invalid total_real_pay_price.amount", file=sys.stderr)
        return 1

    # Step 3: Caller-side budget / ERP approval gate
    if payable_fen > args.max_amount_fen:
        print(
            json.dumps(
                {
                    "step": "approval_gate",
                    "status": "rejected_over_budget",
                    "payable_fen": payable_fen,
                    "max_amount_fen": args.max_amount_fen,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    # Step 4: Pre-create idempotency lookup
    existing = find_existing_order(client, args.outer_purchase_id)
    if existing is not None:
        print(
            json.dumps(
                {
                    "step": "idempotency_precheck",
                    "status": "already_exists_skipped_create",
                    "outer_purchase_id": args.outer_purchase_id,
                    "order": existing,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    summary = {
        "mode": "execute" if args.execute else "dry_run",
        "outer_purchase_id": args.outer_purchase_id,
        "item_id": args.item_id,
        "mp_id": mp_id,
        "mp_skuId": mp_sku_id,
        "quantity": args.quantity,
        "payable_fen": payable_fen,
        "payable_cny": round(payable_fen / 100.0, 2),
        "max_amount_fen": args.max_amount_fen,
    }

    if not args.execute:
        summary["next_action"] = "Dry-run passed. Re-run with --execute after ERP approval to create the order."
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    # Step 5: Idempotent order/create (production write)
    order_lines = [
        {
            "itemId": mp_id,
            "skuId": mp_sku_id,
            "orderLineNo": "1",
            "quantity": str(args.quantity),
            "price": payable_fen,
            "currency": "CNY",
            "title": title,
            "orderRemark": args.order_remark[:50],
        }
    ]
    try:
        create_status, create_resp = client.create_order(
            outer_purchase_id=args.outer_purchase_id,
            purchase_amount_fen=payable_fen,
            order_lines=order_lines,
            receiver=address,
            warehouse_address_info=address,
            channel_order_type=args.channel_order_type,
            support_partial_success=False,
            order_remark=args.order_remark[:50],
        )
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        # Step 6: Network error / timeout -> reconcile with SAME outer_purchase_id
        reconciled = reconcile_after_uncertain_create(client, args.outer_purchase_id)
        print(
            json.dumps(
                {
                    "step": "timeout_reconciliation",
                    "network_error": str(exc),
                    "outer_purchase_id": args.outer_purchase_id,
                    "reconciled_order": reconciled,
                    "guidance": (
                        "Order landed upstream; do NOT create a new outer_purchase_id."
                        if reconciled
                        else "Order not found after polling; safe to retry using the SAME outer_purchase_id."
                    ),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0 if reconciled else 1

    if _is_transient_isp_timeout(create_status, create_resp):
        reconciled = reconcile_after_uncertain_create(client, args.outer_purchase_id)
        print(
            json.dumps(
                {
                    "step": "isp_timeout_reconciliation",
                    "http_status": create_status,
                    "create_response": create_resp,
                    "reconciled_order": reconciled,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0 if reconciled else 1

    # Post-create authoritative reconciliation (orders/query confirms final purchase_amount)
    confirmed = find_existing_order(client, args.outer_purchase_id)
    print(
        json.dumps(
            {
                "step": "order/create",
                "http_status": create_status,
                "summary": summary,
                "create_response": create_resp,
                "confirmed_order": confirmed,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if create_status == 200 else 1


def main() -> int:
    parser = argparse.ArgumentParser(
        description="ERP idempotent Taobao purchase order workflow (dry-run by default)"
    )
    parser.add_argument("--base-url", default=os.environ.get("ECOMMERCE_API_BASE_URL", DEFAULT_BASE_URL))
    parser.add_argument("--item-id", required=True, help="Taobao/Tmall numeric item_id")
    parser.add_argument("--sku-id", default=None, help="Optional Taobao sku_id or mp_skuId")
    parser.add_argument("--quantity", type=int, default=1, help="Order quantity (must satisfy begin_amount)")
    parser.add_argument("--outer-purchase-id", required=True, help="Alphanumeric idempotency key from ERP")
    parser.add_argument("--max-amount-fen", type=int, required=True, help="Approved budget ceiling in CNY fen")
    parser.add_argument("--address-file", required=True, help="Path to receiver/warehouse JSON address file")
    parser.add_argument("--channel-order-type", default="PANAMA", choices=["PANAMA", "PANAMA_DG"])
    parser.add_argument("--order-remark", default="", help="Optional order remark (max 50 chars)")
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Actually call POST /rest/taobao/purchase/order/create (default is dry-run only)",
    )
    return run_workflow(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
