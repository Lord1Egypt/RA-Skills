---
name: web3-code-review-checklist
version: 1.0.1
description: "A structured review checklist for smart-contract and Web3 code changes: access control, value flows, oracle use, upgradeability. Use when reviewing a contract diff or preparing one for audit."
---

# Web3 Code Review Checklist

## Overview

A process checklist for human or agent reviewers of EVM code. It does not replace an audit; it makes sure the known-bad patterns get looked for, in order, every time.

## When to use

Before deploying a contract, before merging a value-moving change, or as the first pass before a professional audit.

## Workflow

1. **Map the value flows** — every path where assets enter, move, or leave; review each against its checks
2. **Access control pass** — every state-changing function: who can call it, and is that enforced or assumed?
3. **External calls** — reentrancy surfaces, unchecked return values, calls to user-supplied addresses
4. **Oracle and price inputs** — staleness checks, deviation bounds, single-source dependence
5. **Arithmetic and accounting** — rounding direction, fee accounting, share-price manipulation via donation
6. **Upgradeability** — initializer protection, storage layout drift, admin key custody
7. **Failure modes** — what happens when a dependency pauses, returns garbage, or runs out of liquidity

## Guardrails

- A checklist pass is not an audit and must never be described as one
- Flag anything you cannot verify rather than assuming it is safe
- Review the diff, not the reputation of the author

## Output format

A review report: per-section findings with severity, file/line references, and a clear ship / fix-first / needs-audit verdict.

---

Part of the Manteclaw free skill series. These workflow skills are free forever; Manteclaw's paid automation tools (runnable code, not just prompts) live at payhip.com/Manteclaw.
