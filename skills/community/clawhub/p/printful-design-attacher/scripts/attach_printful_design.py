#!/usr/bin/env python3
"""
attach_printful_design.py

Attach a validated design to an EXISTING Printful sync product variant using only
the Printful REST API (https://api.printful.com). No Etsy API calls.

This is the path used on integration (Etsy/ecommerce) stores, where the listing
already exists in the shop and Printful mirrors it as a Sync Product. The
print file is attached to the synced variant with PUT /sync/variant/{id}.

Flow
  1. Auth + store context check.
  2. Resolve the target Sync Product and Sync Variant (by product id, variant id,
     external id, size or color).
  3. Register the design in the file library (POST /files) and poll until the
     file validates (status == "ok"), so dimensions and DPI are known.
  4. Prepare embroidery thread colours when the product supports embroidery.
  5. Attach the file to the variant (PUT /sync/variant/{id}) and report the
     resulting state.

Usage
  python attach_printful_design.py --product-id 501345091 --size M --color Black \
      --file-url https://example.com/design.png --price 29.99

  python attach_printful_design.py --variant-id 5680191910 \
      --file-url https://example.com/logo.png --price 32.00 \
      --technique EMBROIDERY --placement embroidery_chest_left --thread-mode detect
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

API_BASE = "https://api.printful.com"
# Cloudflare on api.printful.com bans the default Python-urllib agent with
# error 1010 (browser_signature_banned), so send a normal browser-like UA.
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
DEFAULT_TIMEOUT = 60
THREAD_COLOR_LIMIT = 6


def log(msg: str) -> None:
    print("[printful] " + msg, flush=True)


def warn(msg: str) -> None:
    print("[printful][WARN] " + msg, file=sys.stderr, flush=True)


def die(msg: str, code: int = 1) -> None:
    print("[printful][ERROR] " + msg, file=sys.stderr, flush=True)
    sys.exit(code)


def result_of(payload: Any) -> Any:
    if isinstance(payload, dict) and "result" in payload:
        return payload["result"]
    return payload


class PrintfulClient:
    """Minimal Printful REST client with rate-limit aware retries."""

    def __init__(
        self,
        token: str,
        store_id: Optional[str] = None,
        timeout: int = DEFAULT_TIMEOUT,
        max_retries: int = 5,
    ) -> None:
        if not token:
            die("PRINTFUL_API_TOKEN is not set. Export it before running.")
        self.token = token
        self.store_id = store_id
        self.timeout = timeout
        self.max_retries = max_retries
        self.rate_limit: Dict[str, str] = {}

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

    def _record(self, headers: Any) -> None:
        if headers is None:
            return
        for key in ("X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset", "Retry-After"):
            try:
                value = headers.get(key)
            except Exception:
                value = None
            if value is not None:
                self.rate_limit[key] = str(value)

    def request(
        self,
        method: str,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
        query: Optional[Dict[str, Any]] = None,
    ) -> Any:
        url = API_BASE + path
        if query:
            clean = {k: v for k, v in query.items() if v is not None}
            if clean:
                url = url + "?" + urllib.parse.urlencode(clean)
        body = json.dumps(payload).encode("utf-8") if payload is not None else None

        attempt = 0
        while attempt <= self.max_retries:
            req = urllib.request.Request(url, data=body, method=method.upper())
            for key, value in self._headers().items():
                req.add_header(key, value)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    self._record(resp.headers)
                    raw = resp.read()
                    return json.loads(raw.decode("utf-8")) if raw else {}
            except urllib.error.HTTPError as exc:
                self._record(exc.headers)
                detail = ""
                try:
                    detail = exc.read().decode("utf-8", "replace")[:900]
                except Exception:
                    pass
                if exc.code == 429 and attempt < self.max_retries:
                    attempt += 1
                    delay = 60.0
                    if exc.headers is not None:
                        try:
                            delay = float(exc.headers.get("Retry-After") or 60.0)
                        except (TypeError, ValueError):
                            delay = 60.0
                    log("rate limited (429); sleeping %.1fs" % delay)
                    time.sleep(delay)
                    continue
                if exc.code == 401:
                    die("Printful rejected the API token (401). Check PRINTFUL_API_TOKEN.")
                if exc.code == 403:
                    die("Printful denied the request (403); check the token scopes. " + detail)
                die("%s %s failed with HTTP %s: %s" % (method, path, exc.code, detail))
            except urllib.error.URLError as exc:
                if attempt < self.max_retries:
                    attempt += 1
                    time.sleep(min(30.0, 2 ** attempt))
                    continue
                die("%s %s network error: %s" % (method, path, exc))
        die("%s %s exhausted retries." % (method, path))
        return None

    def get(self, path: str, query: Optional[Dict[str, Any]] = None) -> Any:
        return self.request("GET", path, query=query)

    def post(self, path: str, payload: Optional[Dict[str, Any]] = None) -> Any:
        return self.request("POST", path, payload=payload)

    def put(self, path: str, payload: Optional[Dict[str, Any]] = None) -> Any:
        return self.request("PUT", path, payload=payload)


def check_store(client: PrintfulClient) -> Dict[str, Any]:
    if client.store_id:
        stores = result_of(client.get("/stores/" + str(client.store_id)))
        store = stores if isinstance(stores, dict) else (stores[0] if stores else {})
    else:
        stores = result_of(client.get("/stores"))
        store = stores[0] if isinstance(stores, list) and stores else {}
    if not store:
        warn("No store information returned by /stores.")
        return {"type": "unknown"}
    store_type = str(store.get("type") or "unknown").lower()
    log("store: %s (id=%s type=%s)" % (store.get("name"), store.get("id"), store_type))
    if store_type == "native":
        warn(
            "This is a native (Manual order / API) store. Use printful-product-builder to "
            "create new products; this tool attaches designs to existing products."
        )
    return store


def load_sync_product(client: PrintfulClient, product_id: str) -> Dict[str, Any]:
    body = result_of(client.get("/sync/products/" + str(product_id)))
    if not isinstance(body, dict) or not body.get("sync_product"):
        die("Sync product %s not found via GET /sync/products/%s" % (product_id, product_id))
    return body


def pick_variant(
    body: Dict[str, Any],
    variant_id: Optional[str],
    external_id: Optional[str],
    size: Optional[str],
    color: Optional[str],
) -> Dict[str, Any]:
    variants = body.get("sync_variants") or []
    if not variants:
        die("Sync product has no variants to attach a design to.")

    def matches(v: Dict[str, Any]) -> bool:
        if variant_id and str(v.get("id")) != str(variant_id):
            return False
        if external_id and str(v.get("external_id")) != str(external_id):
            return False
        if size and str(v.get("size") or "").lower() != size.strip().lower():
            return False
        if color and str(v.get("color") or "").lower() != color.strip().lower():
            return False
        return True

    found = [v for v in variants if matches(v)]
    if not found:
        die(
            "No sync variant matched product=%s variant_id=%s external_id=%s size=%s color=%s. "
            "Available: %s"
            % (
                body.get("sync_product", {}).get("id"),
                variant_id,
                external_id,
                size,
                color,
                ", ".join(
                    "%s(%s/%s)" % (v.get("id"), v.get("size"), v.get("color")) for v in variants[:20]
                ),
            )
        )
    if len(found) > 1:
        warn(
            "%s variants matched; using the first (id=%s). Narrow with --variant-id."
            % (len(found), found[0].get("id"))
        )
    return found[0]


def register_file(
    client: PrintfulClient, file_url: str, cache_bust: bool, visible: bool = True
) -> Dict[str, Any]:
    url = file_url
    if cache_bust:
        parsed = urllib.parse.urlsplit(url)
        query = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
        query.append(("_printful_ts", str(int(time.time() * 1000))))
        url = urllib.parse.urlunsplit(
            (parsed.scheme, parsed.netloc, parsed.path, urllib.parse.urlencode(query), parsed.fragment)
        )
        log("cache-busting the file URL")

    payload = {
        "type": "default",
        "url": url,
        "filename": os.path.basename(urllib.parse.urlsplit(url).path) or "design.png",
        "visible": visible,
    }
    created = result_of(client.post("/files", payload))
    if not isinstance(created, dict) or not created.get("id"):
        die("POST /files did not return a file id: " + json.dumps(created)[:400])
    file_id = created["id"]
    log("registered file id=%s status=%s" % (file_id, created.get("status")))

    deadline = time.time() + 300
    current = created
    while time.time() < deadline:
        current = result_of(client.get("/files/%s" % file_id)) or {}
        status = current.get("status")
        if status == "ok":
            log(
                "file validated: %sx%s px dpi=%s"
                % (current.get("width"), current.get("height"), current.get("dpi"))
            )
            return current
        if status == "failed":
            die("Printful could not process the design file: " + json.dumps(current)[:500])
        time.sleep(3)
    die("Timed out waiting for file %s to reach status 'ok'." % file_id)
    return current


def detect_thread_colors(client: PrintfulClient, file_url: str) -> List[str]:
    response = client.post("/files/thread-colors", {"file_url": file_url})
    colors: List[str] = []
    if isinstance(response, dict):
        raw = response.get("thread_colors")
        if raw is None:
            raw = result_of(response)
            if isinstance(raw, dict):
                raw = raw.get("thread_colors") or raw.get("colors")
        if isinstance(raw, list):
            for item in raw:
                if isinstance(item, str):
                    colors.append(item)
                elif isinstance(item, dict):
                    value = item.get("hex") or item.get("color") or item.get("value")
                    if value:
                        colors.append(str(value))
    colors = colors[:THREAD_COLOR_LIMIT]
    log("detected %s thread colour(s): %s" % (len(colors), ", ".join(colors)))
    return colors


def thread_option_id(placement: str, available_options: List[str]) -> str:
    candidates: List[str] = []
    if placement.startswith("embroidery_"):
        candidates.append("thread_colors_" + placement[len("embroidery_"):])
    candidates.append("thread_colors")
    for candidate in candidates:
        if not available_options or candidate in available_options:
            return candidate
    return candidates[0]


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Attach a design to an existing Printful sync variant.")
    p.add_argument("--product-id", default=None, help="Printful Sync Product id")
    p.add_argument("--variant-id", default=None, help="Printful Sync Variant id")
    p.add_argument("--external-id", default=None, help="Sync Variant external id")
    p.add_argument("--size", default=None, help="Variant size filter (e.g. M)")
    p.add_argument("--color", default=None, help="Variant colour filter (e.g. Black)")
    p.add_argument("--file-url", required=True, help="Publicly reachable design file URL")
    p.add_argument("--price", type=float, default=None, help="Retail price for the variant")
    p.add_argument("--sku", default=None, help="SKU for the variant")
    p.add_argument("--technique", default="DTG", choices=["DTG", "EMBROIDERY"])
    p.add_argument("--placement", default=None,
                   help="Print placement / file type (e.g. default, back, embroidery_chest_left)")
    p.add_argument("--embroidery-type", default="flat", choices=["flat", "3d", "both"])
    p.add_argument("--thread-mode", default="detect", choices=["detect", "auto", "full_color"])
    p.add_argument("--thread-colors", default="", help="Comma-separated hex thread colours")
    p.add_argument("--cache-bust", action="store_true", help="Cache-bust the file URL")
    p.add_argument("--ignore", action="store_true",
                   help="Set is_ignored=true on the variant (keeps it out of order imports)")
    p.add_argument("--dry-run", action="store_true",
                   help="Resolve, validate and print the exact PUT payload without writing")
    p.add_argument("--store-id", default=None, help="Printful store id")
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    token = os.environ.get("PRINTFUL_API_TOKEN", "").strip()
    store_id = args.store_id or os.environ.get("PRINTFUL_STORE_ID", "").strip() or None
    client = PrintfulClient(token=token, store_id=store_id)

    check_store(client)

    if not args.product_id and not args.variant_id:
        die("--product-id is required (with --variant-id, --size/--color, or --external-id).")

    if args.product_id:
        body = load_sync_product(client, args.product_id)
    else:
        body = {"sync_product": {"id": None}, "sync_variants": []}
        variants = result_of(client.get("/sync/variant/" + str(args.variant_id)))
        if isinstance(variants, dict):
            variant = variants.get("sync_variant") or variants
            body["sync_variants"] = [variant]

    variant = pick_variant(body, args.variant_id, args.external_id, args.size, args.color)
    log(
        "target variant id=%s (%s / %s) name=%s"
        % (variant.get("id"), variant.get("size"), variant.get("color"), variant.get("name"))
    )

    file_obj = register_file(client, args.file_url, args.cache_bust, visible=not args.dry_run)
    file_id = file_obj["id"]

    file_entry: Dict[str, Any] = {"type": args.placement or "default", "id": file_id}
    variant_options: List[Dict[str, Any]] = []
    file_options: List[Dict[str, Any]] = []

    if args.technique.upper() == "EMBROIDERY":
        placement = args.placement or "embroidery_chest_left"
        file_entry["type"] = placement
        variant_options.append({"id": "embroidery_type", "value": args.embroidery_type})
        if args.thread_mode == "auto":
            file_options.append({"id": "auto_thread_color", "value": True})
        elif args.thread_mode == "full_color":
            file_options.append({"id": "full_color", "value": True})
        else:
            supplied = [c.strip() for c in (args.thread_colors or "").split(",") if c.strip()]
            colors = supplied or detect_thread_colors(client, args.file_url)
            if colors:
                available = [
                    str(o.get("id"))
                    for o in (variant.get("options") or [])
                    if isinstance(o, dict) and o.get("id")
                ]
                variant_options.append(
                    {"id": thread_option_id(placement, available), "value": colors}
                )
            else:
                warn("no thread colours detected; using auto_thread_color")
                file_options.append({"id": "auto_thread_color", "value": True})

    if file_options:
        file_entry["options"] = file_options

    payload: Dict[str, Any] = {"files": [file_entry]}
    if args.price is not None:
        payload["retail_price"] = "%.2f" % args.price
    if args.sku:
        payload["sku"] = args.sku
    if variant_options:
        payload["options"] = variant_options
    if args.ignore:
        payload["is_ignored"] = True

    if args.dry_run:
        log("dry run: not writing to the store")
        print(json.dumps({
            "dry_run": True,
            "sync_product_id": body.get("sync_product", {}).get("id"),
            "sync_variant_id": variant.get("id"),
            "variant_name": variant.get("name"),
            "size": variant.get("size"),
            "color": variant.get("color"),
            "method": "PUT",
            "path": "/sync/variant/%s" % variant.get("id"),
            "payload": payload,
        }, indent=2))
        return 0

    log("attaching file id=%s to variant id=%s" % (file_id, variant.get("id")))
    response = client.put("/sync/variant/%s" % variant.get("id"), payload)
    updated = result_of(response)
    if isinstance(updated, dict) and updated.get("sync_variant"):
        updated = updated["sync_variant"]
    if not isinstance(updated, dict) or not updated.get("id"):
        die("Unexpected response from PUT /sync/variant/%s: %s" % (variant.get("id"), json.dumps(response)[:600]))
    log("variant updated: id=%s synced=%s" % (updated.get("id"), updated.get("synced")))

    print(json.dumps({
        "sync_variant_id": updated.get("id"),
        "sync_product_id": updated.get("sync_product_id"),
        "name": updated.get("name"),
        "size": updated.get("size"),
        "color": updated.get("color"),
        "retail_price": updated.get("retail_price"),
        "sku": updated.get("sku"),
        "is_ignored": updated.get("is_ignored"),
        "synced": updated.get("synced"),
        "file_id": file_id,
        "files": [
            {"type": f.get("type"), "id": f.get("id"), "filename": f.get("filename"),
             "status": f.get("status"), "width": f.get("width"), "height": f.get("height")}
            for f in (updated.get("files") or [])
            if isinstance(f, dict)
        ],
        "options": updated.get("options"),
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
