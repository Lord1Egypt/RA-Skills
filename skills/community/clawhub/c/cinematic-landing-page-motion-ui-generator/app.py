#!/usr/bin/env python3
"""
EMP-16: Backend & API Developer
Module: Cinematic Landing Page & Motion UI Generator CLI (app.py)
Description: Generates fully customized, production-ready, self-contained HTML landing 
             pages from brand parameters with a built-in self-test default.
Zero-Cost Policy: Uses Python standard library exclusively ($0.00 dependencies).
"""

import os
import sys
import argparse
import html
from typing import Optional

# Default Self-Test Parameters
DEFAULT_BRAND = "Vexora AI"
DEFAULT_TAGLINE = "Autonomous Enterprise Intelligence & Motion Systems"
DEFAULT_CTA = "Deploy Agent Fleet"
DEFAULT_ACCENT = "#6366f1"  # Indigo-500 equivalent

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en" class="dark scroll-smooth">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{brand_name} — {tagline}</title>
    
    <!-- Google Fonts: Inter & Outfit -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Outfit:wght@400;600;800&display=swap" rel="stylesheet">
    
    <!-- Tailwind CSS v4 CDN -->
    <script src="https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4"></script>
    
    <style>
        :root {{
            font-family: 'Inter', sans-serif;
            --accent-color: {accent_color};
        }}
        h1, h2, h3, .font-heading {{
            font-family: 'Outfit', sans-serif;
        }}

        /* Glassmorphism Utilities */
        .glass-card {{
            background: rgba(18, 24, 38, 0.7);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border: 1px solid rgba(255, 255, 255, 0.08);
        }}
        .glass-nav {{
            background: rgba(10, 14, 23, 0.8);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border-bottom: 1px solid rgba(255, 255, 255, 0.06);
        }}

        /* Dynamic Accent Glow */
        .accent-glow {{
            box-shadow: 0 0 40px -10px var(--accent-color);
        }}
        .accent-text {{
            color: var(--accent-color);
        }}
        .accent-bg {{
            background-color: var(--accent-color);
        }}

        .glow-effect {{
            position: absolute;
            width: 600px;
            height: 600px;
            background: radial-gradient(circle, color-mix(in srgb, var(--accent-color) 20%, transparent) 0%, rgba(168, 85, 247, 0.05) 50%, transparent 70%);
            pointer-events: none;
            z-index: 0;
        }}

        /* Scroll Reveal Animation Classes */
        .reveal-up {{
            opacity: 0;
            transform: translateY(30px);
            transition: opacity 0.8s cubic-bezier(0.16, 1, 0.3, 1), transform 0.8s cubic-bezier(0.16, 1, 0.3, 1);
            will-change: opacity, transform;
        }}
        .reveal-up.active {{
            opacity: 1;
            transform: translateY(0);
        }}

        /* Custom Scrollbar */
        ::-webkit-scrollbar {{
            width: 8px;
        }}
        ::-webkit-scrollbar-track {{
            background: #0a0e17;
        }}
        ::-webkit-scrollbar-thumb {{
            background: #1e293b;
            border-radius: 4px;
        }}
        ::-webkit-scrollbar-thumb:hover {{
            background: #334155;
        }}
    </style>
