#!/usr/bin/env python3
"""
EMP-16: E-Commerce Listing, SEO & Ad Creative Generator CLI (app.py)
-------------------------------------------------------------------
Zero-dependency Python 3 CLI tool adhering to $0.00 zero-cost policy.
Provides:
  1. Amazon character-limit-validated Title (<=200 chars) & 5 Benefit Bullets
  2. Shopify-compatible CSV export row
  3. Valid Schema.org Product JSON-LD snippet
  4. SEO Listing Readiness Score (0-100) with detailed rubric breakdown
  5. Built-in multi-product self-test suite (run with no arguments)
"""

import argparse
import csv
import html
import json
import os
import re
import sys
from pathlib import Path

# --- Core Business Logic Functions ---

def clean_text(text: str) -> str:
    """Sanitize and normalize input text."""
    if not text:
        return ""
    return html.escape(str(text).strip())

def generate_amazon_listing(product_data: dict) -> dict:
    """
    Generate Amazon A9 compliant title (<=200 chars) and 5 benefit-driven bullets.
    """
    brand = product_data.get("brand", "VexoraBrand")
    name = product_data.get("name", "Product")
    material = product_data.get("material", "Premium Material")
    usps = product_data.get("usps", ["High Quality", "Durable", "Easy to Use"])
    
    # Ensure we have at least 3 USPs, pad if necessary
    while len(usps) < 3:
        usps.append("Satisfaction Guaranteed")

    # Construct Amazon A9 Title: Brand + Name + Material + Top USP (Strict <= 200 chars)
    raw_title = f"{brand} {name} - {material} with {usps[0]} | Designed for Maximum Performance"
    if len(raw_title) > 200:
        raw_title = raw_title[:197] + "..."

    # 5 Bullet Points with capitalized anchor phrases
    bullets = [
        f"PREMIUM {material.upper()}: Engineered with top-tier components for exceptional durability and daily reliability.",
        f"TOP BENEFIT - {usps[0].upper()}: Directly solves user friction by delivering unmatched efficiency and seamless integration.",
        f"ADVANCED FEATURE - {usps[1].upper()}: Crafted specifically to outperform standard market alternatives without compromising quality.",
        f"VERSATILE & USER-FRIENDLY: {usps[2]} ensuring effortless setup and operation for all skill levels.",
        f"RISK-FREE PROMISE: Backed by rigorous quality checks and dedicated customer support for complete peace of mind."
    ]

    return {
        "platform": "Amazon",
        "title": raw_title,
        "title_length": len(raw_title),
        "title_valid": len(raw_title) <= 200,
        "bullets": bullets,
        "bullet_count": len(bullets)
    }

def generate_shopify_row(product_data: dict) -> dict:
    """
    Generate Shopify-compatible product fields and CSV row structure.
    """
    name_str = product_data.get("name", "product")
    handle = re.sub(r'[^a-z0-9]+', '-', str(name_str).lower()).strip('-')
    title = product_data.get("name", "Product")
    description = f"<p>{clean_text(product_data.get('description', 'High performance product.'))}</p><ul>"
    for usp in product_data.get("usps", []):
        description += f"<li>{clean_text(usp)}</li>"
    description += "</ul>"
    
    vendor = product_data.get("brand", "VexoraStore")
    price = str(product_data.get("price", "29.99"))
    sku = product_data.get("sku", f"VEX-{abs(hash(handle)) % 100000:05d}")

    shopify_record = {
        "Handle": handle,
        "Title": title,
        "Body (HTML)": description,
        "Vendor": vendor,
        "Product Type": product_data.get("category", "General"),
        "Tags": ", ".join(product_data.get("tags", ["ecommerce", "vexora"])),
        "Published": "true",
        "Variant SKU": sku,
        "Variant Inventory Qty": "100",
        "Variant Price": price,
        "Variant Requires Shipping": "true",
        "Variant Taxable": "true"
    }
    return shopify_record

