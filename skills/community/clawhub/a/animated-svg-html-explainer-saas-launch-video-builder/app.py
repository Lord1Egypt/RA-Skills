#!/usr/bin/env python3
"""
Animated SVG/HTML Explainer & SaaS Launch Video Builder
Author: Mohammad Nazir / Vexora AI
License: MIT / Zero-Cost Standard Library Implementation
Python 3.10+ compatible with zero external dependencies.
"""

import argparse
import json
import os
import sys
import tempfile
import html
from typing import List, Dict, Any, Optional

# --- THEME STYLING CONFIGURATIONS ---
THEMES: Dict[str, Dict[str, str]] = {
    "dark": {
        "bg": "#0b0f19",
        "card_bg": "#111827",
        "text": "#f3f4f6",
        "muted": "#9ca3af",
        "primary": "#3b82f6",
        "secondary": "#8b5cf6",
        "accent": "#10b981",
        "border": "#1f2937",
        "glow": "rgba(59, 130, 246, 0.4)"
    },
    "neon": {
        "bg": "#050505",
        "card_bg": "#0f0f12",
        "text": "#00ffcc",
        "muted": "#a78bfa",
        "primary": "#ff007f",
        "secondary": "#00ffff",
        "accent": "#39ff14",
        "border": "#27272a",
        "glow": "rgba(255, 0, 127, 0.6)"
    },
    "midnight": {
        "bg": "#020617",
        "card_bg": "#090d16",
        "text": "#e2e8f0",
        "muted": "#64748b",
        "primary": "#6366f1",
        "secondary": "#ec4899",
        "accent": "#14b8a6",
        "border": "#1e293b",
        "glow": "rgba(99, 102, 241, 0.5)"
    },
    "minimal": {
        "bg": "#ffffff",
        "card_bg": "#f8fafc",
        "text": "#0f172a",
        "muted": "#475569",
        "primary": "#0284c7",
        "secondary": "#7c3aed",
        "accent": "#059669",
        "border": "#e2e8f0",
        "glow": "rgba(2, 132, 199, 0.25)"
    }
}

def parse_features(features_arg: str) -> List[str]:
    """Parse pipe-separated or comma-separated features."""
    if "|" in features_arg:
        return [f.strip() for f in features_arg.split("|") if f.strip()]
    elif "," in features_arg:
        return [f.strip() for f in features_arg.split(",") if f.strip()]
    return [features_arg.strip()]

def _fmt_ts(sec: int) -> str:
    return f"{sec // 60}:{sec % 60:02d}"


def generate_storyboard_data(product: str, tagline: str, duration: int = 30) -> List[Dict[str, Any]]:
    """Generate structured 4-scene SaaS launch video storyboard data scaled to duration."""
    safe_prod = html.escape(product)
    safe_tag = html.escape(tagline)
    total = max(12, int(duration))
    d1 = max(3, round(total * 0.27))
    d2 = max(4, round(total * 0.33))
    d3 = max(3, round(total * 0.27))
    d4 = max(2, total - (d1 + d2 + d3))
    t0, t1, t2, t3, t4 = 0, d1, d1 + d2, d1 + d2 + d3, total
    return [
        {
            "scene": 1,
            "name": "The Hook",
            "timestamp": f"{_fmt_ts(t0)} - {_fmt_ts(t1)}",
            "duration_sec": d1,
            "visual_cue": "Bold kinetic typography fading in with glowing node pulse.",
            "on_screen_copy": f"Stop struggling with legacy workflows. Meet {safe_prod}.",
            "voiceover": f"Are you tired of slow, complicated processes holding your team back? Discover {safe_prod}—the next-generation platform designed for speed."
        },
        {
            "scene": 2,
            "name": "Animated Workflow SVG",
            "timestamp": f"{_fmt_ts(t1)} - {_fmt_ts(t2)}",
            "duration_sec": d2,
            "visual_cue": "Connected node architecture with streaming dash-flow glowing connectors.",
            "on_screen_copy": "Automated Pipelines • Instant Sync • Real-time Intelligence",
            "voiceover": "Our automated engine seamlessly connects your data sources, executes intelligent transformations, and delivers instantaneous results without manual overhead."
        },
        {
            "scene": 3,
            "name": "Feature Proof",
            "timestamp": f"{_fmt_ts(t2)} - {_fmt_ts(t3)}",
            "duration_sec": d3,
            "visual_cue": "Polished interactive feature cards highlighting speed and efficiency metrics.",
            "on_screen_copy": f"Zero CDNs • 60fps Animation • {safe_tag}",
            "voiceover": "Built for maximum efficiency with zero external dependencies, providing lightning-fast performance across all modern browsers and devices."
        },
        {
            "scene": 4,
            "name": "CTA Finale",
            "timestamp": f"{_fmt_ts(t3)} - {_fmt_ts(t4)}",
            "duration_sec": d4,
            "visual_cue": "High-contrast action button and clear typography urging immediate signup.",
            "on_screen_copy": f"Get Started Today with {safe_prod}",
            "voiceover": f"Transform your workflow today. Visit our repository and deploy {safe_prod} instantly at zero cost."
        }
    ]

