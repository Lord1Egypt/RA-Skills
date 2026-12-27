#!/usr/bin/env python3
"""
Multi-Agent eBook, Course & Digital Product Factory - Compiler CLI (app.py)
Author: EMP-16 (Backend & API Developer)
Company: Vexora AI
Cost: $0.00 (Pure Python Standard Library)

Usage:
    python app.py [--input input.json] [--output-dir ./dist]
    python app.py --self-test
"""

import argparse
import datetime
import html
import json
import os
import pathlib
import re
import sys
from typing import Dict, Any, List

# --- Default Sample Data for Self-Test & Fallback ---
DEFAULT_SPEC = {
    "title": "Autonomous AI Engineering Masterclass",
    "subtitle": "Build, Deploy, and Scale Multi-Agent Systems with Zero Budget",
    "author": "Vexora AI Editorial Board",
    "version": "1.0.0",
    "niche": "Artificial Intelligence & Software Engineering",
    "chapters": [
        {
            "number": 1,
            "title": "Foundations of Autonomous Agent Architectures",
            "content": (
                "Autonomous agents represent a paradigm shift from deterministic scripting to goal-directed reasoning. "
                "In this chapter, we establish the core loop of perception, planning, execution, and reflection. "
                "By leveraging lightweight models like Gemini Flash Lite, developers can orchestrate 50-role enterprises "
                "without incurring high token overhead.\n\n"
                "Key Takeaway: Never rely on monolithic prompts when modular agent specialization yields superior determinism."
            ),
            "exercise": "Define a 3-step agent workflow for an automated code-review pipeline on paper."
        },
        {
            "number": 2,
            "title": "State Management & Zero-Cost Persistence",
            "content": (
                "Reliable backends require robust data persistence without expensive cloud databases. "
                "SQLite provides ACID compliance, zero configuration overhead, and native Python stdlib support. "
                "We explore parameterized queries, connection pooling, and schema migration patterns designed for high-concurrency logging.\n\n"
                "Key Takeaway: Treat your local SQLite instance as a single-file powerhouse before scaling to distributed datastores."
            ),
            "exercise": "Write a Python script using sqlite3 that creates a WAL-mode database with an agent execution log table."
        },
        {
            "number": 3,
            "title": "Prompt Engineering & Structured Outputs",
            "content": (
                "LLMs are probabilistic engines that thrive on deterministic constraints. "
                "Through strict system prompts, JSON schema enforcement, and defensive parsing, we eliminate hallucinations. "
                "This chapter details exact markdown structuring techniques and markdown fence extraction safeguards.\n\n"
                "Key Takeaway: Constrain the output space via rigorous markdown templates and explicit fallback handlers."
            ),
            "exercise": "Construct a system prompt that forces an LLM to output valid JSON with zero conversational padding."
        },
        {
            "number": 4,
            "title": "Orchestrating Multi-Agent Swarms",
            "content": (
                "Complex enterprise tasks require coordinated division of labor among specialized personas. "
                "We examine task routing protocols, peer review loops, and secure handoff mechanisms between backend engineers, "
                "security officers, and QA testers.\n\n"
                "Key Takeaway: Autonomy without oversight leads to drift; implement automated check-ins at every workflow stage."
            ),
            "exercise": "Map out a communication protocol between a Product Manager agent and a Backend Developer agent."
        },
        {
            "number": 5,
            "title": "Commercialization & Digital Product Packaging",
            "content": (
                "Building exceptional software is only half the battle; packaging it for the market determines viability. "
                "We cover digital storefront integration, 3-tier pricing models (Solo, Pro, Business), and generating print-ready "
                "marketing assets directly from code.\n\n"
                "Key Takeaway: Automate your product compilation pipeline so every code update instantly refreshes your digital storefront."
            ),
            "exercise": "Design a 3-tier pricing matrix for your upcoming digital product launch."
        }
    ],
    "syllabus": {
        "modules": [
            {
                "module": 1,
                "title": "Core Agent Theory & Setup",
                "duration": "45 mins",
                "objectives": ["Understand agent loops", "Configure local Python environment", "Run first prompt engine"]
            },
            {
                "module": 2,
                "title": "Database & Storage Engineering",
                "duration": "60 mins",
                "objectives": ["Master SQLite WAL mode", "Implement parameterized queries", "Build zero-cost state logs"]
            },
            {
                "module": 3,
                "title": "Prompt Guardrails & Parsing",
                "duration": "50 mins",
                "objectives": ["Enforce JSON schemas", "Prevent hallucinations", "Handle parser exceptions defensively"]
            },
            {
                "module": 4,
                "title": "Swarm Deployment & Product Launch",
                "duration": "75 mins",
                "objectives": ["Orchestrate multi-role teams", "Compile print-ready eBooks", "Publish via Gumroad/Lemon Squeezy kit"]
            }
        ]
    }
}