def generate_json_ld(product_data: dict) -> dict:
    """
    Construct valid Schema.org Product JSON-LD snippet.
    """
    name = product_data.get("name", "Product")
    description = product_data.get("description", "High quality e-commerce product.")
    brand = product_data.get("brand", "Vexora")
    price = str(product_data.get("price", "29.99"))
    sku = product_data.get("sku", "SKU-001")
    
    schema = {
        "@context": "https://schema.org/",
        "@type": "Product",
        "name": name,
        "image": [
            product_data.get("image_url", "https://example.com/photos/1x1/photo.jpg")
        ],
        "description": description,
        "sku": sku,
        "brand": {
            "@type": "Brand",
            "name": brand
        },
        "offers": {
            "@type": "Offer",
            "url": product_data.get("url", "https://example.com/product"),
            "priceCurrency": "USD",
            "price": price,
            "availability": "https://schema.org/InStock",
            "itemCondition": "https://schema.org/NewCondition"
        }
    }
    return schema

def calculate_seo_score(product_data: dict) -> dict:
    """
    Calculate an SEO Listing Readiness Score (0-100) based on completeness and keyword density.
    Rubric:
      - Title Length & Presence: 25 pts
      - USPs / Bullet points: 25 pts
      - Description Depth: 25 pts
      - Pricing & Metadata (SKU/Brand): 25 pts
    """
    score = 0
    breakdown = {}

    # 1. Title Length & Presence (Max 25 pts)
    title = product_data.get("name", "")
    if len(title) >= 10:
        score += 25
        breakdown["title"] = "Passed (Adequate length)"
    else:
        score += 10
        breakdown["title"] = "Warning (Title too short)"

    # 2. USPs / Bullet points (Max 25 pts)
    usps = product_data.get("usps", [])
    if len(usps) >= 3:
        score += 25
        breakdown["usps"] = "Passed (3+ unique selling points provided)"
    elif len(usps) > 0:
        score += 15
        breakdown["usps"] = "Partial (Fewer than 3 USPs)"
    else:
        breakdown["usps"] = "Failed (No USPs provided)"

    # 3. Description Depth (Max 25 pts)
    desc = product_data.get("description", "")
    if len(desc) >= 50:
        score += 25
        breakdown["description"] = "Passed (Comprehensive description)"
    elif len(desc) > 0:
        score += 15
        breakdown["description"] = "Partial (Description under 50 characters)"
    else:
        breakdown["description"] = "Failed (Missing description)"

    # 4. Pricing & Metadata (Max 25 pts)
    meta_score = 0
    if product_data.get("price"):
        meta_score += 10
    if product_data.get("sku"):
        meta_score += 8
    if product_data.get("brand"):
        meta_score += 7
    
    score += meta_score
    breakdown["metadata"] = f"Score {meta_score}/25 (Price, SKU, Brand check)"

    return {
        "seo_score": score,
        "max_score": 100,
        "breakdown": breakdown,
        "grade": "A" if score >= 85 else ("B" if score >= 70 else "C")
    }

# --- Built-in Self-Test Suite ---

