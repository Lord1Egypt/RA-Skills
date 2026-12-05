#!/usr/bin/env python3
"""
build_printful_product.py

Stage a complete, multi-variant Printful product from a design file using ONLY the
Printful REST API (https://api.printful.com). No Etsy API calls.

Techniques: DTG and EMBROIDERY.

Flow
  1. Auth + store context check (POST /store/products requires a native store).
  2. Catalog + printfile validation -> exact variant_ids for sizes/colors,
     supported techniques, per-placement print area dimensions and DPI.
  3. File library registration + validation (poll until status == "ok"),
     plus embroidery thread-colour preparation.
  4. Stage the product with POST /store/products (is_ignored=true -> safe draft).
  5. Optional mockup generation (POST /mockup-generator/create-task/{id}),
     with local download before the 72h URL expiry.
  6. Rate limiting: honours X-RateLimit-Limit / -Remaining / -Reset and Retry-After.

Usage
  python build_printful_product.py --product-id 71 --technique DTG \
      --file-url https://example.com/design.png --name "My Design" \
      --price 24.99 --sizes S,M,L --colors Black,White --mockups

  python build_printful_product.py --product-id 71 --technique EMBROIDERY \
      --file-url https://example.com/logo.png --name "Logo Cap" --price 32.00 \
      --sizes OS --colors Black --embroidery-type flat --thread-mode detect \
      --placement embroidery_chest_left
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

API_BASE = "https://api.printful.com"

# Cloudflare on api.printful.com rejects the default Python-urllib agent with
# error 1010 (browser_signature_banned), so send a normal browser-like UA.
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

DEFAULT_TIMEOUT = 60
MAX_VARIANTS_PER_PRODUCT = 100
MOCKUP_MIN_WAIT_SECONDS = 10
MOCKUP_URL_TTL_HOURS = 72
THREAD_COLOR_LIMIT = 6
DEFAULT_PLACEMENT = "default"


# --------------------------------------------------------------------------
# Logging helpers
# --------------------------------------------------------------------------

def log(msg: str) -> None:
    print("[printful] " + msg, flush=True)


def warn(msg: str) -> None:
    print("[printful][WARN] " + msg, file=sys.stderr, flush=True)


def die(msg: str, code: int = 1) -> "None":
    print("[printful][ERROR] " + msg, file=sys.stderr, flush=True)
    sys.exit(code)


def result_of(payload: Any) -> Any:
    """Printful wraps most payloads in {"result": ...}; some put fields at top level."""
    if isinstance(payload, dict) and "result" in payload:
        return payload["result"]
    return payload


# --------------------------------------------------------------------------
# HTTP client with rate-limit handling
# --------------------------------------------------------------------------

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

    # -- internals --------------------------------------------------------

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

    def _record_rate_limit(self, headers: Any) -> None:
        if headers is None:
            return
        for key in ("X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset", "Retry-After"):
            try:
                value = headers.get(key)
            except Exception:
                value = None
            if value is not None:
                self.rate_limit[key] = str(value)

    def _sleep_for_retry(self, attempt: int, headers: Any) -> None:
        retry_after = None
        remaining = None
        reset = None
        if headers is not None:
            retry_after = headers.get("Retry-After")
            remaining = headers.get("X-RateLimit-Remaining")
            reset = headers.get("X-RateLimit-Reset")
        delay: Optional[float] = None
        if retry_after is not None:
            try:
                delay = float(retry_after)
            except (TypeError, ValueError):
                delay = None
        if delay is None and remaining is not None:
            try:
                if int(remaining) <= 0:
                    delay = float(reset) if reset is not None else 60.0
            except (TypeError, ValueError):
                delay = None
        if delay is None:
            delay = min(60.0, 2 ** attempt) + random.uniform(0, 1.5)
        log(
            "rate limited (429); sleeping %.1fs (limit=%s remaining=%s reset=%s retry-after=%s)"
            % (
                delay,
                self.rate_limit.get("X-RateLimit-Limit", "?"),
                self.rate_limit.get("X-RateLimit-Remaining", "?"),
                self.rate_limit.get("X-RateLimit-Reset", "?"),
                self.rate_limit.get("Retry-After", "?"),
            )
        )
        time.sleep(delay)

    # -- public API -------------------------------------------------------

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
                    self._record_rate_limit(resp.headers)
                    raw = resp.read()
                    if not raw:
                        return {}
                    return json.loads(raw.decode("utf-8"))
            except urllib.error.HTTPError as exc:
                self._record_rate_limit(exc.headers)
                detail = ""
                try:
                    detail = exc.read().decode("utf-8", "replace")[:900]
                except Exception:
                    pass
                if exc.code == 429 and attempt < self.max_retries:
                    attempt += 1
                    self._sleep_for_retry(attempt, exc.headers)
                    continue
                if exc.code == 401:
                    die("Printful rejected the API token (401). Check PRINTFUL_API_TOKEN.")
                if exc.code == 403:
                    die(
                        "Printful denied the request (403). The token likely lacks the "
                        "required scope (sync_products / file_library). Detail: " + detail
                    )
                if exc.code == 410:
                    die("Endpoint " + path + " has been removed by Printful. Detail: " + detail)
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


# --------------------------------------------------------------------------
# Step 1 - store context
# --------------------------------------------------------------------------

def check_store(client: PrintfulClient) -> Dict[str, Any]:
    """Resolve the target store and warn when it is not a native (API) store."""
    if client.store_id:
        stores = result_of(client.get("/stores/" + str(client.store_id)))
        store = stores if isinstance(stores, dict) else (stores[0] if stores else {})
    else:
        stores = result_of(client.get("/stores"))
        store = stores[0] if isinstance(stores, list) and stores else {}

    if not store:
        warn("No store information returned by /stores; continuing without a store check.")
        return {"type": "unknown"}

    store_type = str(store.get("type") or "unknown").lower()
    name = store.get("name") or store.get("id")
    log("store: %s (id=%s type=%s)" % (name, store.get("id"), store_type))

    if store_type != "native":
        warn(
            "Store '%s' has type '%s', not 'native'. POST /store/products only works for "
            "native (Manual order / API) stores; staging against an Etsy/ecommerce "
            "integration store will fail with HTTP 400." % (name, store_type)
        )
    return store


# --------------------------------------------------------------------------
# Step 2 - catalog + printfile validation
# --------------------------------------------------------------------------

def load_catalog(client: PrintfulClient, product_id: int) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """GET /products/{id} -> (product, variants). The API nests them under result."""
    payload = client.get("/products/%s" % product_id)
    body = result_of(payload)
    if not isinstance(body, dict):
        die("Unexpected /products/%s response." % product_id)
    product = body.get("product") or {}
    variants = body.get("variants") or []
    if not product and not variants:
        die("Product %s not found in the Printful catalog." % product_id)

    techniques = product.get("techniques") or []
    log(
        "catalog: %s (id=%s brand=%s techniques=%s variants=%s)"
        % (
            product.get("title"),
            product.get("id"),
            product.get("brand"),
            ",".join([str(t.get("key")) for t in techniques if isinstance(t, dict)]) or "?",
            len(variants),
        )
    )
    return product, variants


def product_technique_keys(product: Dict[str, Any]) -> List[str]:
    keys = []
    for entry in product.get("techniques") or []:
        if isinstance(entry, dict) and entry.get("key"):
            keys.append(str(entry["key"]).upper())
        elif isinstance(entry, str):
            keys.append(entry.upper())
    return keys


def load_printfiles(client: PrintfulClient, product_id: int, technique: str) -> Dict[str, Any]:
    """GET /mockup-generator/printfiles/{id}?technique=X"""
    payload = result_of(
        client.get("/mockup-generator/printfiles/%s" % product_id, query={"technique": technique})
    )
    if not isinstance(payload, dict):
        payload = {}
    placements = payload.get("available_placements") or {}
    printfiles = payload.get("printfiles") or []
    log(
        "printfiles(%s): %s placement(s), %s printfile definition(s)"
        % (technique, len(placements), len(printfiles))
    )
    return payload


def printfile_by_id(printfiles: Dict[str, Any]) -> Dict[int, Dict[str, Any]]:
    out: Dict[int, Dict[str, Any]] = {}
    for entry in printfiles.get("printfiles") or []:
        try:
            out[int(entry.get("printfile_id"))] = entry
        except (TypeError, ValueError):
            continue
    return out


def placements_for_variants(printfiles: Dict[str, Any]) -> Dict[int, Dict[str, int]]:
    """variant_id -> {placement: printfile_id}"""
    out: Dict[int, Dict[str, int]] = {}
    for entry in printfiles.get("variant_printfiles") or []:
        try:
            vid = int(entry.get("variant_id"))
        except (TypeError, ValueError):
            continue
        mapping: Dict[str, int] = {}
        for placement, pf_id in (entry.get("placements") or {}).items():
            try:
                mapping[str(placement)] = int(pf_id)
            except (TypeError, ValueError):
                continue
        out[vid] = mapping
    return out


def build_variant_index(
    variants: List[Dict[str, Any]],
    printfiles: Dict[str, Any],
    technique: str,
    sizes: List[str],
    colors: List[str],
) -> List[Dict[str, Any]]:
    """Map requested sizes/colors to exact catalog variant_ids."""
    pf_by_id = printfile_by_id(printfiles)
    variant_placements = placements_for_variants(printfiles)

    wanted_sizes = {s.strip().lower() for s in sizes if s and s.strip()}
    wanted_colors = {c.strip().lower() for c in colors if c and c.strip()}

    matched: List[Dict[str, Any]] = []
    missing_sizes: List[str] = []
    missing_colors: List[str] = []
    seen_sizes = set()
    seen_colors = set()

    for variant in variants:
        vid = variant.get("id")
        size = str(variant.get("size") or "").strip()
        color = str(variant.get("color") or "").strip()
        if wanted_sizes and size.lower() not in wanted_sizes:
            continue
        if wanted_colors and color.lower() not in wanted_colors:
            continue
        seen_sizes.add(size.lower())
        seen_colors.add(color.lower())

        placement_map = variant_placements.get(int(vid), {}) if vid is not None else {}
        entry = {
            "variant_id": vid,
            "size": size,
            "color": color,
            "sku": variant.get("sku"),
            "product_id": variant.get("product_id"),
            "placements": placement_map,
            "print_area": None,
        }
        if placement_map:
            areas = []
            for pf_id in sorted(set(placement_map.values())):
                pf = pf_by_id.get(pf_id)
                if pf and pf.get("width") and pf.get("height"):
                    areas.append(
                        {
                            "printfile_id": pf_id,
                            "width": pf.get("width"),
                            "height": pf.get("height"),
                            "dpi": pf.get("dpi"),
                            "fill_mode": pf.get("fill_mode"),
                        }
                    )
            if areas:
                entry["print_area"] = areas
        matched.append(entry)

    for s in sizes:
        if s and s.strip().lower() not in seen_sizes:
            missing_sizes.append(s)
    for c in colors:
        if c and c.strip().lower() not in seen_colors:
            missing_colors.append(c)

    if missing_sizes:
        warn("no catalog variant for size(s): " + ", ".join(missing_sizes))
    if missing_colors:
        warn("no catalog variant for color(s): " + ", ".join(missing_colors))
    if not matched:
        die(
            "No catalog variant matched sizes=%s colors=%s for technique %s. "
            "Nothing was staged." % (sizes, colors, technique)
        )
    log("resolved %s catalog variant(s) for technique %s" % (len(matched), technique))
    return matched


def describe_print_requirements(
    product: Dict[str, Any], printfiles: Dict[str, Any], technique: str
) -> Dict[str, Any]:
    """Placements, print areas and DPI for the requested technique."""
    placements = printfiles.get("available_placements") or {}
    pf_by_id = printfile_by_id(printfiles)
    variant_placements = placements_for_variants(printfiles)

    used_pf_ids = set()
    for mapping in variant_placements.values():
        used_pf_ids.update(mapping.values())

    summary: Dict[str, Any] = {"technique": technique, "placements": {}, "printfiles": []}
    for placement, label in placements.items():
        pf_id = None
        for mapping in variant_placements.values():
            if placement in mapping:
                pf_id = mapping[placement]
                break
        pf = pf_by_id.get(pf_id) if pf_id is not None else None
        summary["placements"][placement] = {
            "label": label,
            "printfile_id": pf_id,
            "width": pf.get("width") if pf else None,
            "height": pf.get("height") if pf else None,
            "dpi": pf.get("dpi") if pf else None,
            "fill_mode": pf.get("fill_mode") if pf else None,
        }
    for pf_id in sorted(used_pf_ids):
        pf = pf_by_id.get(pf_id)
        if pf:
            summary["printfiles"].append(
                {
                    "printfile_id": pf_id,
                    "width": pf.get("width"),
                    "height": pf.get("height"),
                    "dpi": pf.get("dpi"),
                }
            )
    return summary


# --------------------------------------------------------------------------
# Step 3 - file library + embroidery thread colours
# --------------------------------------------------------------------------

def register_file(
    client: PrintfulClient, file_url: str, cache_bust: bool, visible: bool = True
) -> Dict[str, Any]:
    """POST /files then poll GET /files/{id} until the file validates."""
    url = file_url
    if cache_bust:
        parsed = urllib.parse.urlsplit(url)
        query = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
        query.append(("_printful_ts", str(int(time.time() * 1000))))
        url = urllib.parse.urlunsplit(
            (parsed.scheme, parsed.netloc, parsed.path, urllib.parse.urlencode(query), parsed.fragment)
        )
        log("cache-busting the file URL (the file at a reused URL may have changed)")

    payload = {
        "type": "default",
        "url": url,
        "filename": os.path.basename(urllib.parse.urlsplit(url).path) or "design.png",
        "visible": visible,
    }
    response = client.post("/files", payload)
    created = result_of(response)
    if not isinstance(created, dict) or not created.get("id"):
        die("POST /files did not return a file id: " + json.dumps(response)[:500])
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
            die(
                "Printful could not process the design file (status=failed): "
                + json.dumps(current)[:500]
            )
        time.sleep(3)
    die("Timed out waiting for file %s to reach status 'ok'." % file_id)
    return current


def detect_thread_colors(client: PrintfulClient, file_url: str) -> List[str]:
    """POST /files/thread-colors -> up to 6 hex colours (returned at top level)."""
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


def thread_option_id(placement: str, product: Dict[str, Any]) -> str:
    """Map a placement to its thread-colour option id, e.g. embroidery_chest_left
    -> thread_colors_chest_left; front/default -> thread_colors."""
    available = {
        str(opt.get("id"))
        for opt in (product.get("options") or [])
        if isinstance(opt, dict) and opt.get("id")
    }
    candidates: List[str] = []
    if placement.startswith("embroidery_"):
        candidates.append("thread_colors_" + placement[len("embroidery_"):])
    candidates.append("thread_colors")
    for candidate in candidates:
        if not available or candidate in available:
            return candidate
    return candidates[0]


def embroidery_options(
    client: PrintfulClient,
    product: Dict[str, Any],
    file_url: str,
    placement: str,
    thread_mode: str,
    embroidery_type: str,
    thread_colors: Optional[List[str]],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Return (variant_options, file_options) for an embroidery variant."""
    variant_options: List[Dict[str, Any]] = []
    file_options: List[Dict[str, Any]] = []

    if embroidery_type:
        variant_options.append({"id": "embroidery_type", "value": embroidery_type})

    if thread_mode == "auto":
        file_options.append({"id": "auto_thread_color", "value": True})
    elif thread_mode == "full_color":
        file_options.append({"id": "full_color", "value": True})
    else:
        colors = list(thread_colors or [])
        if not colors:
            colors = detect_thread_colors(client, file_url)
        if not colors:
            warn(
                "no thread colours detected; falling back to auto_thread_color so the "
                "embroidery file still validates"
            )
            file_options.append({"id": "auto_thread_color", "value": True})
        else:
            variant_options.append(
                {"id": thread_option_id(placement, product), "value": colors}
            )
    return variant_options, file_options


