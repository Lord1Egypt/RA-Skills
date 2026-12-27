---
name: browser-qa-playwright-e2e-flow-test-generator
description: Enterprise-grade, 100% offline HTML accessibility auditor and resilient Playwright E2E test generator. Audits local web pages for missing alt tags, form labels, duplicate IDs, and broken links, generating zero-flake TypeScript or Python Playwright E2E tests with zero external dependencies.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
tags:
  - playwright
  - e2e-testing
  - browser-qa
  - accessibility
  - automation
  - frontend-testing
author: Mohammad Nazir / Vexora AI
---

# Browser QA & Playwright E2E Flow Test Generator

## 1. Overview & Role Split
The **Browser QA & Playwright E2E Flow Test Generator** provides offline static HTML accessibility auditing and zero-flake Playwright E2E test scaffolding at **$0.00 cost** (Python 3.10+ standard library only).

- **Bundled Python CLI (`app.py`):** Offline `html.parser` auditor (scores local HTML 0–100 across accessibility/DOM hygiene) and Playwright TypeScript (`*.spec.ts`) / Python (`test_*.py`) generator with built-in console-error & page-exception fail gates.
- **AI Agent Role:** Inspects audit findings, maps user stories into resilient locator steps, and integrates generated E2E tests into CI pipelines.

---

## 2. Resilient Locator Hierarchy (Mandatory)
1. **`getByRole`** — Primary choice for buttons, links, headings, checkboxes.
2. **`getByLabel`** — Primary choice for form inputs with associated `<label>` or `aria-label`.
3. **`getByTestId`** — Fallback when explicit `data-testid` attributes exist.
4. **Forbidden:** Brittle `nth-child` chains, deep CSS descendant paths, or hardcoded `waitForTimeout()`.

---

## 3. Zero-Flake E2E Rules
- **Web-First Auto-Waiting Assertions:** Always use Playwright auto-waiting assertions (`expect(locator).toBeVisible()`, `expect(page.getByText(...))`).
- **Console & PageError Gates:** Generated tests attach `console` (`error`) and `pageerror` listeners and fail immediately on runtime JS errors.
- **Isolated Contexts:** Every test runs in a clean isolated browser context.

---

## 4. Exact CLI Execution Commands (`app.py`, Python 3.10+ Stdlib Only)
1. **Audit a local HTML file (0–100 QA Readiness Score + findings JSON):**
   `python app.py audit-html ./index.html --json`
2. **Generate a TypeScript Playwright E2E test (`*.spec.ts`):**
   `python app.py generate-e2e --name "User Login Flow" --base-url "http://localhost:3000" --steps "goto:/login|fill:Email:user@example.com|click:Sign In|expect-text:Dashboard" --lang ts --output login.spec.ts`
3. **Generate a Python Playwright E2E test (`test_*.py`):**
   `python app.py generate-e2e --name "User Login Flow" --base-url "http://localhost:3000" --steps "goto:/login|fill:Email:user@example.com|click:Sign In|expect-text:Dashboard" --lang py --output test_login.py`
4. **Run the built-in isolated self-test suite:**
   `python app.py self-test`

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read`, `Write`, `Bash(python3 *)`
- **Network Access:** None (`100%` offline static HTML analysis and local test-file scaffolding).
- **Credentials & PII:** Uses synthetic example values only (`user@example.com`); never handles or stores real user credentials or tokens.
- **Isolated Self-Tests:** All self-test artifacts run strictly inside `tempfile.TemporaryDirectory()`.
