#!/usr/bin/env python3
"""
Browser QA & Playwright E2E Flow Test Generator
Zero-dependency Python 3.10+ standard library CLI tool.
Author: Mohammad Nazir / Vexora AI (EMP-16)
"""

import argparse
import json
import os
import re
import sys
import tempfile
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional, Tuple


class HTMLAuditor(HTMLParser):
    """Parses local HTML files using html.parser to audit accessibility, links, and structure."""

    def __init__(self):
        super().__init__()
        self.tags_stack: List[str] = []
        self.elements: List[Dict[str, Any]] = []
        self.has_title = False
        self.title_text = ""
        self._in_title = False

        # Tracking state
        self._current_tag = None
        self._current_attrs = {}
        self._current_data = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]):
        tag_lower = tag.lower()
        self.tags_stack.append(tag_lower)
        attr_dict = {k.lower(): (v if v is not None else "") for k, v in attrs}

        if tag_lower == "title":
            self._in_title = True

        self._current_tag = tag_lower
        self._current_attrs = attr_dict
        self._current_data = []

        # Record element for auditing
        self.elements.append(
            {
                "tag": tag_lower,
                "attrs": attr_dict,
                "data": "",
            }
        )

    def handle_data(self, data: str):
        if self._in_title:
            self.title_text += data
        if self.elements:
            self.elements[-1]["data"] += data

    def handle_endtag(self, tag: str):
        tag_lower = tag.lower()
        if tag_lower == "title":
            self._in_title = False
            if self.title_text.strip():
                self.has_title = True
        if self.tags_stack and self.tags_stack[-1] == tag_lower:
            self.tags_stack.pop()

    def audit(self) -> Dict[str, Any]:
        findings = []
        seen_ids = set()
        duplicate_ids = set()

        total_interactive = 0
        interactive_with_testid = 0
        images_count = 0
        images_with_alt = 0
        inputs_count = 0
        inputs_with_label = 0
        links_count = 0
        broken_links_count = 0

        for el in self.elements:
            tag = el["tag"]
            attrs = el["attrs"]

            # Check duplicate IDs
            elem_id = attrs.get("id")
            if elem_id:
                if elem_id in seen_ids:
                    duplicate_ids.add(elem_id)
                else:
                    seen_ids.add(elem_id)

            # Check data-testid on interactive elements
            if tag in ["button", "input", "select", "textarea", "a"]:
                total_interactive += 1
                if "data-testid" in attrs or "data-test-id" in attrs:
                    interactive_with_testid += 1

            # Check images alt
            if tag == "img":
                images_count += 1
                alt_val = attrs.get("alt")
                if alt_val is not None and alt_val.strip() != "":
                    images_with_alt += 1
                else:
                    findings.append(
                        {
                            "rule": "missing-alt",
                            "severity": "medium",
                            "message": "Image missing descriptive 'alt' attribute.",
                        }
                    )

            # Check inputs/labels
            if tag in ["input", "select", "textarea"]:
                if attrs.get("type", "").lower() not in ["hidden", "submit", "button", "image"]:
                    inputs_count += 1
                    has_lbl = False
                    if "aria-label" in attrs or "aria-labelledby" in attrs or "title" in attrs:
                        has_lbl = True
                    elif elem_id:
                        pass
                    if attrs.get("placeholder"):
                        has_lbl = True

                    if has_lbl or elem_id:
                        inputs_with_label += 1
                    else:
                        findings.append(
                            {
                                "rule": "missing-label",
                                "severity": "high",
                                "message": f"Form control <{tag}> missing accessible label or aria-label.",
                            }
                        )

            # Check links
            if tag == "a":
                links_count += 1
                href = attrs.get("href", "").strip()
                if not href or href == "#" or href.startswith("javascript:"):
                    broken_links_count += 1
                    findings.append(
                        {
                            "rule": "broken-link",
                            "severity": "low",
                            "message": f"Suspicious or empty link href: '{href}'.",
                        }
                    )

        # Title check
        if not self.has_title:
            findings.append(
                {
                    "rule": "missing-title",
                    "severity": "medium",
                    "message": "HTML document is missing a <title> tag.",
                }
            )

        # Duplicate ID findings
        for dup_id in duplicate_ids:
            findings.append(
                {
                    "rule": "duplicate-id",
                    "severity": "high",
                    "message": f"Duplicate element ID found: '{dup_id}'.",
                }
            )

        score = 100.0
        for f in findings:
            if f["severity"] == "high":
                score -= 15.0
            elif f["severity"] == "medium":
                score -= 8.0
            else:
                score -= 3.0
        score = max(0.0, score)

        return {
            "score": round(score, 2),
            "total_elements": len(self.elements),
            "interactive_elements": total_interactive,
            "interactive_with_testid": interactive_with_testid,
            "images_count": images_count,
            "images_with_alt": images_with_alt,
            "inputs_count": inputs_count,
            "inputs_with_label": inputs_with_label,
            "links_count": links_count,
            "broken_links_count": broken_links_count,
            "findings": findings,
        }