# --------------------------------------------------------------------------
# Step 4 - stage the product
# --------------------------------------------------------------------------

def stage_product(
    client: PrintfulClient,
    name: str,
    matched: List[Dict[str, Any]],
    file_id: int,
    price: float,
    sku: Optional[str],
    variant_options: List[Dict[str, Any]],
    file_options: List[Dict[str, Any]],
    file_type: str,
    thumbnail: Optional[str],
    publish: bool,
    external_id: Optional[str],
) -> Dict[str, Any]:
    if len(matched) > MAX_VARIANTS_PER_PRODUCT:
        die(
            "Refusing to stage %s variants in one request; Printful allows %s per product."
            % (len(matched), MAX_VARIANTS_PER_PRODUCT)
        )

    sync_variants: List[Dict[str, Any]] = []
    for entry in matched:
        file_entry: Dict[str, Any] = {"type": file_type, "id": file_id}
        if file_options:
            file_entry["options"] = list(file_options)
        variant: Dict[str, Any] = {
            "variant_id": entry["variant_id"],
            "retail_price": "%.2f" % price,
            "is_ignored": not publish,
            "files": [file_entry],
        }
        if sku:
            variant["sku"] = sku
        elif entry.get("sku"):
            variant["sku"] = entry["sku"]
        if variant_options:
            variant["options"] = list(variant_options)
        sync_variants.append(variant)

    sync_product: Dict[str, Any] = {"name": name, "is_ignored": not publish}
    if thumbnail:
        sync_product["thumbnail"] = thumbnail
    if external_id:
        sync_product["external_id"] = external_id

    payload = {"sync_product": sync_product, "sync_variants": sync_variants}
    log(
        "staging product '%s' with %s variant(s) (is_ignored=%s)"
        % (name, len(sync_variants), not publish)
    )
    response = client.post("/store/products", payload)
    created = result_of(response)
    if not isinstance(created, dict) or not created.get("id"):
        die("Unexpected response from POST /store/products: " + json.dumps(response)[:700])
    log("staged product id=%s variants=%s" % (created.get("id"), created.get("variants")))
    return created