def sanitize_filename(name: str) -> str:
    """Sanitize strings for safe filesystem paths."""
    return re.sub(r'[^a-zA-Z0-9_\-]', '_', name).lower()


def count_words(text: str) -> int:
    """Count words in a given text string."""
    return len(re.findall(r'\b\w+\b', text))


def compile_ebook(spec: Dict[str, Any], output_path: pathlib.Path) -> None:
    """Generates a gorgeous, print-to-PDF-ready HTML eBook with CSS styling."""
    title = html.escape(spec.get("title", "Untitled eBook"))
    subtitle = html.escape(spec.get("subtitle", ""))
    author = html.escape(spec.get("author", "Vexora AI"))
    version = html.escape(spec.get("version", "1.0.0"))
    chapters = spec.get("chapters", [])

    toc_items = []
    chapter_htmls = []

    for ch in chapters:
        c_num = ch.get("number", 1)
        c_title = html.escape(ch.get("title", ""))
        c_content = html.escape(ch.get("content", "")).replace("\n\n", "</p><p>")
        c_exercise = html.escape(ch.get("exercise", ""))

        toc_items.append(f'<li><a href="#chapter-{c_num}">Chapter {c_num}: {c_title}</a></li>')
        
        chapter_htmls.append(f"""
        <section id="chapter-{c_num}" class="chapter">
            <h2>Chapter {c_num}: {c_title}</h2>
            <p>{c_content}</p>
            <div class="callout">
                <strong>Actionable Exercise & Checkpoint:</strong>
                <p>{c_exercise}</p>
            </div>
        </section>
        """)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>
        :root {{
            --primary: #1e293b;
            --accent: #0284c7;
            --bg: #f8fafc;
            --text: #334155;
            --border: #cbd5e1;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            color: var(--text);
            background: #ffffff;
            line-height: 1.6;
            margin: 0;
            padding: 0;
        }}
        .cover-page {{
            page-break-after: always;
            height: 100vh;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            text-align: center;
            padding: 4rem;
            background: var(--primary);
            color: #ffffff;
        }}
        .cover-page h1 {{
            font-size: 3rem;
            margin-bottom: 1rem;
            line-height: 1.2;
        }}
        .cover-page h2 {{
            font-size: 1.5rem;
            font-weight: 300;
            color: #94a3b8;
            margin-bottom: 3rem;
        }}
        .cover-page .meta {{
            font-size: 1rem;
            color: #cbd5e1;
        }}
        .container {{
            max-width: 800px;
            margin: 0 auto;
            padding: 4rem 2rem;
        }}
        .toc {{
            background: var(--bg);
            border: 1px solid var(--border);
            padding: 2rem;
            border-radius: 8px;
            margin-bottom: 4rem;
            page-break-after: always;
        }}
        .toc h2 {{
            margin-top: 0;
            color: var(--primary);
        }}
        .toc ul {{
            list-style-type: none;
            padding-left: 0;
        }}
        .toc li {{
            margin-bottom: 0.75rem;
        }}
        .toc a {{
            color: var(--accent);
            text-decoration: none;
            font-weight: 500;
        }}
        .toc a:hover {{
            text-decoration: underline;
        }}
        .chapter {{
            margin-bottom: 4rem;
            page-break-after: always;
        }}
        .chapter h2 {{
            font-size: 2rem;
            color: var(--primary);
            border-bottom: 2px solid var(--border);
            padding-bottom: 0.5rem;
            margin-bottom: 1.5rem;
        }}
        .callout {{
            background: #f0f9ff;
            border-left: 4px solid var(--accent);
            padding: 1.5rem;
            margin-top: 2rem;
            border-radius: 4px;
        }}
        .callout strong {{
            color: var(--primary);
            display: block;
            margin-bottom: 0.5rem;
        }}
        @media print {{
            body {{
                font-size: 12pt;
            }}
            .cover-page {{
                height: 100vh;
                page-break-after: always;
            }}
            .chapter {{
                page-break-inside: avoid;
                page-break-after: always;
            }}
        }}
    </style>
</head>
<body>

    <div class="cover-page">
        <h1>{title}</h1>
        <h2>{subtitle}</h2>
        <div class="meta">
            <p>Author: {author}</p>
            <p>Version: {version} | Generated by Vexora AI Factory</p>
        </div>
    </div>

    <div class="container">
        <nav class="toc">
            <h2>Table of Contents</h2>
            <ul>
                {"".join(toc_items)}
            </ul>
        </nav>

        {"".join(chapter_htmls)}
    </div>