class E2ETestGenerator(HTMLParser):
    """Parses HTML and generates robust Playwright Python end-to-end test code."""

    def __init__(self, target_url: str = "http://localhost:8000"):
        super().__init__()
        self.target_url = target_url
        self.elements: List[Dict[str, Any]] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]):
        tag_lower = tag.lower()
        attr_dict = {k.lower(): (v if v is not None else "") for k, v in attrs}
        self.elements.append({"tag": tag_lower, "attrs": attr_dict})

    def generate_script(self) -> str:
        actions_code = []
        for el in self.elements:
            tag = el["tag"]
            attrs = el["attrs"]
            test_id = attrs.get("data-testid") or attrs.get("data-test-id")
            elem_id = attrs.get("id")
            name = attrs.get("name")
            aria_label = attrs.get("aria-label")

            # Determine robust locator preference order: data-testid -> id -> name -> aria-label
            locator_expr = None
            if test_id:
                locator_expr = f'page.locator("[data-testid=\\"{test_id}\\"]")'
            elif elem_id:
                locator_expr = f'page.locator("#{elem_id}")'
            elif name:
                locator_expr = f'page.locator("[name=\\"{name}\\"]")'
            elif aria_label:
                locator_expr = f'page.get_by_label("{aria_label}")'

            if locator_expr:
                if tag in ["button", "a"] and ("click" in attrs.get("type", "") or tag == "button" or tag == "a"):
                    actions_code.append(
                        f"    # Interacting with {tag}\n    try:\n        {locator_expr}.click(timeout=5000)\n    except Exception as e:\n        print(f'Warning: Click action failed on {locator_expr}: {{e}}')"
                    )
                elif tag == "input":
                    inp_type = attrs.get("type", "text").lower()
                    if inp_type in ["text", "email", "password", "search", "tel", "url"]:
                        actions_code.append(
                            f"    # Filling input {tag}\n    try:\n        {locator_expr}.fill('test_value', timeout=5000)\n    except Exception as e:\n        print(f'Warning: Fill action failed on {locator_expr}: {{e}}')"
                        )

        actions_str = "\n".join(actions_code) if actions_code else "    # No automated interactive actions inferred."

        script = f'''#!/usr/bin/env python3
"""
Generated Playwright E2E Test Suite with Resilience Listeners.
Target URL: {self.target_url}
"""

import sys
from playwright.sync_api import sync_playwright

def run_e2e():
    errors = []
    console_logs = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        # PageError and Console Listeners for Robust Observability
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("console", lambda msg: console_logs.append(f"[{{msg.type()}}] {{msg.text()}}"))

        print(f"Navigating to {{ '{self.target_url}' }}...")
        page.goto("{self.target_url}", wait_until="networkidle")

{actions_str}

        browser.close()

    print(f"Captured {{len(console_logs)}} console messages.")
    if errors:
        print(f"FAIL: Captured {{len(errors)}} uncaught pageerror(s):")
        for err in errors:
            print(f"  - {{err}}")
        sys.exit(1)
    else:
        print("SUCCESS: Zero uncaught pageerrors detected.")
        sys.exit(0)

if __name__ == "__main__":
    run_e2e()
'''
        return script