# --------------------------------------------------------------------------
# Step 5 - mockups
# --------------------------------------------------------------------------

def mockup_positions(
    matched: List[Dict[str, Any]],
    printfiles: Dict[str, Any],
    placement: str,
    image_width: Optional[int],
    image_height: Optional[int],
) -> List[Dict[str, Any]]:
    """Build the position block Printful expects for the mockup request."""
    pf_by_id = printfile_by_id(printfiles)
    positions: List[Dict[str, Any]] = []
    for entry in matched:
        pf_id = (entry.get("placements") or {}).get(placement)
        if pf_id is None:
            continue
        pf = pf_by_id.get(pf_id)
        if not pf:
            continue
        area_w = int(pf.get("width") or 0)
        area_h = int(pf.get("height") or 0)
        if not area_w or not area_h:
            continue
        if image_width and image_height:
            scale = min(area_w / float(image_width), area_h / float(image_height))
            width = max(1, int(image_width * scale))
            height = max(1, int(image_height * scale))
        else:
            # No image dimensions known yet: use the whole print area.
            width = area_w
            height = area_h
        positions.append(
            {
                "area_width": area_w,
                "area_height": area_h,
                "width": width,
                "height": height,
                "top": (area_h - height) // 2,
                "left": (area_w - width) // 2,
            }
        )
        break
    return positions


