# DFP-Skill (Digital Finance Presentation Skill)

> **SAP Enterprise Ultra-Wide Presentation Generator | Data-Driven, AI-Empowered**
>
> **Author**: Wang Dongjie, CGMA/AICPA&CIMA, © 2026
>
> **Version**: 7.0 (4:1 Stage Deck + Faithful Render + Erase-And-Overlay Editable Text) | **Platform**: Cross-Platform (PPTX) + macOS (Keynote MCP)

---

## Overview

**DFP-Skill** provides a **dual-engine architecture** for professional presentations:

| Engine | Output | Platform | Key Features |
|--------|--------|----------|--------------|
| **PPTX Engine** | .pptx | Cross-Platform | Rich templates, design guides |
| **Keynote MCP Engine** | .key | macOS | Magic Move, presenter mode, animations |

## What's New in v7.0

- **覆盖式可编辑版 (v7.0)**: 擦除原图镂空字→原位叠加可见苹方文字，改字真正生效（不再只定位）。纯色底填色零瑕疵，复杂底用 cv2.inpaint 修复笔画；8章481页3593文本框全部可见且可编辑
- **透明定位层 (v6.9)**: 还原版整页背景 + 透明文字框，视觉100%不变、仅供编辑定位
- **全量像素级还原 (v6.8)**: 原版每页渲染为2400×600图铺满，页数与原版一致（8章481页）
- **OCR金句校对 (v6.7)** + **原版设计DNA智能规划 (v6.6)** + **双模式舞台管线 (v6.4)**

```bash
# v7.0 覆盖式可编辑版（需 opencv-python-headless）
python3 dna/cover_editable.py --clean       # 全量481页
```

## What's New in v6.2

- **内容架构纪律 (v6.2)**: 481页全文识别实测——页型分布(金句53%/图示20%/转场14%/数据11%)、极低密度纪律(中位37字/页)、情绪时间线叙事法；color_schemes.json v3.1 新增 content_architecture 块

## What's New in v6.1

**4:1 舞台LED大屏方法论**（逆向自刘润年度演讲2026《进化的力量》8份分章幻灯实测）：

- 画布 **7680×1920 (4:1)**，PPT 画布 30×7.5in
- **双模式版式**：1:1 方形安全区(左1/4) + 抠像绿幕扩展区(右3/4)，或 4:1 全出血
- **分章换色系统**：同一版式骨架，每章专属强调色（琥珀金/深青/宝蓝蜜桃/炭火红/纯黑/皇家紫/大地棕/木纹金）
- **构图纪律**：垂直居中、无页面家具、巨型数字(占安全区高22%-35%)+来源脚注、标题即图形
- 新样式 `stage-evolution` + 新参数 `--aspect-ratio stage-4x1`

```bash
python3 scripts/generate_presentation.py --topic "年度演讲" \
    --style stage-evolution --aspect-ratio stage-4x1 --output output/stage.pptx
```

---

## SAP Digital Finance Methodology (v6.0 Core)

### 数智财务世界的认知与改变

DFP-Skill v6.0 integrates SAP's **51-year enterprise technology evolution**:

| Era | Technology | Key Innovation |
|-----|------------|----------------|
| **1972-1990s** | ERP Foundation | Real-time financial accounting |
| **2000s** | Business Suite | Integrated business processes |
| **2010s** | HANA Platform | Real-time analytics |
| **2023+** | **Business AI** | Generative AI, Joule assistant |

### Key Concepts

| Concept | Description | Application |
|---------|-------------|-------------|
| **Joule** | SAP生成式AI数字助手 | AI-driven financial analysis |
| **RPA** | 93.75%效率提升案例 | Invoice verification automation |
| **ESG碳资产** | 碳数据→碳资产→碳资本 | Carbon-finance integration |
| **四大能力** | 利润/收入/资金/应收 | 穿透分析框架 |

---

## Keynote Professional Advantages (v5.0)

### 🖥️ Screen Adaptation
- Ultra-wide 3:1 (3200×1080) for enterprise summits
- Auto-fit to current display
- Retina optimization

### 🎬 Animation Effects
- **Magic Move** ⭐ - Unique to Keynote
- 60fps smooth transitions
- GPU-accelerated rendering

### 🎨 Design Superiority
- 40+ built-in themes
- Smart layout guides
- Professional aesthetics

### ⚡ Stability
- Native AppleScript integration
- No third-party dependencies
- Comprehensive error handling

### 🌟 Visual Rendering
- Core Animation + Metal engine
- Retina display native support
- Broadcast-quality output

### 🚀 Performance
- 2s startup time
- <0.1s slide transitions
- Low memory footprint

### ✨ Font Rendering
- PingFang SC (Chinese) + SF Pro (English)
- Retina-optimized clarity
- Perfect multi-language mixing

### 📽️ Professional Presentation
- Presenter mode with timer
- Video export (MOV) with animations
- Auto-play support

---

## Quick Start

### PPTX Engine (Cross-Platform)
```bash
pip install python-pptx
python3 scripts/generate_presentation.py --style digital-finance
```

### Keynote MCP Engine (macOS)
```bash
pip install "mcp[cli]"
python3 keynote-mcp-server/quickstart.py --test
```

---

## 5 Presentation Styles

| Style | Features | Use Case |
|-------|----------|----------|
| **Digital-Finance** ⭐ | Deep blue→red gradient + gold accents | Enterprise summits, valuation reports |
| **Classic** | Pure black + minimalist | Product launches |
| **Tech** | Neon accents + futuristic | AI/tech summits |
| **Brand** | White + brand colors | Brand upgrades |
| **Feature** | Light gray + comparisons | Technical specs |

---

## Report Templates (v6.0)

| Template | Slides | Content |
|----------|--------|---------|
| **Valuation Report** | 13 | Company valuation analysis |
| **数智财务转型报告** ⭐ | 15 | SAP methodology, Business AI, Joule |
| **ESG碳资产管理报告** ⭐ | 10 | 碳数据→碳资产→碳资本 |
| **RPA效率提升案例** ⭐ | 8 | 93.75% efficiency improvement |

---

## MCP Tools (35+)

| Category | Key Tools |
|----------|-----------|
| **Document** | `keynote_create`, `keynote_create_valuation_report` |
| **数智财务** ⭐ | `keynote_create_digital_finance_report` |
| **ESG报告** ⭐ | `keynote_create_esg_report` |
| **RPA案例** ⭐ | `keynote_create_rpa_case_report` |
| **Animation** | `keynote_set_magic_move` ⭐, `keynote_set_transition` |
| **Font** | `keynote_apply_font_style` ⭐ |
| **Presentation** | `keynote_start_presenter_mode` ⭐, `keynote_export` |

---

## Directory

```
DFP-Skill/
├── scripts/           # PPTX Engine
├── templates/         # Design guides
├── keynote-mcp-server/ # Keynote MCP Engine
└── output/            # Generated files
```

---

## License

**Author**: Wang Dongjie, CGMA/AICPA&CIMA, © 2026
**License**: Personal and internal enterprise use only

---

**Get Started**: `python3 scripts/generate_presentation.py --style digital-finance --aspect-ratio ultra-wide`