def build_svg_diagram(title: str, steps: List[str], theme_name: str = "dark") -> str:
    """Generate a standalone animated SVG vector workflow diagram."""
    t = THEMES.get(theme_name, THEMES["dark"])
    safe_title = html.escape(title)
    
    num_steps = len(steps)
    node_width = 160
    node_height = 80
    spacing = 40
    total_width = max(600, num_steps * (node_width + spacing) + spacing)
    total_height = 280
    
    nodes_svg = []
    connectors_svg = []
    
    for i, step in enumerate(steps):
        x = spacing + i * (node_width + spacing)
        y = 100
        safe_step = html.escape(step)
        
        # Node box
        nodes_svg.append(f"""
        <g class="node" transform="translate({x}, {y})">
            <rect width="{node_width}" height="{node_height}" rx="12" fill="{t['card_bg']}" stroke="{t['border']}" stroke-width="2"/>
            <circle cx="{node_width/2}" cy="-15" r="16" fill="{t['primary']}" />
            <text x="{node_width/2}" y="-11" fill="#ffffff" font-family="system-ui, sans-serif" font-size="12" font-weight="bold" text-anchor="middle">{i+1}</text>
            <text x="{node_width/2}" y="35" fill="{t['text']}" font-family="system-ui, sans-serif" font-size="13" font-weight="600" text-anchor="middle">{safe_step}</text>
            <text x="{node_width/2}" y="55" fill="{t['muted']}" font-family="system-ui, sans-serif" font-size="10" text-anchor="middle">Operational</text>
        </g>
        """)
        
        # Connector line to next node
        if i < num_steps - 1:
            next_x = x + node_width
            conn_y = y + node_height / 2
            connectors_svg.append(f"""
            <line x1="{next_x}" y1="{conn_y}" x2="{next_x + spacing}" y2="{conn_y}" stroke="{t['primary']}" stroke-width="3" stroke-dasharray="8 6" class="dash-flow"/>
            <polygon points="{next_x + spacing - 6},{conn_y - 4} {next_x + spacing},{conn_y} {next_x + spacing - 6},{conn_y + 4}" fill="{t['primary']}"/>
            """)

    svg_content = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_width} {total_height}" width="100%" height="100%">
    <defs>
        <style>
            @keyframes dash {{
                to {{ stroke-dashoffset: -28; }}
            }}
            @keyframes pulseGlow {{
                0%, 100% {{ filter: drop-shadow(0 0 2px {t['glow']}); }}
                50% {{ filter: drop-shadow(0 0 10px {t['glow']}); }}
            }}
            .dash-flow {{
                animation: dash 1.5s linear infinite;
            }}
            .node {{
                animation: pulseGlow 3s ease-in-out infinite;
            }}
        </style>
        <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="{t['bg']}" />
            <stop offset="100%" stop-color="{t['card_bg']}" />
        </linearGradient>
    </defs>
    <rect width="100%" height="100%" fill="url(#bgGrad)" rx="16"/>
    <!-- Title -->
    <text x="30" y="40" fill="{t['text']}" font-family="system-ui, sans-serif" font-size="18" font-weight="bold">{safe_title}</text>
    <line x1="30" y1="55" x2="{total_width - 30}" y2="55" stroke="{t['border']}" stroke-width="1"/>
    
    <!-- Connectors -->
    {''.join(connectors_svg)}
    
    <!-- Nodes -->
    {''.join(nodes_svg)}