</body>
</html>
"""
    output_path.write_text(html_content, encoding="utf-8")


def compile_syllabus(spec: Dict[str, Any], output_path: pathlib.Path) -> None:
    """Generates a structured Markdown Course Syllabus."""
    title = spec.get("title", "Untitled Course")
    subtitle = spec.get("subtitle", "")
    modules = spec.get("syllabus", {}).get("modules", [])

    md_lines = [
        f"# Course Syllabus: {title}",
        f"*{subtitle}*\n",
        "## Course Overview",
        "This curriculum is engineered to take students from foundational theory to autonomous production deployment.",
        "Each module includes structured objectives, hands-on checkpoints, and estimated completion times.\n",
        "## Modules & Curriculum Structure"
    ]

    for m in modules:
        m_num = m.get("module", 1)
        m_title = m.get("title", "")
        m_duration = m.get("duration", "30 mins")
        m_objs = m.get("objectives", [])

        md_lines.append(f"\n### Module {m_num}: {m_title} (Duration: {m_duration})")
        md_lines.append("**Learning Objectives:**")
        for obj in m_objs:
            md_lines.append(f"- [ ] {obj}")

    output_path.write_text("\n".join(md_lines), encoding="utf-8")


def compile_manifest(spec: Dict[str, Any], output_path: pathlib.Path) -> None:
    """Generates Word-count & Read-Time Telemetry JSON manifest."""
    chapters = spec.get("chapters", [])
    total_words = 0
    chapter_telemetry = []

    for ch in chapters:
        c_text = ch.get("content", "") + " " + ch.get("exercise", "")
        w_count = count_words(c_text)
        total_words += w_count
        chapter_telemetry.append({
            "chapter_number": ch.get("number"),
            "title": ch.get("title"),
            "word_count": w_count,
            "estimated_read_time_minutes": round(w_count / 200, 1) # Standard 200 wpm
        })

    manifest = {
        "title": spec.get("title"),
        "version": spec.get("version"),
        "generated_at": datetime.datetime.utcnow().isoformat() + "Z",
        "total_word_count": total_words,
        "total_estimated_read_time_minutes": round(total_words / 200, 1),
        "chapters": chapter_telemetry,
        "cost": "$0.00",
        "engine": "Vexora AI Python CLI (app.py)"
    }

    output_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def run_self_test() -> None:
    """Executes an isolated built-in self-test verifying compilation integrity."""
    import tempfile

    print("[-] Initializing Vexora AI Product Compiler Self-Test...")
    with tempfile.TemporaryDirectory(prefix="vexora_ebook_test_") as td:
        test_dir = pathlib.Path(td)

        # Test eBook Compilation
        ebook_path = test_dir / "ebook.html"
        compile_ebook(DEFAULT_SPEC, ebook_path)
        assert ebook_path.exists(), "ebook.html failed to generate."
        assert ebook_path.stat().st_size > 0, "ebook.html is empty."
        print("[+] eBook HTML Compilation Passed.")

        # Test Syllabus Compilation
        syllabus_path = test_dir / "syllabus.md"
        compile_syllabus(DEFAULT_SPEC, syllabus_path)
        assert syllabus_path.exists(), "syllabus.md failed to generate."
        assert syllabus_path.stat().st_size > 0, "syllabus.md is empty."
        print("[+] Course Syllabus Markdown Compilation Passed.")

        # Test Manifest Telemetry
        manifest_path = test_dir / "manifest.json"
        compile_manifest(DEFAULT_SPEC, manifest_path)
        assert manifest_path.exists(), "manifest.json failed to generate."
        manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
        assert manifest_data["total_word_count"] > 0, "Word count telemetry is zero."
        print("[+] Telemetry Manifest JSON Compilation Passed.")

        print("\n[SUCCESS] All self-tests passed cleanly in an isolated temp directory ($0.00 cost).")


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-Agent eBook & Course Compiler CLI")
    parser.add_argument("--input", type=pathlib.Path, help="Path to input JSON specification file")
    parser.add_argument("--output-dir", type=pathlib.Path, default=pathlib.Path("./outputs/products/multi-agent-ebook-course-digital-product-factory"), help="Output directory")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test suite")

    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        sys.exit(0)

    # Load specification
    if args.input and args.input.exists():
        try:
            spec = json.loads(args.input.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[ERROR] Failed to parse input JSON: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print("[-] No input specification provided. Using default built-in flagship spec.")
        spec = DEFAULT_SPEC

    args.output_dir.mkdir(parents=True, exist_ok=True)

    ebook_out = args.output_dir / "ebook.html"
    syllabus_out = args.output_dir / "syllabus.md"
    manifest_out = args.output_dir / "manifest.json"

    print(f"[-] Compiling eBook to {ebook_out}...")
    compile_ebook(spec, ebook_out)

    print(f"[-] Compiling Syllabus to {syllabus_out}...")
    compile_syllabus(spec, syllabus_out)

    print(f"[-] Compiling Telemetry Manifest to {manifest_out}...")
    compile_manifest(spec, manifest_out)

    print(f"\n[SUCCESS] Digital product bundle successfully compiled in {args.output_dir}/ ($0.00 cost)")


if __name__ == "__main__":
    main()