def run_self_tests() -> bool:
    """
    Execute robust multi-product self-tests verifying all generator outputs.
    Returns True if all assertions pass successfully.
    """
    print("Running Vexora AI CLI Self-Test Suite...")
    
    test_products = [
        {
            "brand": "VexoraTech",
            "name": "Quantum Ergonomic Chair",
            "material": "Aerospace Mesh",
            "description": "Ergonomic office chair designed for prolonged software engineering sessions.",
            "usps": ["Lumbar Support", "Breathable Mesh", "Zero Gravity Tilt"],
            "price": "249.99",
            "sku": "VEX-CHAIR-01",
            "category": "Office Furniture",
            "tags": ["chair", "ergonomic", "office"]
        },
        {
            "brand": "VexoraGear",
            "name": "Mechanical Keyboard",
            "material": "Anodized Aluminum",
            "description": "Hot-swappable custom mechanical keyboard with RGB backlighting.",
            "usps": ["Hot-Swappable Switches", "CNC Aluminum Chassis"],
            "price": "129.99",
            "sku": "VEX-KB-02",
            "category": "Electronics"
        }
    ]

    for idx, prod in enumerate(test_products, 1):
        print(f"\n--- Testing Product {idx}: {prod['name']} ---")
        
        # Test Amazon Listing
        amazon = generate_amazon_listing(prod)
        assert amazon["title_valid"], f"Amazon title exceeds 200 chars for product {idx}"
        assert amazon["bullet_count"] == 5, f"Expected exactly 5 bullets, got {amazon['bullet_count']}"
        print(f" [PASS] Amazon Listing: Title length {amazon['title_length']} chars, 5 bullets generated.")

        # Test Shopify Row
        shopify = generate_shopify_row(prod)
        assert "Handle" in shopify and shopify["Handle"] != "", "Shopify handle missing"
        assert "Body (HTML)" in shopify, "Shopify HTML body missing"
        print(f" [PASS] Shopify Row: Handle '{shopify['Handle']}' generated with price ${shopify['Variant Price']}.")

        # Test JSON-LD Schema
        json_ld = generate_json_ld(prod)
        assert json_ld["@type"] == "Product", "JSON-LD @type must be Product"
        assert json_ld["brand"]["name"] == prod["brand"], "JSON-LD brand mismatch"
        print(f" [PASS] JSON-LD Schema: Valid Schema.org Product markup constructed.")

        # Test SEO Score
        seo = calculate_seo_score(prod)
        assert 0 <= seo["seo_score"] <= 100, "SEO score out of bounds"
        print(f" [PASS] SEO Readiness Score: {seo['seo_score']}/100 (Grade {seo['grade']}).")

    print("\nAll Self-Tests Passed Successfully!")
    return True

# --- CLI Entrypoint ---

def main():
    parser = argparse.ArgumentParser(
        description="Vexora AI E-Commerce Listing, SEO & Shopify Generator CLI"
    )
    parser.add_argument(
        "--input", "-i",
        type=str,
        help="Path to input JSON file containing product data."
    )
    parser.add_argument(
        "--output-dir", "-o",
        type=str,
        default="./outputs",
        help="Directory to save generated outputs (JSON and Shopify CSV)."
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Run built-in multi-product self-test suite."
    )

    args = parser.parse_args()

    if args.test or len(sys.argv) == 1:
        success = run_self_tests()
        sys.exit(0 if success else 1)

    if not args.input:
        parser.print_help()
        sys.exit(1)

    input_path = Path(args.input)
    if not input_path.is_file():
        print(f"Error: Input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    try:
        with open(input_path, "r", encoding="utf-8") as f:
            product_data = json.load(f)
    except Exception as e:
        print(f"Error reading JSON input: {e}", file=sys.stderr)
        sys.exit(1)

    # Generate all artifacts
    amazon_res = generate_amazon_listing(product_data)
    shopify_res = generate_shopify_row(product_data)
    json_ld_res = generate_json_ld(product_data)
    seo_res = calculate_seo_score(product_data)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Save combined report JSON
    report = {
        "amazon_listing": amazon_res,
        "shopify_row": shopify_res,
        "json_ld_schema": json_ld_res,
        "seo_readiness": seo_res
    }
    
    report_path = output_dir / "listing_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    # Save Shopify CSV row
    csv_path = output_dir / "shopify_product.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=shopify_res.keys())
        writer.writeheader()
        writer.writerow(shopify_res)

    print(f"Successfully generated e-commerce assets in '{output_dir}/'")
    print(f" - Listing Report: {report_path}")
    print(f" - Shopify CSV:    {csv_path}")
    print(f" - SEO Score:      {seo_res['seo_score']}/100 (Grade {seo_res['grade']})")

if __name__ == "__main__":
    main()