</svg>"""
    return svg_content

def build_explainer_html(product: str, tagline: str, features: List[str], theme_name: str = "dark", cta: str = "Get Started Free") -> str:
    """Generate a self-contained, offline-ready animated HTML5/SVG multi-scene SaaS explainer."""
    t = THEMES.get(theme_name, THEMES["dark"])
    safe_prod = html.escape(product)
    safe_tag = html.escape(tagline)
    safe_cta = html.escape(cta)
    
    storyboard = generate_storyboard_data(product, tagline)
    svg_diagram = build_svg_diagram(f"{product} Workflow Architecture", features, theme_name)
    
    features_html = "".join([f'<div class="feature-card"><h3>{html.escape(f)}</h3><p>Optimized for instantaneous execution and zero friction.</p></div>' for f in features])

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{safe_prod} — SaaS Launch Explainer</title>
    <style>
        :root {{
            --bg: {t['bg']};
            --card-bg: {t['card_bg']};
            --text: {t['text']};
            --muted: {t['muted']};
            --primary: {t['primary']};
            --secondary: {t['secondary']};
            --accent: {t['accent']};
            --border: {t['border']};
            --glow: {t['glow']};
        }}
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            background-color: var(--bg);
            color: var(--text);
            font-family: system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: flex-start;
            padding: 2rem 1rem;
            overflow-x: hidden;
        }}
        .container {{
            max-width: 1000px;
            width: 100%;
            display: flex;
            flex-direction: column;
            gap: 2rem;
        }}
        header {{
            text-align: center;
            padding: 2rem;
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 16px;
            box-shadow: 0 10px 30px var(--glow);
        }}
        h1 {{ font-size: 2.5rem; margin-bottom: 0.5rem; color: var(--primary); }}
        p.tagline {{ font-size: 1.2rem; color: var(--muted); }}
        
        .viewport {{
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 2.5rem;
            min-height: 420px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            text-align: center;
            position: relative;
            box-shadow: 0 8px 24px rgba(0,0,0,0.3);
        }}
        .scene {{
            display: none;
            flex-direction: column;
            gap: 1.5rem;
            width: 100%;
            animation: fadeIn 0.8s ease forwards;
        }}
        .scene.active {{ display: flex; }}
        
        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(15px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        
        .badge {{
            display: inline-block;
            background: var(--border);
            color: var(--primary);
            padding: 0.3rem 0.9rem;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 0.5rem;
        }}
        .scene h2 {{ font-size: 2rem; color: var(--text); }}
        .scene p {{ font-size: 1.1rem; color: var(--muted); max-width: 700px; margin: 0 auto; line-height: 1.6; }}
        
        .features-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 1.5rem;
        }}
        .feature-card {{
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1.5rem;
            transition: transform 0.3s ease, border-color 0.3s ease;
        }}
        .feature-card:hover {{
            transform: translateY(-4px);
            border-color: var(--primary);
        }}
        .feature-card h3 {{ color: var(--primary); margin-bottom: 0.5rem; font-size: 1.1rem; }}
        .feature-card p {{ color: var(--muted); font-size: 0.95rem; }}
        
        .controls {{
            display: flex;
            justify-content: center;
            align-items: center;
            gap: 1rem;
            background: var(--card-bg);
            border: 1px solid var(--border);
            padding: 1rem;
            border-radius: 12px;
        }}
        button, select {{
            background: var(--primary);
            color: white;
            border: none;
            padding: 0.6rem 1.2rem;
            border-radius: 8px;
            font-weight: 600;
            cursor: pointer;
            transition: opacity 0.2s;
        }}
        button:hover {{ opacity: 0.85; }}
        button.secondary {{ background: var(--border); color: var(--text); }}
        
        .cta-btn {{
            display: inline-block;
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            color: white;
            font-size: 1.2rem;
            font-weight: bold;
            padding: 1rem 2.5rem;
            border-radius: 12px;
            text-decoration: none;
            box-shadow: 0 4px 20px var(--glow);
            margin-top: 1rem;
        }}
        
        .aspect-ratio-916 {{
            max-width: 450px !important;
            margin: 0 auto;
        }}
    </style>
</head>
<body>
    <div class="container" id="mainContainer">
        <header>
            <h1>{safe_prod}</h1>
            <p class="tagline">{safe_tag}</p>
        </header>

        <!-- Controls -->
        <div class="controls">
            <button id="playPauseBtn" onclick="togglePlay()">⏸ Pause</button>
            <button class="secondary" onclick="restart()">⏮ Restart</button>
            <button class="secondary" onclick="toggleAspect()">📱 Toggle 9:16 / 16:9</button>
            <span id="sceneIndicator" style="font-weight: 600; color: var(--muted);">Scene 1 / 4</span>
        </div>

        <!-- Explainer Viewport / Scenes -->
        <div class="viewport" id="viewport">
            <!-- Scene 1 -->
            <div class="scene active" data-scene="1">
                <span class="badge">Scene 1: The Hook</span>
                <h2>{storyboard[0]["on_screen_copy"]}</h2>
                <p>{storyboard[0]["voiceover"]}</p>
            </div>
            <!-- Scene 2 -->
            <div class="scene" data-scene="2">
                <span class="badge">Scene 2: Workflow Architecture</span>
                <div style="width: 100%; max-width: 700px; margin: 0 auto;">
                    {svg_diagram}
                </div>
                <p>{storyboard[1]["voiceover"]}</p>
            </div>
            <!-- Scene 3 -->
            <div class="scene" data-scene="3">
                <span class="badge">Scene 3: Feature Proof</span>
                <div class="features-grid">
                    {features_html}
                </div>
            </div>
            <!-- Scene 4 -->
            <div class="scene" data-scene="4">
                <span class="badge">Scene 4: CTA Finale</span>
                <h2>Ready to transform your workflow?</h2>
                <p>{storyboard[3]["voiceover"]}</p>
                <div>
                    <a href="#" class="cta-btn">{safe_cta}</a>
                </div>
            </div>
        </div>
    </div>

    <script>
        let currentScene = 1;
        let totalScenes = 4;
        let isPlaying = true;
        let timer = setInterval(nextScene, 6000);

        function showScene(n) {{
            const scenes = document.querySelectorAll('.scene');
            scenes.forEach(s => s.classList.remove('active'));
            const target = document.querySelector(`.scene[data-scene="${{n}}"]`);
            if (target) target.classList.add('active');
            document.getElementById('sceneIndicator').innerText = `Scene ${{n}} / ${{totalScenes}}`;
        }}

        function nextScene() {{
            currentScene = currentScene >= totalScenes ? 1 : currentScene + 1;
            showScene(currentScene);
        }}

        function togglePlay() {{
            isPlaying = !isPlaying;
            const btn = document.getElementById('playPauseBtn');
            if (isPlaying) {{
                timer = setInterval(nextScene, 6000);
                btn.innerText = "⏸ Pause";
            }} else {{
                clearInterval(timer);
                btn.innerText = "▶ Play";
            }}
        }}

        function restart() {{
            currentScene = 1;
            showScene(currentScene);
            if (!isPlaying) togglePlay();
        }}

        function toggleAspect() {{
            const container = document.getElementById('mainContainer');
            container.classList.toggle('aspect-ratio-916');
        }}
    </script>
</body>
</html>
"""
    return html_doc

