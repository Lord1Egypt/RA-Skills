# Designing TUIs

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![ClawHub](https://img.shields.io/badge/ClawHub-designing--tuis-blue.svg)](https://clawhub.ai/albert-lv/designing-tuis)

Turn a screenshot, sketch, or text description into a practical **Terminal User Interface (TUI)** and runnable framework code. Use it for welcome screens, dashboards, wizards, CLI launch screens, and lazygit/k9s/btop-style layouts.

## Install for OpenClaw

```bash
clawhub install @albert-lv/designing-tuis
```

Then give your agent a request such as:

> Replicate this terminal dashboard screenshot in Bubble Tea. Use a 30% sidebar, keep the status bar fixed, and make the layout work at both 80×24 and 120×40.

The skill guides layout decomposition, responsive sizing, component selection, rendering stability, and screenshot comparison before generating code. It supports direct code generation and an optional `.tui` schema for versioned, multi-framework designs.

**Deliverables:** framework source files, a layout summary with proportions, responsive behavior, and an explicit preview/validation status. This repository is documentation-only; it does not bundle a renderer or exporter.

[View the skill on ClawHub](https://clawhub.ai/albert-lv/designing-tuis) · [Read the skill](./SKILL.md)

## What’s Inside

- `SKILL.md` — Primary skill entrypoint with the dual-route architecture, 3-phase decomposition protocol, proportion mechanism, comparison/iteration protocol, and accuracy expectations.
- `references/components-cheatsheet.md` — Component defaults, visual signatures, and disambiguation rules.
- `references/layout-inference-rules.md` — Layout direction, component identification, spacing, proportion, border, and color inference rules.
- `references/color-accessibility.md` — WCAG color standards, color-blind safe palettes (Okabe-Ito, IBM), contrast requirements, and TUI-specific accessibility guidelines.
- `references/schema-to-code-mapping.md` — `.tui` Schema → framework code (BubbleTea / Ink / Textual) conversion reference.
- `references/known-quirks.md` — tui-studio pitfalls and workarounds.
- `references/workflow-examples.md` — Dual-route workflow walkthroughs with 3-phase protocol examples.

## Quick Start

1. Read [`SKILL.md`](./SKILL.md) for the overall protocol.
2. Refer to [`references/components-cheatsheet.md`](./references/components-cheatsheet.md) when interpreting UI screenshots.
3. Use [`references/schema-to-code-mapping.md`](./references/schema-to-code-mapping.md) to turn `.tui` schemas into framework code.

## Supported Frameworks

- [Bubble Tea](https://github.com/charmbracelet/bubbletea) (Go)
- [Ink](https://github.com/vadimdemedes/ink) (React / Node.js)
- [Textual](https://github.com/Textualize/textual) (Python)
- [Ratatui](https://github.com/ratatui/ratatui) (Rust)

## Contributing

Suggestions for new components, framework mappings, or workflow examples are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

If the skill saves you time, you can [star it on ClawHub](https://clawhub.ai/albert-lv/designing-tuis) or [star this repository](https://github.com/albert-lv/designing-tuis).

## License

This project is licensed under the [MIT License](LICENSE).

## Keywords

`tui` `terminal-user-interface` `design-to-code` `screenshot-to-code` `bubble-tea` `ink` `textual` `ratatui` `cli` `ui-design` `accessibility` `wcag` `schema` `skill`
