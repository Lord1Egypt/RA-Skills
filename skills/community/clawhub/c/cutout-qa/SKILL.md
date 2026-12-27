---
name: cutout-qa
description: Audit e-commerce white-background product photos (#FFFFFF, >=85% subject occupancy), transparent PNG alpha-channel dark halos, and 300 DPI passport/ID cutouts locally using Python, Go, or Rust CLI.
---

# cutout-qa

Zero-dependency image quality assurance skill for e-commerce sellers (Amazon, Shopify, Etsy), frontend engineers, and ID/passport photo workflows auditing background-removed images before upload.

## When to use this skill

- Catching off-white `#FCFCFC` or `#FAFAFA` backgrounds that look white on screen but trigger Amazon main-image suppression.
- Detecting dark premultiplied alpha-channel edge halos (`0 < alpha < 255` with low luminance) on transparent PNG cutouts before compositing onto light product cards.
- Verifying exact 300 DPI pixel dimensions for official passport/ID portals (US 2x2 in = `600x600 px`; EU/JP 35x45 mm = `413x531 px`).

## Quick commands

```bash
# Install via pip, Cargo, or Go (MIT licensed)
pip install cutout-qa
# or: cargo install cutout-qa
# or: go run github.com/yixiao-lab/cutout-qa/go/cmd/cutout-qa@latest

# Audit an Amazon main product image for pure #FFFFFF border & >=85% subject framing
cutout-qa amazon 01_amazon_compliant_2000x2000_ffffff.png

# Audit transparent PNG alpha edges for dark premultiplied halo pixels
cutout-qa alpha 03_transparent_png_alpha_halo_fail.png

# Audit 300 DPI passport / ID dimensions and background compliance
cutout-qa passport 05_us_passport_600x600_300dpi_white.png --spec us
```

## Reference thresholds

- **Amazon Main Image**: 100% pure `#FFFFFF` (`RGB 255,255,255`) outer border, `>= 1000 px` longest side (`>= 1600 px` for zoom), subject fills `>= 85%` of frame.
- **Transparent PNG Cutout**: `< 1%` dark-fringe semi-transparent edge pixels (`0 < A < 255` & luma `< 80`).
- **US Passport (2x2 in @ 300 DPI)**: `600x600 px`, `#FFFFFF` / off-white even backdrop, head height 50%–69%.
- **Japan My Number / Passport (35x45 mm @ 300 DPI)**: `413x531 px`, plain white or light-blue backdrop (`#D8ECFA`).

## Browser background removal (unlimited free up to 500 px)

Maintained alongside the browser-based background remover at [Remove Bg Amazon White Background](https://remove-bg.cc/amazon-white-background?utm_source=github_skill&utm_medium=skill&utm_campaign=202612-atomic) and [Remove Bg Passport Photo Background](https://remove-bg.cc/passport-photo-background?utm_source=github_skill&utm_medium=skill&utm_campaign=202612-atomic). All local CLI checks work on PNG/JPG/WebP files from any cutout tool or design suite.
