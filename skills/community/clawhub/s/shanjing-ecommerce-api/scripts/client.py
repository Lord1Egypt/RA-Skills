#!/usr/bin/env python3
"""Minimal zero-dependency Python 3 client for Shanjing Ecommerce API.

Reads the Bearer token from `ECOMMERCE_API_TOKEN` (never pass secrets via CLI
arguments). Sets a Cloudflare-safe User-Agent and serializes POST address
payloads as JSON strings to match verified production gateway behavior.

Read-only CLI examples:
  export ECOMMERCE_API_TOKEN="<your_token>"
  python3 scripts/client.py search --keyword "帽子" --page-size 5
  python3 scripts/client.py item-get --item-id 955611004382
  python3 scripts/client.py product-get --item-id 955611004382
  python3 scripts/client.py render --mp-id 4096614344995294 --mp-sku-id 30347697123806 --qty 1 --address-file addr.json
  python3 scripts/client.py query --outer-purchase-id PO20261126000001
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_BASE_URL = "https://ecommerce-api.shanjing-inc.com"
DEFAULT_USER_AGENT = "shanjing-ecommerce-api-client/1.0 (curl-compatible)"


class EcommerceApiClient:
    """Caller-side client for https://ecommerce-api.shanjing-inc.com."""

    def __init__(
        self,
        access_token: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: int = 30,
        user_agent: str = DEFAULT_USER_AGENT,
    ) -> None:
        if not access_token:
            raise ValueError("access_token is required (set ECOMMERCE_API_TOKEN)")
        self.access_token = access_token.strip()
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.user_agent = user_agent

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        with_auth: bool = True,
    ) -> Tuple[int, Any]:
        url = f"{self.base_url}{path}"
        if params:
            clean = {k: v for k, v in params.items() if v is not None}
            if clean:
                url = f"{url}?{urllib.parse.urlencode(clean, doseq=True)}"

        headers = {
            "Accept": "application/json",
            "User-Agent": self.user_agent,
        }
        if with_auth:
            headers["Authorization"] = f"Bearer {self.access_token}"

        data: Optional[bytes] = None
        if json_body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(json_body, ensure_ascii=False).encode("utf-8")

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                return resp.status, self._parse_json(raw)
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            return exc.code, self._parse_json(raw)

    @staticmethod
    def _parse_json(raw: str) -> Any:
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw

    # --- Read-only product & order methods ---

    def search_items(
        self,
        keyword: str,
        page_no: int = 1,
        page_size: int = 10,
        sort: Optional[str] = None,
    ) -> Tuple[int, Any]:
        return self._request(
            "GET",
            "/rest/taobao/traffic/item/search",
            params={
                "keyword": keyword,
                "page_no": page_no,
                "page_size": page_size,
                "sort": sort,
            },
        )

    def get_item(self, item_id: str, item_resource: str = "taobao") -> Tuple[int, Any]:
        return self._request(
            "GET",
            "/rest/taobao/traffic/item/get",
            params={"item_resource": item_resource, "item_id": str(item_id)},
        )

    def get_product(
        self, item_id: str, item_source_market: Optional[str] = None
    ) -> Tuple[int, Any]:
        return self._request(
            "GET",
            "/rest/taobao/product/get",
            params={
                "item_id": str(item_id),
                "item_source_market": item_source_market,
            },
        )

    def render_order(
        self,
        items: List[Dict[str, Any]],
        receiver_address: Dict[str, Any],
        warehouse_address: Optional[Dict[str, Any]] = None,
        need_supplychain_service: bool = False,
    ) -> Tuple[int, Any]:
        """Read-only order render.

        Uses verified snake_case top-level keys (including `render_item_List`)
        and encodes address dicts as JSON strings.
        """
        payload: Dict[str, Any] = {
            "need_supplychain_service": need_supplychain_service,
            "render_item_List": json.dumps(items, ensure_ascii=False),
            "receiver_address": json.dumps(receiver_address, ensure_ascii=False),
        }
        if warehouse_address is not None:
            payload["warehouse_address"] = json.dumps(
                warehouse_address, ensure_ascii=False
            )
        return self._request(
            "POST", "/rest/taobao/purchase/order/render", json_body=payload
        )

    def query_orders(
        self,
        outer_purchase_id: Optional[str] = None,
        status: Optional[str] = None,
        page_no: Optional[int] = None,
        page_size: Optional[int] = None,
    ) -> Tuple[int, Any]:
        return self._request(
            "GET",
            "/rest/taobao/purchase/orders/query",
            params={
                "outer_purchase_id": outer_purchase_id,
                "status": status,
                "page_no": page_no,
                "page_size": page_size,
            },
        )

    # --- Write methods (PRODUCTION ONLY — no sandbox!) ---

    def create_order(
        self,
        outer_purchase_id: str,
        purchase_amount_fen: int,
        order_lines: List[Dict[str, Any]],
        receiver: Dict[str, Any],
        warehouse_address_info: Optional[Dict[str, Any]] = None,
        channel_order_type: str = "PANAMA",
        support_partial_success: bool = False,
        order_remark: str = "",
    ) -> Tuple[int, Any]:
        """Create a REAL production purchase order.

        Omits `need_supply_chain_service` per verified contract and serializes
        `order_line_list`, `receiver`, and `warehouse_address_info` as JSON strings.
        """
        payload: Dict[str, Any] = {
            "outer_purchase_id": outer_purchase_id,
            "purchase_amount": int(purchase_amount_fen),
            "order_line_list": json.dumps(order_lines, ensure_ascii=False),
            "receiver": json.dumps(receiver, ensure_ascii=False),
            "channel_order_type": channel_order_type,
            "support_partial_success": support_partial_success,
            "order_remark": order_remark,
        }
        if warehouse_address_info is not None:
            payload["warehouse_address_info"] = json.dumps(
                warehouse_address_info, ensure_ascii=False
            )
        return self._request(
            "POST", "/rest/taobao/purchase/order/create", json_body=payload
        )

    def cancel_order(
        self,
        purchase_id: str,
        cancel_reason: str,
        sub_purchase_order_ids: Optional[List[str]] = None,
        cancel_remark: str = "",
    ) -> Tuple[int, Any]:
        payload: Dict[str, Any] = {
            "purchase_id": str(purchase_id),
            "cancel_reason": cancel_reason,
            "cancel_remark": cancel_remark,
        }
        if sub_purchase_order_ids:
            payload["sub_purchase_orderId_list"] = [
                str(x) for x in sub_purchase_order_ids
            ]
        return self._request(
            "POST", "/rest/taobao/purchase/order/asyn/cancel", json_body=payload
        )

    def refresh_token(self, refresh_token: str) -> Tuple[int, Any]:
        return self._request(
            "POST",
            "/auth/token/refresh",
            json_body={"refresh_token": refresh_token},
            with_auth=False,
        )