def run_self_test() -> int:
    """Run 5 deterministic built-in tests in an isolated temp directory."""
    print("[Vexora AI] Running 5-point self-test suite...")
    errors = []
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Test 1: HTML explainer generation & validation
        try:
            html_out = build_explainer_html("TestProd", "TestTag", ["F1", "F2"], "dark", "Join Now")
            assert "<title>TestProd" in html_out
            assert "TestTag" in html_out
            path1 = os.path.join(tmpdir, "explainer.html")
            with open(path1, "w", encoding="utf-8") as f:
                f.write(html_out)
            assert os.path.exists(path1) and os.path.getsize(path1) > 0
            print("  [PASS] Test 1: HTML explainer generation & validation")
        except Exception as e:
            errors.append(f"Test 1 failed: {e}")

        # Test 2: Standalone SVG generation & keyframe validation
        try:
            svg_out = build_svg_diagram("ArchTest", ["Step A", "Step B"], "neon")
            assert "<svg" in svg_out
            assert "@keyframes dash" in svg_out
            assert "@keyframes pulseGlow" in svg_out
            path2 = os.path.join(tmpdir, "diagram.svg")
            with open(path2, "w", encoding="utf-8") as f:
                f.write(svg_out)
            assert os.path.exists(path2) and os.path.getsize(path2) > 0
            print("  [PASS] Test 2: Standalone SVG generation & keyframe validation")
        except Exception as e:
            errors.append(f"Test 2 failed: {e}")

        # Test 3: Storyboard JSON timing check
        try:
            sb = generate_storyboard_data("ProdX", "TagX", 30)
            assert isinstance(sb, list)
            assert len(sb) == 4
            assert sb[0]["timestamp"] == "0:00 - 0:08"
            assert sb[3]["timestamp"] == "0:26 - 0:30"
            json_str = json.dumps(sb)
            assert len(json_str) > 50
            print("  [PASS] Test 3: Storyboard JSON timing check")
        except Exception as e:
            errors.append(f"Test 3 failed: {e}")

        # Test 4: Multi-theme rendering check
        try:
            for theme_name in THEMES.keys():
                th_html = build_explainer_html("ThTest", "Tag", ["F1"], theme_name)
                assert THEMES[theme_name]["bg"] in th_html
            print("  [PASS] Test 4: Multi-theme rendering check across all 4 themes")
        except Exception as e:
            errors.append(f"Test 4 failed: {e}")

        # Test 5: HTML escaping security check against XSS
        try:
            malicious_input = "<script>alert('xss')</script>"
            esc_html = build_explainer_html(malicious_input, malicious_input, [malicious_input], "dark")
            assert "<script>alert" not in esc_html
            assert "&lt;script&gt;" in esc_html
            print("  [PASS] Test 5: HTML escaping security check against XSS")
        except Exception as e:
            errors.append(f"Test 5 failed: {e}")

    if errors:
        print("\n[FAILURE] Self-test completed with errors:")
        for err in errors:
            print(f"  - {err}")
        return 1
    
    print("\n[SUCCESS] All 5 self-tests passed successfully!")
    return 0

