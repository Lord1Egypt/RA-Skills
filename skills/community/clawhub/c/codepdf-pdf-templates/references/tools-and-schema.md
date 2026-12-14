# CodePDF Stateless Template & Codegen Tools Reference

## Official HTTPS Endpoint

- **Stateless Streamable HTTP MCP (Unauthenticated):** `https://mcp.codepdf.dev` (alias: `https://codepdf.dev/api/mcp`)
- **Discovery Manifests:** `https://codepdf.dev/.well-known/mcp.json` and `https://codepdf.dev/.well-known/mcp/server-card.json`

## 3 Stateless Coding-Agent Tools

| Tool | Purpose | Key Parameters |
|---|---|---|
| `discover_templates` | **Gallery Discovery (Read-Only)**: Searches CodePDF's 100 built-in templates across 17 categories by natural-language `query`, `category`, or exact `slug`. Pass a matched `slug` as `templateSlug` to `create_template`. | `query?`, `category?`, `slug?`, `limit?` (default 8, max 100) |
| `create_template` | **1-Call Create (Stateless)**: Generates a PDF template AST (supporting Flexbox sections, tables, KPIs, QR/barcodes, Charts, SVG Vectors, Multi-Column layouts, Footnotes, watermarks/Bates numbering, and empty interactive AcroForm fields), infers `dataModel` + Draft 2020-12 `jsonSchema`, and compiles standalone code for any of 23 PDF libraries across 8 languages. Stores nothing on the server. | `documentType?`, `templateSlug?`, `layoutMode?`, `title?`, `subtitle?`, `companyName?`, `accentColor?`, `pills?`, `qrValue?`, `kpis?`, `pageSize?`, `orientation?`, `fields?`, `table?`, `tables?`, `sections?` (`chart`, `svgVector`, `multiColumn`, `footnote`/`footnotes`, `formFields`), `footnotes?`, `watermarkText?`, `batesPrefix?`, `footerText?`, `showPageNumbers?`, `disableBindings?`, `library?`, `techStack?`, `projectContext?`, `codeStructure?`, `folder?`, `templatePath?`, `codePath?`, `testsFolder?`, `includeTests?` |
| `edit_template` | **Edit or Bootstrap (Stateless)**: **Path A** updates an existing `.pdftemplate` (`inspectOnly: true` or incremental/surgical AST `edits`) and regenerates project-aligned code + `jsonSchema`. **Path B** (`sourceMode: "from_existing_code"`) bootstraps a `.pdftemplate` + updated code from an existing PDF layout specification. Stores nothing on the server, but passing `existingPdftemplate` or extracted layouts over HTTP transmits those contents to `codepdf.dev` for stateless processing — warn the user, advise redacting sensitive text, and obtain explicit consent first. | `sourceMode?`, `inspectOnly?`, `templatePath? \| existingPdftemplate?`, `sourceCodePath?`, `library?`, `techStack?`, `projectContext?`, `codeStructure?`, `title?`, `subtitle?`, `accentColor?`, `fields?`, `table?`, `tables?`, `sections?`, `removeSectionHeadings?`, `removeComponentIds?`, `edits?`, `folder?`, `codePath?`, `testsFolder?` |

## Read-Only Catalog Resources

- `codepdf://templates/catalog` (`application/json`) — 100-template gallery catalog.
- `codepdf://libraries/matrix` (`application/json`) — 23-library capability & runtime compatibility matrix (`runsIn`, `supportedEnvironments`, `unsupportedEnvironments`, `caveats`, `frameworkRules`, plus `templateCreationStandards` for unsupported or greenfield workspaces).

## Static Local Fallback & Template Creation Standards

When a workspace's tech stack is missing or outside the 8 native languages, the agent selects the fallback `library` locally using these static rules:

| Workspace Case | Detected Signal | Local Static Standard Applied |
|---|---|---|
| **Native Match** | One of the 8 native languages / 23 PDF libraries | Pass the matched `library` ID from the 8-Language × 23-Library Selection Matrix. |
| **JVM / .NET Bridge** | `Kotlin`, `Scala` (`build.sbt`), `Groovy`, `Clojure` / `F#` (`*.fsproj`), `VB.NET` (`*.vbproj`) | Pass `library: "pdfbox"` (JVM interop) or `library: "questpdf"` (.NET CLR interop). |
| **Unsupported Language** | `Elixir` (`mix.exs`), `Swift` (`Package.swift`), `Dart/Flutter` (`pubspec.yaml`), `C/C++` (`CMakeLists.txt`), `Zig`, `R` | Pass `library: "html"` (Portable HTML5 + `@page` Print CSS) + `templates/<slug>.pdftemplate` + Draft 2020-12 `jsonSchema` (render via host HTML/Print engine or optional Go `gpdf` / Rust `printpdf` sidecar). |
| **Greenfield / No Stack** | Empty workspace with no manifests and no language specified | Pass `library: "pdf-lib"` (pure zero-native-dependency JS/TS) + `templates/<slug>.pdftemplate` + `layoutMode: "flow"` (`A4`/`LETTER`, 40pt margins, `camelCase` `{{var}}` bindings, empty AcroForms, separate `tests/pdf/`). |

## Template Specification Example (`create_template`)

```json
{
  "documentType": "report",
  "layoutMode": "flow",
  "library": "react-pdf-renderer",
  "techStack": {
    "runtime": "Node.js",
    "framework": "next",
    "environment": "node-server"
  },
  "folder": "templates",
  "companyName": "NORTHSTAR ANALYTICS",
  "title": "Q4 Architecture & Reliability Review — {{quarter}}",
  "subtitle": "Prepared for Engineering Leadership · {{reportDate}}",
  "accentColor": "#1e3a8a",
  "pageSize": "A4",
  "orientation": "portrait",
  "pills": ["Production", "Multi-Region", "ISO-27001"],
  "qrValue": "https://example.com/reports/q4-review",
  "kpis": [
    { "label": "Availability", "value": "{{uptime}}", "subtext": "+0.04% QoQ" },
    { "label": "P95 Latency", "value": "{{p95Latency}}", "subtext": "Edge PoPs" },
    { "label": "Deployments", "value": "{{deployments}}", "subtext": "Zero rollbacks" }
  ],
  "fields": [
    { "name": "quarter", "label": "Quarter", "type": "string", "sampleValue": "Q4 2026" },
    { "name": "reportDate", "label": "Report Date", "type": "string", "sampleValue": "2026-12-12" },
    { "name": "uptime", "label": "Availability", "type": "string", "sampleValue": "99.98%" },
    { "name": "p95Latency", "label": "P95 Latency", "type": "string", "sampleValue": "38 ms" },
    { "name": "deployments", "label": "Deployments", "type": "number", "sampleValue": "412" }
  ],
  "sections": [
    {
      "heading": "Executive Summary",
      "body": "All core services met quarterly SLA targets. Literal template syntax is escaped as \\{{variable}}.",
      "chart": {
        "chartType": "bar",
        "title": "Regional Throughput",
        "arrayFieldName": "regionalThroughput"
      },
      "bullets": ["Automated failover validated across 3 regions", "Zero P0 incidents"],
      "footnote": {
        "marker": "1",
        "content": "Verified telemetry summary for {{quarter}}."
      }
    }
  ],
  "footerText": "Northstar Analytics — Engineering Report",
  "showPageNumbers": true
}
```