def create_mockups(
    client: PrintfulClient,
    product_id: int,
    matched: List[Dict[str, Any]],
    printfiles: Dict[str, Any],
    technique: str,
    placement: str,
    file_url: str,
    image_width: Optional[int],
    image_height: Optional[int],
    out_dir: str,
) -> List[str]:
    variant_ids = [int(m["variant_id"]) for m in matched if m.get("variant_id") is not None]
    if not variant_ids:
        warn("no variant ids available for mockup generation; skipping")
        return []

    positions = mockup_positions(matched, printfiles, placement, image_width, image_height)
    if not positions:
        warn(
            "no printfile mapping for placement '%s'; skipping mockups" % placement
        )
        return []

    payload = {
        "variant_ids": variant_ids[:100],
        "format": "jpg",
        "files": [
            {
                "placement": placement,
                "image_url": file_url,
                "position": positions[0],
            }
        ],
    }
    task = result_of(client.post("/mockup-generator/create-task/%s" % product_id, payload))
    task_key = task.get("task_key") if isinstance(task, dict) else None
    if not task_key:
        warn("mockup task was not created: " + json.dumps(task)[:400])
        return []
    log("mockup task created: %s" % task_key)

    log("waiting %ss before the first result poll" % MOCKUP_MIN_WAIT_SECONDS)
    time.sleep(MOCKUP_MIN_WAIT_SECONDS)

    images: List[str] = []
    deadline = time.time() + 600
    while time.time() < deadline:
        status = result_of(client.get("/mockup-generator/task", query={"task_key": task_key}))
        status = status if isinstance(status, dict) else {}
        if status.get("status") == "failed":
            warn("mockup task failed: " + json.dumps(status)[:400])
            return []
        mockups = status.get("mockups") or []
        if mockups:
            for item in mockups:
                src = item.get("mockup_url") if isinstance(item, dict) else None
                if not src:
                    continue
                local = download_image(src, out_dir)
                if local:
                    images.append(local)
            break
        time.sleep(5)
    else:
        warn("mockup task did not finish in time")

    log(
        "downloaded %s mockup image(s) locally (Printful URLs expire after ~%sh)"
        % (len(images), MOCKUP_URL_TTL_HOURS)
    )
    return images