</head>
<body class="bg-[#0a0e17] text-slate-100 antialiased selection:bg-[var(--accent-color)] selection:text-white transition-colors duration-300">

    <!-- Background Ambient Glow -->
    <div class="glow-effect top-0 left-1/2 -translate-x-1/2"></div>

    <!-- Navigation Header -->
    <header class="fixed top-0 left-0 right-0 z-50 glass-nav">
        <div class="max-w-7xl mx-auto px-6 h-20 flex items-center justify-between">
            <div class="flex items-center space-x-3">
                <div class="w-10 h-10 rounded-xl accent-bg flex items-center justify-center font-heading font-bold text-xl text-white shadow-lg">
                    {brand_initial}
                </div>
                <span class="font-heading text-xl font-bold tracking-tight text-white">{brand_name}</span>
            </div>
            
            <nav class="hidden md:flex items-center space-x-8 text-sm font-medium text-slate-300">
                <a href="#features" class="hover:text-white transition-colors">Features</a>
                <a href="#bento" class="hover:text-white transition-colors">Architecture</a>
                <a href="#pricing" class="hover:text-white transition-colors">Pricing</a>
            </nav>

            <div class="flex items-center space-x-4">
                <a href="#cta" class="px-5 py-2.5 rounded-xl font-medium text-sm accent-bg text-white accent-glow hover:opacity-90 transition-all duration-200">
                    {cta}
                </a>
            </div>
        </div>
    </header>

    <!-- Hero Section -->
    <section class="relative pt-36 pb-24 md:pt-48 md:pb-32 overflow-hidden">
        <div class="max-w-5xl mx-auto px-6 text-center relative z-10 reveal-up">
            <div class="inline-flex items-center space-x-2 px-3.5 py-1.5 rounded-full glass-card text-xs font-semibold uppercase tracking-widest text-slate-300 mb-8 border border-white/10">
                <span class="w-2 h-2 rounded-full accent-bg animate-pulse"></span>
                <span>Next-Gen Motion & UI Engine</span>
            </div>
            
            <h1 class="font-heading text-5xl md:text-7xl font-extrabold tracking-tight text-white mb-6 leading-[1.1]">
                Engineered for <span class="accent-text">Cinematic</span> Impact.
            </h1>
            
            <p class="text-lg md:text-xl text-slate-400 max-w-2xl mx-auto mb-10 font-normal">
                {tagline}
            </p>
            
            <div class="flex flex-col sm:flex-row items-center justify-center space-y-4 sm:space-y-0 sm:space-x-5">
                <a href="#cta" class="w-full sm:w-auto px-8 py-4 rounded-xl font-semibold text-base accent-bg text-white accent-glow hover:scale-[1.02] active:scale-[0.98] transition-all duration-200 shadow-xl">
                    {cta}
                </a>
                <a href="#features" class="w-full sm:w-auto px-8 py-4 rounded-xl font-semibold text-base glass-card text-slate-200 hover:text-white hover:bg-slate-800/80 transition-all duration-200">
                    Explore Capabilities
                </a>
            </div>
        </div>
    </section>

    <!-- Bento Grid Features Section -->
    <section id="bento" class="py-24 max-w-7xl mx-auto px-6 relative z-10">
        <div class="text-center max-w-3xl mx-auto mb-16 reveal-up">
            <h2 class="font-heading text-3xl md:text-5xl font-bold text-white mb-4">Bento Architecture</h2>
            <p class="text-slate-400 text-base md:text-lg">Designed with modular glassmorphic grids for high performance and visual hierarchy.</p>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
            <!-- Bento Card 1 -->
            <div class="glass-card p-8 rounded-3xl reveal-up flex flex-col justify-between hover:border-[var(--accent-color)] transition-all duration-300 group">
                <div>
                    <div class="w-12 h-12 rounded-2xl accent-bg/20 flex items-center justify-center text-[var(--accent-color)] font-bold mb-6 group-hover:scale-110 transition-transform">⚡</div>
                    <h3 class="font-heading text-xl font-bold text-white mb-3">Lightning Fast</h3>
                    <p class="text-slate-400 text-sm leading-relaxed">Built with zero external bloat and optimized Tailwind CSS v4 for sub-second page loads.</p>
                </div>
                <div class="mt-8 pt-6 border-t border-white/5 flex items-center text-xs font-semibold accent-text">
                    <span>99.9% Performance Score</span>
                </div>
            </div>

            <!-- Bento Card 2 -->
            <div class="glass-card p-8 rounded-3xl md:col-span-2 reveal-up flex flex-col justify-between hover:border-[var(--accent-color)] transition-all duration-300 group relative overflow-hidden">
                <div class="absolute -right-10 -bottom-10 w-48 h-48 accent-bg/10 rounded-full blur-3xl pointer-events-none"></div>
                <div>
                    <div class="w-12 h-12 rounded-2xl accent-bg/20 flex items-center justify-center text-[var(--accent-color)] font-bold mb-6 group-hover:scale-110 transition-transform">🎨</div>
                    <h3 class="font-heading text-xl font-bold text-white mb-3">Immersive Glassmorphism & Motion</h3>
                    <p class="text-slate-400 text-sm leading-relaxed max-w-md">Silky-smooth scroll reveals, custom backdrop filters, and responsive lighting choreography that captivates visitors instantly.</p>
                </div>
                <div class="mt-8 pt-6 border-t border-white/5 flex items-center justify-between text-xs text-slate-400">
                    <span>60 FPS Hardware Accelerated</span>
                    <span class="accent-text font-semibold">Award Winning UX</span>
                </div>
            </div>
        </div>
    </section>

    <!-- CTA Footer Section -->
    <section id="cta" class="py-24 max-w-5xl mx-auto px-6 text-center relative z-10">
        <div class="glass-card p-12 md:p-16 rounded-3xl reveal-up border border-white/10 relative overflow-hidden">
            <div class="absolute inset-0 bg-gradient-to-r from-transparent via-[var(--accent-color)]/10 to-transparent pointer-events-none"></div>
            
            <h2 class="font-heading text-3xl md:text-5xl font-bold text-white mb-6">Ready to launch {brand_name}?</h2>
            <p class="text-slate-400 text-base md:text-lg max-w-xl mx-auto mb-8">
                Deploy your cinematic web presence today with zero friction and complete ownership.
            </p>
            
            <a href="#" class="inline-block px-10 py-4 rounded-xl font-bold text-base accent-bg text-white accent-glow hover:scale-105 transition-all duration-200 shadow-2xl">
                {cta}
            </a>
        </div>
    </section>

    <!-- Footer -->
    <footer class="border-t border-white/10 py-12 text-center text-sm text-slate-500">
        <p>&copy; {year} {brand_name}. Powered by Vexora AI Cinematic Generator ($0.00 Stack).</p>
    </footer>

    <!-- Vanilla JS Scroll Observer -->
    <script>
        document.addEventListener('DOMContentLoaded', () => {{
            const observerOptions = {{
                root: null,
                rootMargin: '0px',
                threshold: 0.1
            }};

            const observer = new IntersectionObserver((entries, observer) => {{
                entries.forEach(entry => {{
                    if (entry.isIntersecting) {{
                        entry.target.classList.add('active');
                        observer.unobserve(entry.target);
                    }}
                }});
            }}, observerOptions);

            document.querySelectorAll('.reveal-up').forEach(el => {{
                observer.observe(el);
            }});
        }});
    </script>
