# X & LinkedIn Viral Thread, Carousel & Hook-Score Optimizer

A zero-dependency, 100% offline social hook auditor and LinkedIn PDF carousel formatter. Audit X threads and LinkedIn posts against 6 algorithm-reach and readability rules (`SOC-001` to `SOC-006`)—catching weak above-the-fold hooks, reach-throttling outbound links in main posts, 280-char overflows, hashtag spam, AI clichés, and missing CTAs.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold a high-reach demo thread
python3 app.py init-demo --out ./social_kit

# 3. Audit hook & format LinkedIn PDF carousel slides
python3 app.py audit-post --input ./social_kit/thread.json --md ./social_kit/report.md
python3 app.py format-carousel --input ./social_kit/thread.json --out ./social_kit/carousel_slides.md
```