def download_image(url: str, out_dir: str) -> Optional[str]:
    os.makedirs(out_dir, exist_ok=True)
    name = urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1] or "mockup.jpg"
    dest = os.path.join(out_dir, name)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = resp.read()
        with open(dest, "wb") as handle:
            handle.write(data)
        return dest
    except Exception as exc:
        warn("failed to download mockup %s: %s" % (url, exc))
        return None


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Stage a Printful product from a design file.")
    p.add_argument("--product-id", type=int, default=None, help="Printful catalog product id")
    p.add_argument("--technique", default="DTG", choices=["DTG", "EMBROIDERY"])
    p.add_argument("--file-url", default=None, help="Publicly reachable design file URL")
    p.add_argument("--name", default=None, help="Product name")
    p.add_argument("--price", type=float, default=None, help="Retail price")
    p.add_argument("--sizes", default="", help="Comma-separated sizes (e.g. S,M,L)")
    p.add_argument("--colors", default="", help="Comma-separated colors (e.g. Black,White)")
    p.add_argument("--sku", default=None, help="SKU for all variants")
    p.add_argument("--thumbnail", default=None, help="Optional thumbnail image URL")
    p.add_argument("--external-id", default=None, help="Optional external id for the product")
    p.add_argument("--store-id", default=None, help="Printful store id (overrides PRINTFUL_STORE_ID)")
    p.add_argument("--cache-bust", action="store_true",
                   help="Append a cache-busting query parameter to the file URL")
    p.add_argument("--mockups", action="store_true", help="Generate and download mockups")
    p.add_argument("--mockup-out", default="./printful-mockups",
                   help="Directory for downloaded mockup images")
    p.add_argument("--placement", default=None,
                   help="Placement to use (e.g. default, back, embroidery_chest_left)")
    p.add_argument("--embroidery-type", default="flat", choices=["flat", "3d", "both"])
    p.add_argument("--thread-mode", default="detect", choices=["detect", "auto", "full_color"],
                   help="detect = map detected hex colours; auto = auto_thread_color; "
                        "full_color = unlimited colour embroidery")
    p.add_argument("--thread-colors", default="",
                   help="Comma-separated hex thread colours to use instead of detection")
    p.add_argument("--publish", action="store_true",
                   help="Stage as live (is_ignored=false). Default keeps it staged.")
    p.add_argument("--resolve-only", action="store_true",
                   help="Resolve catalog variants and print requirements only")
    p.add_argument("--mockups-only", action="store_true",
                   help="Generate and download mockups for the resolved variants without "
                        "staging a product (mockups do not require a product)")
    p.add_argument("--inspect", default=None,
                   help="Print a summary of an existing Printful product id and exit")
    p.add_argument("--allow-non-native-store", action="store_true",
                   help="Attempt staging even when the store is not a native (API) store")
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)

    token = os.environ.get("PRINTFUL_API_TOKEN", "").strip()
    store_id = args.store_id or os.environ.get("PRINTFUL_STORE_ID", "").strip() or None
    client = PrintfulClient(token=token, store_id=store_id)

    store = check_store(client)

    if args.inspect:
        body = result_of(client.get("/store/products/%s" % args.inspect))
        if not isinstance(body, dict) or not body.get("sync_product"):
            body = result_of(client.get("/sync/products/%s" % args.inspect)) or {}
        sync_product = body.get("sync_product") or {}
        variants = body.get("sync_variants") or []
        print(json.dumps({
            "product_id": sync_product.get("id"),
            "name": sync_product.get("name"),
            "is_ignored": sync_product.get("is_ignored"),
            "variant_count": len(variants),
            "variants": [
                {
                    "id": v.get("id"),
                    "variant_id": v.get("variant_id"),
                    "sku": v.get("sku"),
                    "retail_price": v.get("retail_price"),
                    "files": [
                        {"type": f.get("type"), "id": f.get("id")}
                        for f in (v.get("files") or [])
                        if isinstance(f, dict)
                    ],
                    "options": v.get("options"),
                }
                for v in variants
            ],
        }, indent=2))
        return 0

    if not args.product_id:
        die("--product-id is required unless --inspect is used.")

    product, variants = load_catalog(client, args.product_id)
    technique_keys = product_technique_keys(product)
    if technique_keys and args.technique.upper() not in technique_keys:
        warn(
            "product %s does not advertise technique %s (available: %s)"
            % (args.product_id, args.technique, ", ".join(technique_keys))
        )

    printfiles = load_printfiles(client, args.product_id, args.technique)
    requirements = describe_print_requirements(product, printfiles, args.technique)
    if requirements.get("printfiles"):
        log(
            "print area(s): "
            + "; ".join(
                "%sx%s px @ %s dpi" % (pf["width"], pf["height"], pf["dpi"])
                for pf in requirements["printfiles"]
            )
        )

    sizes = [s for s in (args.sizes or "").split(",") if s.strip()]
    colors = [c for c in (args.colors or "").split(",") if c.strip()]
    matched = build_variant_index(variants, printfiles, args.technique, sizes, colors)

    if args.resolve_only and not args.mockups_only:
        print(json.dumps({
            "product_id": product.get("id"),
            "title": product.get("title"),
            "brand": product.get("brand"),
            "technique": args.technique,
            "techniques": technique_keys,
            "placements": requirements.get("placements"),
            "printfiles": requirements.get("printfiles"),
            "variants": matched,
        }, indent=2))
        return 0

    file_obj: Dict[str, Any] = {}
    file_id: Optional[int] = None

    if args.mockups_only:
        if not args.file_url:
            die("--file-url is required with --mockups-only.")
    else:
        for value, flag in (
            (args.file_url, "--file-url"),
            (args.name, "--name"),
            (args.price, "--price"),
        ):
            if value is None:
                die("%s is required unless --resolve-only or --inspect is used." % flag)

        store_type = str(store.get("type") or "unknown").lower()
        if store_type != "native" and not args.allow_non_native_store:
            die(
                "Refusing to stage against store '%s' (type '%s'): POST /store/products only "
                "supports native (Manual order / API) stores. Create or select a native store, "
                "or pass --allow-non-native-store to attempt it anyway."
                % (store.get("name"), store_type)
            )

        file_obj = register_file(client, args.file_url, args.cache_bust)
        file_id = file_obj["id"]

    variant_options: List[Dict[str, Any]] = []
    file_options: List[Dict[str, Any]] = []
    file_type = DEFAULT_PLACEMENT

    placement_names = requirements.get("placements") or {}

    if args.technique.upper() == "EMBROIDERY":
        available = [p for p in placement_names if p.startswith("embroidery_")]
        placement = args.placement or (available[0] if available else None)
        if not placement:
            die("no embroidery placement available for product %s" % args.product_id)
        file_type = placement
        if not args.mockups_only:
            supplied = [c.strip() for c in (args.thread_colors or "").split(",") if c.strip()]
            variant_options, file_options = embroidery_options(
                client,
                product,
                args.file_url,
                placement,
                args.thread_mode,
                args.embroidery_type,
                supplied,
            )
            log(
                "embroidery placement=%s variant_options=%s file_options=%s"
                % (placement, json.dumps(variant_options), json.dumps(file_options))
            )
    elif args.placement:
        file_type = args.placement

    # The mockup placement is the printfile placement name ("front", "back",
    # "embroidery_chest_left"), which differs from the sync-file type
    # ("default", "back", "embroidery_chest_left").
    mockup_placement = args.placement
    if not mockup_placement:
        if args.technique.upper() == "EMBROIDERY":
            mockup_placement = file_type
        elif "front" in placement_names:
            mockup_placement = "front"
        else:
            mockup_placement = next(iter(placement_names), None)
    if not mockup_placement:
        die("no mockup placement available for product %s" % args.product_id)

    staged: Dict[str, Any] = {}
    if not args.mockups_only:
        staged = stage_product(
            client,
            args.name,
            matched,
            file_id,
            args.price,
            args.sku,
            variant_options,
            file_options,
            file_type,
            args.thumbnail,
            args.publish,
            args.external_id,
        )

    summary = {
        "product_id": staged.get("id"),
        "name": args.name,
        "technique": args.technique,
        "file_id": file_id,
        "variant_count": len(matched),
        "variants": [
            {
                "variant_id": m["variant_id"],
                "size": m["size"],
                "color": m["color"],
                "sku": m.get("sku"),
            }
            for m in matched
        ],
        "variant_options": variant_options,
        "file_options": file_options,
        "file_type": file_type,
        "is_ignored": not args.publish,
        "mockups": [],
    }

    if args.mockups:
        if args.mockups_only:
            summary["mockups"] = create_mockups(
                client,
                args.product_id,
                matched,
                printfiles,
                args.technique,
                mockup_placement,
                args.file_url,
                None,
                None,
                args.mockup_out,
            )
        elif staged.get("id"):
            width = file_obj.get("width") or 2000
            height = file_obj.get("height") or 2000
            summary["mockups"] = create_mockups(
                client,
                staged["id"],
                matched,
                printfiles,
                args.technique,
                mockup_placement,
                args.file_url,
                int(width),
                int(height),
                args.mockup_out,
            )

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