def _main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only CLI wrapper for Shanjing Ecommerce API"
    )
    parser.add_argument(
        "--base-url", default=os.environ.get("ECOMMERCE_API_BASE_URL", DEFAULT_BASE_URL)
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="Keyword search (read-only)")
    p_search.add_argument("--keyword", required=True)
    p_search.add_argument("--page-no", type=int, default=1)
    p_search.add_argument("--page-size", type=int, default=5)
    p_search.add_argument("--sort", default=None)

    p_item = sub.add_parser("item-get", help="Item detail (read-only)")
    p_item.add_argument("--item-id", required=True)

    p_prod = sub.add_parser("product-get", help="Match mp_id/mp_skuId (read-only)")
    p_prod.add_argument("--item-id", required=True)

    p_render = sub.add_parser("render", help="Order render dry-run (read-only)")
    p_render.add_argument("--mp-id", type=int, required=True)
    p_render.add_argument("--mp-sku-id", type=int, required=True)
    p_render.add_argument("--qty", default="1")
    p_render.add_argument("--address-file", required=True, help="JSON address file")

    p_query = sub.add_parser("query", help="Query orders (read-only)")
    p_query.add_argument("--outer-purchase-id", required=True)

    args = parser.parse_args()
    token = os.environ.get("ECOMMERCE_API_TOKEN", "").strip()
    if not token:
        print("Error: set ECOMMERCE_API_TOKEN in environment", file=sys.stderr)
        return 2

    client = EcommerceApiClient(access_token=token, base_url=args.base_url)
    if args.cmd == "search":
        status, body = client.search_items(
            args.keyword, args.page_no, args.page_size, args.sort
        )
    elif args.cmd == "item-get":
        status, body = client.get_item(args.item_id)
    elif args.cmd == "product-get":
        status, body = client.get_product(args.item_id)
    elif args.cmd == "render":
        with open(args.address_file, encoding="utf-8") as fh:
            addr = json.load(fh)
        status, body = client.render_order(
            items=[{"itemId": args.mp_id, "skuId": args.mp_sku_id, "quantity": str(args.qty)}],
            receiver_address=addr,
            warehouse_address=addr,
            need_supplychain_service=False,
        )
    elif args.cmd == "query":
        status, body = client.query_orders(outer_purchase_id=args.outer_purchase_id)
    else:
        return 2

    print(json.dumps({"http_status": status, "response": body}, ensure_ascii=False, indent=2))
    return 0 if status == 200 else 1


if __name__ == "__main__":
    raise SystemExit(_main())