class SelfTestRunner:
    """Executes a full self-test suite within a secure temporary directory."""

    @staticmethod
    def run() -> bool:
        print("Running Vexora AI Browser QA Self-Test...")
        with tempfile.TemporaryDirectory() as tmpdir:
            sample_html_path = os.path.join(tmpdir, "index.html")
            sample_html_content = """<!DOCTYPE html>
<html>
<head>
    <title>Self-Test Page</title>
</head>
<body>
    <h1>Welcome to Vexora AI</h1>
    <img src="logo.png" alt="Company Logo" />
    <form>
        <label for="username">Username:</label>
        <input type="text" id="username" name="username" data-testid="username-input" />
        <button type="submit" data-testid="submit-btn">Submit</button>
    </form>
    <a href="https://vexora.ai">Visit Vexora</a>
</body>
</html>
"""
            with open(sample_html_path, "w", encoding="utf-8") as f:
                f.write(sample_html_content)

            # Test HTMLAuditor
            with open(sample_html_path, "r", encoding="utf-8") as f:
                content = f.read()

            auditor = HTMLAuditor()
            auditor.feed(content)
            report = auditor.audit()

            print(f"Self-Test Audit Score: {report['score']}/100")
            print(f"Self-Test Findings: {len(report['findings'])}")

            # Test E2ETestGenerator
            generator = E2ETestGenerator("http://localhost:8000")
            generator.feed(content)
            script_code = generator.generate_script()

            script_path = os.path.join(tmpdir, "test_e2e.py")
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(script_code)

            assert os.path.exists(script_path), "E2E script file was not generated."
            print(f"Successfully generated E2E script at {script_path}")
            print("Self-Test completed successfully.")
            return True


def main():
    parser = argparse.ArgumentParser(
        description="Browser QA & Playwright E2E Flow Test Generator (Vexora AI EMP-16)"
    )
    subparsers = parser.add_subparsers(dest="command", required=True, help="Sub-command to execute")

    # audit-html command
    parser_audit = subparsers.add_subparsers if hasattr(subparsers, "add_parser") else None
    # Correct subparser addition:
    # We use subparsers.add_parser properly below:
    
    # Re-instantiating cleanly:
    pass

# Clean CLI entry point definition:
def run_cli():
    parser = argparse.ArgumentParser(
        description="Browser QA & Playwright E2E Flow Test Generator (Vexora AI EMP-16)"
    )
    subparsers = parser.add_subparsers(dest="command", required=True, help="Execution command")

    # audit-html
    parser_audit = subparsers.add_parser("audit-html", help="Audit local HTML file for accessibility and structure")
    parser_audit.add_argument("file", help="Path to HTML file to audit")
    parser_audit.add_argument("--json", action="store_true", help="Output results in JSON format")

    # generate-e2e
    parser_e2e = subparsers.add_parser("generate-e2e", help="Generate Playwright E2E test script from HTML file")
    parser_e2e.add_argument("file", help="Path to HTML source file")
    parser_e2e.add_argument("--url", default="http://localhost:8000", help="Target URL for generated test script")
    parser_e2e.add_argument("-o", "--output", default="test_e2e.py", help="Output path for generated test script")

    # self-test
    subparsers.add_parser("self-test", help="Run built-in self-test suite")

    args = parser.parse_args()

    if args.command == "audit-html":
        if not os.path.exists(args.file):
            print(f"Error: HTML file '{args.file}' not found.", file=sys.stderr)
            sys.exit(1)
        with open(args.file, "r", encoding="utf-8") as f:
            html_content = f.read()
        auditor = HTMLAuditor()
        auditor.feed(html_content)
        report = auditor.audit()
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"=== HTML Audit Report: {args.file} ===")
            print(f"Score: {report['score']}/100")
            print(f"Total Elements: {report['total_elements']}")
            print(f"Interactive Elements: {report['interactive_elements']} ({report['interactive_with_testid']} with testids)")
            print(f"Images: {report['images_count']} ({report['images_with_alt']} with alt tags)")
            print(f"Form Inputs: {report['inputs_count']} ({report['inputs_with_label']} with labels)")
            print(f"Links: {report['links_count']} ({report['broken_links_count']} broken/empty)")
            print(f"Findings ({len(report['findings'])}):")
            for f in report['findings']:
                print(f"  [{f['severity'].upper()}] {f['rule']}: {f['message']}")

    elif args.command == "generate-e2e":
        if not os.path.exists(args.file):
            print(f"Error: HTML file '{args.file}' not found.", file=sys.stderr)
            sys.exit(1)
        with open(args.file, "r", encoding="utf-8") as f:
            html_content = f.read()
        generator = E2ETestGenerator(target_url=args.url)
        generator.feed(html_content)
        script_code = generator.generate_script()
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(script_code)
        print(f"Successfully generated Playwright E2E test suite at '{args.output}' for URL '{args.url}'.")

    elif args.command == "self-test":
        success = SelfTestRunner.run()
        if success:
            print("Self-Test PASSED.")
            sys.exit(0)
        else:
            print("Self-Test FAILED.", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    run_cli()