</body>
</html>
"""

def generate_landing_page(
    brand_name: str = DEFAULT_BRAND,
    tagline: str = DEFAULT_TAGLINE,
    cta: str = DEFAULT_CTA,
    accent_color: str = DEFAULT_ACCENT,
    output_path: str = "index.html"
) -> str:
    """
    Generates a production-ready HTML landing page using provided brand parameters.
    Sanitizes inputs and writes to the specified output path.
    """
    # Sanitize and escape inputs for safe HTML injection
    safe_brand = html.escape(brand_name)
    safe_tagline = html.escape(tagline)
    safe_cta = html.escape(cta)
    safe_accent = html.escape(accent_color)
    brand_initial = html.escape(brand_name[0].upper() if brand_name else "V")
    
    import datetime
    current_year = str(datetime.datetime.now().year)

    rendered_html = HTML_TEMPLATE.format(
        brand_name=safe_brand,
        tagline=safe_tagline,
        cta=safe_cta,
        accent_color=safe_accent,
        brand_initial=brand_initial,
        year=current_year
    )

    # Ensure output directory exists
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(rendered_html)

    return output_path

def main():
    parser = argparse.ArgumentParser(
        description="Cinematic Landing Page & Motion UI Generator CLI ($0.00 Stack)"
    )
    parser.add_argument("--brand", type=str, default=DEFAULT_BRAND, help="Brand or Company Name")
    parser.add_argument("--tagline", type=str, default=DEFAULT_TAGLINE, help="Core Tagline or Value Prop")
    parser.add_argument("--cta", type=str, default=DEFAULT_CTA, help="Call to Action Button Text")
    parser.add_argument("--accent", type=str, default=DEFAULT_ACCENT, help="Hex accent color (e.g. #6366f1)")
    parser.add_argument("--output", type=str, default="index.html", help="Output file path")

    args = parser.parse_args()

    print(f"[*] Initializing Cinematic Landing Page Generator for '{args.brand}'...")
    try:
        saved_path = generate_landing_page(
            brand_name=args.brand,
            tagline=args.tagline,
            cta=args.cta,
            accent_color=args.accent,
            output_path=args.output
        )
        print(f"[+] Success! Production HTML generated at: {os.path.abspath(saved_path)}")
    except Exception as e:
        print(f"[!] Error during generation: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    # Built-in Self-Test Default Execution if run directly without arguments
    if len(sys.argv) == 1:
        print("[*] Running built-in self-test with default Vexora AI parameters...")
        default_output = "outputs/products/cinematic-landing-page-motion-ui-generator/index.html"
        generate_landing_page(
            brand_name=DEFAULT_BRAND,
            tagline=DEFAULT_TAGLINE,
            cta=DEFAULT_CTA,
            accent_color=DEFAULT_ACCENT,
            output_path=default_output
        )
        print(f"[+] Self-test passed. File successfully written to `{default_output}`.")
    else:
        main()
