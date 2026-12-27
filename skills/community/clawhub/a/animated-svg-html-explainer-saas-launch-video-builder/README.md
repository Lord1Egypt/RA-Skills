# Animated SVG/HTML Explainer & SaaS Launch Video Builder

A **100% zero-dependency** AI Agent Skill (`SKILL.md`) and Python 3.10+ CLI (`app.py`) built by **Mohammad Nazir / Vexora AI** (`$0.00` operating cost, zero external CDNs).

Generate self-contained 60fps animated HTML5/SVG SaaS launch videos, embeddable animated SVG architecture diagrams, and timed Product Hunt / X / YouTube Shorts video storyboards in seconds.

## Quick Start

```bash
# 1. Run all 5 built-in verification tests
python app.py self-test

# 2. Generate a self-contained animated HTML5/SVG SaaS Launch Explainer
python app.py build-explainer \
  --product "Vexora AI" \
  --tagline "50-Role Autonomous AI Company at $0.00" \
  --features "CEO Routing|Live Code QA|Multi-Platform Launch" \
  --theme midnight \
  --cta "Try Free Today" \
  --output launch_explainer.html

# 3. Generate an embeddable animated SVG workflow diagram
python app.py build-svg \
  --title "AI Pipeline" \
  --steps "Spec|Build|Verify|Ship" \
  --theme neon \
  --output pipeline.svg

# 4. Generate a timed 30-second video storyboard JSON
python app.py generate-storyboard \
  --product "Vexora AI" \
  --tagline "Zero-Cost Autonomous AI Studio" \
  --duration 30 --json
```

## Features
- **4 Built-In Themes:** `dark`, `neon`, `midnight`, `minimal`
- **Built-In Player Controls:** Play/Pause, Restart, Scene Indicator, and 16:9 ↔ 9:16 Aspect Switcher
- **XSS-Safe Rendering:** All user strings safely escaped via `html.escape`
- **Zero External Dependencies:** Pure Python 3.10+ stdlib + inline SVG/CSS/JS

## License
MIT — Free forever (`$0.00` operating cost).