def cli_main():
    parser = argparse.ArgumentParser(
        description="Animated SVG/HTML Explainer & SaaS Launch Video Builder (Zero-Dependency Python CLI)"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # build-explainer
    p_exp = subparsers.add_parser("build-explainer", help="Generate interactive HTML5/SVG SaaS explainer web page")
    p_exp.add_argument("--product", required=True, help="Product name")
    p_exp.add_argument("--tagline", required=True, help="Product tagline")
    p_exp.add_argument("--features", required=True, help="Pipe or comma separated features (e.g. 'F1|F2|F3')")
    p_exp.add_argument("--theme", default="dark", choices=list(THEMES.keys()), help="Color theme")
    p_exp.add_argument("--cta", default="Get Started Free", help="Call to action button text")
    p_exp.add_argument("--output", default="explainer.html", help="Output HTML file path")

    # build-svg
    p_svg = subparsers.add_parser("build-svg", help="Generate standalone animated SVG vector workflow diagram")
    p_svg.add_argument("--title", required=True, help="Diagram title")
    p_svg.add_argument("--steps", required=True, help="Pipe or comma separated workflow steps")
    p_svg.add_argument("--theme", default="dark", choices=list(THEMES.keys()), help="Color theme")
    p_svg.add_argument("--output", default="diagram.svg", help="Output SVG file path")

    # generate-storyboard
    p_sb = subparsers.add_parser("generate-storyboard", help="Generate timed SaaS launch video storyboard")
    p_sb.add_argument("--product", required=True, help="Product name")
    p_sb.add_argument("--tagline", required=True, help="Product tagline")
    p_sb.add_argument("--duration", type=int, default=30, help="Total duration in seconds")
    p_sb.add_argument("--json", action="store_true", help="Output raw JSON format")

    # self-test
    subparsers.add_parser("self-test", help="Run built-in test suite and exit 0 on success")

    args = parser.parse_args()

    if args.command == "build-explainer":
        features = parse_features(args.features)
        html_content = build_explainer_html(args.product, args.tagline, features, args.theme, args.cta)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(html_content)
        print(f"[Success] Generated interactive explainer -> {args.output}")
    elif args.command == "build-svg":
        steps = parse_features(args.steps)
        svg_content = build_svg_diagram(args.title, steps, args.theme)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(svg_content)
        print(f"[Success] Generated standalone SVG diagram -> {args.output}")
    elif args.command == "generate-storyboard":
        sb = generate_storyboard_data(args.product, args.tagline, args.duration)
        if args.json:
            print(json.dumps(sb, indent=2))
        else:
            print(f"=== Storyboard for {args.product} ({args.duration}s) ===")
            for scene in sb:
                print(f"\n[Scene {scene['scene']}: {scene['name']} | {scene['timestamp']}]")
                print(f"  Visual Cue: {scene['visual_cue']}")
                print(f"  On-Screen:  {scene['on_screen_copy']}")
                print(f"  Voiceover:  {scene['voiceover']}")
    elif args.command == "self-test":
        sys.exit(run_self_test())
    else:
        parser.print_help()
        sys.exit(0)

if __name__ == "__main__":
    cli_main()
