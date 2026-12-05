#!/usr/bin/env python3
"""
audit_printful_listings.py

Read-only audit of the products and variants held in a Printful store, using only
the Printful REST API (https://api.printful.com). Nothing is created, changed
or deleted.

It reports, for every Sync Product and Sync Variant:
  - whether a print file is attached (and whether that file validated)
  - retail price, SKU and availability state
  - embroidery / thread-colour options
and flags listing risks such as a live (not ignored) product with no print file.

Usage
  python audit_printful_listings.py
  python audit_printful_listings.py --strict
  python audit_printful_listings.py --product-id 501345091 --json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

API_BASE = "https://api.printful.com"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
DEFAULT_TIMEOUT = 60
PRINT_PLACEMENT_TYPES = ("default", "back", "front", "label_inside", "label_outside")


def log(msg: str) -> None:
    print("[printful] " + msg, flush=True)


def result_of(payload: Any) -> Any:
    if isinstance(payload, dict) and "result" in payload:
        return payload["result"]
    return payload


class PrintfulClient:
    def __init__(self, token: str, store_id: Optional[str] = None, timeout: int = DEFAULT_TIMEOUT) -> None:
        if not token:
            print("[printful][ERROR] PRINTFUL_API_TOKEN is not set.", file=sys.stderr)
            sys.exit(1)
        self.token = token
        self.store_id = store_id
        self.timeout = timeout

    def _headers(self) -> Dict[str, str]:
        headers = {
            "Authorization": "Bearer " + self.token,
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        }
        if self.store_id:
            headers["X-PF-Store-Id"] = str(self.store_id)
        return headers

    def get(self, path: str, query: Optional[Dict[str, Any]] = None) -> Any:
        url = API_BASE + path
        if query:
            clean = {k: v for k, v in query.items() if v is not None}
            if clean:
                url = url + "?" + urllib.parse.urlencode(clean)
        req = urllib.request.Request(url, method="GET")
        for key, value in self._headers().items():
            req.add_header(key, value)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read()
                return json.loads(raw.decode("utf-8")) if raw else {}
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = exc.read().decode("utf-8", "replace")[:600]
            except Exception:
                pass
            if exc.code == 401:
                print("[printful][ERROR] Printful rejected the API token (401).", file=sys.stderr)
                sys.exit(1)
            if exc.code == 403:
                print("[printful][ERROR] Printful denied the request (403). " + detail, file=sys.stderr)
                sys.exit(1)
            raise RuntimeError("%s %s failed with HTTP %s: %s" % ("GET", path, exc.code, detail))
        except urllib.error.URLError as exc:
            raise RuntimeError("GET %s network error: %s" % (path, exc))


def stores_of(client: PrintfulClient) -> List[Dict[str, Any]]:
    stores = result_of(client.get("/stores"))
    return stores if isinstance(stores, list) else []


def list_products(client: PrintfulClient, limit: int = 100) -> List[Dict[str, Any]]:
    """Sync products, falling back to the native Products API when available."""
    products = result_of(client.get("/sync/products", query={"limit": limit, "status": "all"}))
    if isinstance(products, list) and products:
        return products
    try:
        native = result_of(client.get("/store/products", query={"limit": limit}))
    except RuntimeError:
        native = None
    return native if isinstance(native, list) else []


def product_detail(client: PrintfulClient, product_id: Any) -> Dict[str, Any]:
    for path in ("/sync/products/%s", "/store/products/%s"):
        try:
            body = result_of(client.get(path % product_id))
        except RuntimeError:
            continue
        if isinstance(body, dict) and body.get("sync_product"):
            return body
    return {"sync_product": {"id": product_id}, "sync_variants": []}


def print_files_of(variant: Dict[str, Any]) -> List[Dict[str, Any]]:
    out = []
    for f in variant.get("files") or []:
        if not isinstance(f, dict):
            continue
        if f.get("type") == "preview":
            continue
        out.append(
            {
                "type": f.get("type"),
                "id": f.get("id"),
                "filename": f.get("filename"),
                "status": f.get("status"),
                "width": f.get("width"),
                "height": f.get("height"),
            }
        )
    return out


def audit_variant(variant: Dict[str, Any], product_live: bool) -> List[str]:
    findings: List[str] = []
    vid = variant.get("id")
    files = print_files_of(variant)
    has_print_file = any(f.get("status") == "ok" for f in files)
    if not files:
        findings.append("variant %s has no print file attached" % vid)
    else:
        for f in files:
            if f.get("status") != "ok":
                findings.append(
                    "variant %s has file %s (%s) in status %r"
                    % (vid, f.get("id"), f.get("type"), f.get("status"))
                )
    price = variant.get("retail_price")
    if price in (None, "", "0", "0.00", 0, 0.0):
        findings.append("variant %s has no retail price" % vid)
    if not variant.get("sku"):
        findings.append("variant %s has no SKU" % vid)
    if product_live and not has_print_file:
        findings.append("variant %s is live but has no validated print file" % vid)
    return findings


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Read-only audit of Printful store listings.")
    p.add_argument("--product-id", default=None, help="Audit only this Sync Product id")
    p.add_argument("--limit", type=int, default=100, help="Max products to list")
    p.add_argument("--store-id", default=None, help="Printful store id")
    p.add_argument("--json", action="store_true", help="Emit JSON only")
    p.add_argument("--strict", action="store_true", help="Exit non-zero when findings exist")
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    token = os.environ.get("PRINTFUL_API_TOKEN", "").strip()
    store_id = args.store_id or os.environ.get("PRINTFUL_STORE_ID", "").strip() or None
    client = PrintfulClient(token=token, store_id=store_id)

    stores = stores_of(client)
    for store in stores:
        log(
            "store: %s (id=%s type=%s)"
            % (store.get("name"), store.get("id"), store.get("type"))
        )

    if args.product_id:
        products = [{"id": args.product_id}]
    else:
        products = list_products(client, args.limit)
    if not products:
        log("no sync products found in this store")

    report: List[Dict[str, Any]] = []
    all_findings: List[str] = []
    for product in products:
        detail = product_detail(client, product.get("id"))
        sync_product = detail.get("sync_product") or {}
        variants = detail.get("sync_variants") or []
        live = not sync_product.get("is_ignored")
        findings: List[str] = []
        for variant in variants:
            findings.extend(audit_variant(variant, live))
        all_findings.extend(findings)
        report.append({
            "id": sync_product.get("id"),
            "name": sync_product.get("name"),
            "external_id": sync_product.get("external_id"),
            "is_ignored": sync_product.get("is_ignored"),
            "live": live,
            "variant_count": len(variants),
            "synced": sync_product.get("synced"),
            "variants": [
                {
                    "id": v.get("id"),
                    "name": v.get("name"),
                    "size": v.get("size"),
                    "color": v.get("color"),
                    "retail_price": v.get("retail_price"),
                    "sku": v.get("sku"),
                    "is_ignored": v.get("is_ignored"),
                    "synced": v.get("synced"),
                    "files": print_files_of(v),
                    "options": v.get("options"),
                }
                for v in variants
            ],
            "findings": findings,
        })

    if args.json:
        print(json.dumps({
            "stores": stores,
            "products": report,
            "finding_count": len(all_findings),
        }, indent=2))
    else:
        for entry in report:
            print("")
            print("== product %s (%s) live=%s variants=%s"
                  % (entry["id"], entry["name"], entry["live"], entry["variant_count"]))
            for variant in entry["variants"]:
                files = ", ".join(
                    "%s:%s(%s)" % (f.get("type"), f.get("id"), f.get("status"))
                    for f in variant["files"]
                ) or "NO PRINT FILE"
                print("   - variant %s %s/%s price=%s sku=%s files=[%s]"
                      % (variant["id"], variant["size"], variant["color"],
                         variant["retail_price"], variant["sku"], files))
            for finding in entry["findings"]:
                print("   ! " + finding)
        print("")
        print("findings: %d" % len(all_findings))

    return 1 if (args.strict and all_findings) else 0


if __name__ == "__main__":
    sys.exit(main())
