# CodePDF 23 Supported PDF Libraries Across 8 Runtimes

> Auto-synced from CodePDF's library hub data (`src/data/libraryCompatibility.json`) by `scripts/sync-library-compatibility.mjs`.

Pass the exact `library` ID to `create_template` or `edit_template` — or omit `library` and pass `techStack: { runtime, framework, environment, dependencies }` (auto-detected locally in `stdio` mode) to let CodePDF choose automatically based on runtime, framework, and execution-environment compatibility. You can also read the live `codepdf://libraries/matrix` MCP resource.

## Critical Framework & Environment Selection Rules

Always determine **where** PDF generation executes (`techStack.environment`) — especially in full-stack frameworks:

- **Next.js Client-Side (`'use client'`, `environment: "browser"`):** Do **NOT** use `react-pdf-renderer` (SSR and Turbopack frequently break `PDFViewer`/`PDFDownloadLink`). Use **`pdf-lib`** (recommended default) or **`jspdf`**.
- **Next.js Server-Side (Route Handler / Server Action, `environment: "node-server"`):** `react-pdf-renderer` works cleanly with `renderToBuffer()` / `renderToStream()` when `serverExternalPackages: ['@react-pdf/renderer']` is added to `next.config`. `pdf-lib`, `pdfmake`, and `pdfkit-node` also work server-side.
- **Cloudflare Workers / Vercel Edge / Deno Deploy (`environment: "serverless-edge"`):** Use **`pdf-lib`** (100% pure JS/TS, zero Node streams or native binaries). Avoid `react-pdf-renderer`, `pdfkit-node`, `puppeteer`, and `playwright`.
- **Python Serverless / AWS Lambda (`environment: "serverless-edge"`):** Use **`reportlab`** (pure pip wheels) or **`fpdf2`** (100% pure Python). Avoid `weasyprint` unless native Pango/Cairo/GDK-PixBuf OS layers are installed.
- **Blazor WebAssembly (`framework: "blazor"`, `environment: "browser"`):** `questpdf` requires native SkiaSharp and runs on .NET servers/desktops only — generate PDFs on an ASP.NET Core backend endpoint or call `pdf-lib` via JS interop.
- **Editing / Merging Existing PDFs or Fillable AcroForms:** Prefer `pdf-lib` (JS/TS), `pdfbox` (Java), or `lopdf` (Rust).

## All 23 Libraries & Primary Caveats

| Runtime | Library ID | Engine Type | Multi-Page Flow | Runs In | Primary Caveat |
|---|---|---|---|---|---|
| **Node.js / JS / TS** | `react-pdf-renderer` | Native Flexbox | Yes | Node.js (incl. Next.js Route Handlers), React SPAs (Vite) | Next.js App Router: Avoid using @react-pdf/renderer on the client side in Next.js — SSR and Turbopack frequently break PDFViewer/PDFDownloadLink. Render PDFs server-side inside a Route Handler with renderToBuffer() and add serverExternalPackages: ['@react-pdf/renderer'] to next.config. |
| Node.js / JS / TS | `pdf-lib` | Coordinate / Object Editor | No | Browser, Node.js, Deno, Bun, Cloudflare Workers | Coordinate-based engine: pdf-lib has no built-in Flexbox, HTML, or table layout engine; CodePDF emits coordinate math, text-wrapping, and vertical flow-shift helpers. |
| Node.js / JS / TS | `jspdf` | Coordinate Canvas | No | Browser (any framework or vanilla JS), Node.js | Coordinate-based engine: jsPDF does not perform automatic CSS/Flexbox reflow; CodePDF pre-calculates point coordinates and emits pagination loops for repeating rows. |
| Node.js / JS / TS | `pdfmake` | Declarative JSON Flow | Yes | Node.js (PdfPrinter), Browser (vfs_fonts.js) | Different font setup in Browser vs. Node.js: Browsers require a virtual file system bundle (vfs_fonts.js), whereas Node.js uses PdfPrinter(fonts) with filesystem .ttf paths. |
| Node.js / JS / TS | `pdfkit-node` | Coordinate Stream | No | Node.js Server (Express, Fastify, NestJS, Lambda) | Node.js server-only: Relies on Node streams and filesystem APIs — not supported in Cloudflare Workers/Edge runtimes, and browser builds require heavy bundler polyfills. |
| Node.js / JS / TS | `html` | HTML / CSS Paged | Yes | Any HTML-to-PDF renderer (Browser print, Gotenberg, Chromium, WeasyPrint) | Markup only — brings no renderer: Pair the exported HTML with a print engine (browser window.print(), Puppeteer/Playwright, Gotenberg, WeasyPrint, or PrinceXML). |
| Node.js / JS / TS | `puppeteer` | Headless Chromium | Yes | Node.js Server / Docker / Cloud Run | Server-only with heavy Chromium footprint: Requires a ~300–400 MB headless Chrome binary, 263 MB RAM, and 1.35s warm PDF render on 19 pages (plus ~0.8–1.2s if launching Chrome cold per request); reuse a warm browser instance in production. |
| Node.js / JS / TS | `playwright` | Headless Chromium | Yes | Node.js Server / Docker / CI Pipelines | Chromium-only PDF API: Playwright's page.pdf() works only in headless Chromium (not Firefox or WebKit) and requires installing the Chromium browser binary via your project's pinned Playwright CLI (playwright install chromium). |
| **Python** | `reportlab` | Canvas / Platypus | Yes | Python 3 (Django, FastAPI, Flask, Celery, Lambda) | Bottom-left coordinate origin: ReportLab's canvas draws from the bottom-left corner in points; CodePDF flips top-left canvas coordinates and emits row-shift helpers automatically. |
| Python | `weasyprint` | HTML / CSS Paged | Yes | Python 3 Server / Docker (requires native Pango/Cairo OS libs) | Requires native OS libraries: Depends on Pango, Cairo, and GDK-PixBuf at the OS level — straightforward in Debian/Ubuntu Docker images, but requires extra setup on Windows, macOS (Homebrew), or AWS Lambda layers. |
| Python | `fpdf2` | Coordinate Canvas | No | Python 3 (AWS Lambda, FastAPI, Flask, Pyodide) | Coordinate-based engine: Uses explicit set_xy/multi_cell point positioning rather than HTML/CSS reflow; CodePDF emits cursor-offset loops for repeating tables. |
| Python | `xhtml2pdf` | HTML → ReportLab | Yes | Python 3 (Django, FastAPI, Flask — pip-only) | Strict CSS 2.1 subset: xhtml2pdf's pisa parser does not support modern CSS Grid or full Flexbox; stick to tables and simple block layouts (or switch to WeasyPrint / ReportLab for complex layouts). |
| **PHP** | `dompdf` | HTML / CSS Flow | Yes | PHP 8+ (Laravel, Symfony, WordPress) | Incomplete CSS Flexbox & Grid: Dompdf's CSS engine is primarily CSS 2.1 with partial CSS3 — complex Flexbox/Grid layouts frequently misalign, so CodePDF emits Dompdf-tested positioning and table markup. |
| PHP | `tcpdf` | Coordinate Canvas | No | PHP 8+ (Laravel, Symfony, Magento, WHMCS) | Upstream maintenance status: tecnickcom/tcpdf is largely in maintenance mode (successor tc-lib-pdf is separate), though v6.7.x remains stable on PHP 8. |
| PHP | `fpdf-php` | Coordinate Canvas | No | PHP 8+ (Plain PHP, Laravel, Slim, Shared Hosting) | No native UTF-8 support: FPDF supports ISO-8859-1 / Windows-1252 only. Non-Latin scripts, € / special Unicode symbols, or multilingual invoices require TCPDF or tFPDF instead. |
| **.NET / C#** | `questpdf` | Native Skia Fluent Flow | Yes | .NET 8/9 Server & Desktop (ASP.NET Core, Azure Functions — not Blazor WASM) | Native SkiaSharp runtime required: QuestPDF relies on native Skia libraries; minimal Linux containers (Alpine/distroless) need the matching SkiaSharp native runtime dependencies installed. |
| **Go** | `gofpdf` | Coordinate Canvas | No | Go (net/http, Gin, Echo, Fiber, AWS Lambda, scratch Docker) | Upstream repo is archived: github.com/jung-kurt/gofpdf is in maintenance/archived mode. The exported API is drop-in compatible with the actively maintained MIT community fork github.com/go-pdf/fpdf. |
| Go | `gpdf` | Pure-Go Layout Engine | Yes | Go (net/http, Gin, Echo, Fiber, AWS Lambda, scratch Docker) | Go 1.22+ required & newer ecosystem: gpdf (v1.0.x, MIT) requires Go 1.22+ and has a smaller community footprint than older Go libraries, though it is actively maintained with zero external dependencies. |
| **Rust** | `printpdf` | Typed Op Canvas | No | Rust (Axum, Actix Web, Tokio, CLI) | Pin exact version (0.8 vs. 0.12 breaking change): printpdf 0.12 switched from the legacy layer API to typed Op vectors — match the version selected in CodePDF with your Cargo.toml. |
| Rust | `pdf-writer` | Low-Level Serializer | No | Rust (Axum, Actix Web, Tokio, WASM / Embedded) | Very low-level serializer: pdf-writer writes raw PDF objects, indirect Ref IDs, and content streams — there is no built-in layout engine, text shaping, or automatic font subsetting. |
| Rust | `lopdf` | Low-Level PDF DOM | No | Rust (Axum, Actix Web, CLI) | Raw PDF object & stream API: Operates directly on PDF dictionaries and PostScript-style operators (BT, Tf, Td, Tj, re) with no layout or text-shaping engine. |
| **Java** | `pdfbox` | Java Canvas / Editor | No | JVM (Spring Boot, Quarkus, Micronaut, Kotlin) | Breaking changes between 2.x and 3.x: PDFBox 3.0 replaced static PDType1Font constants with new PDType1Font(Standard14Fonts.FontName.*) and Loader.loadPDF() — match the version picker to your Maven/Gradle dependency. |
| **Ruby** | `prawn` | Ruby Vector DSL | No | Ruby 3 (Rails, Sinatra, Sidekiq, Hanami) | Built-in fonts are Windows-1252 only: Prawn raises Prawn::Errors::IncompatibleStringEncoding on UTF-8 characters outside Windows-1252 unless you register a TrueType font family via pdf.font_families.update(). |

## Runtime Aliases Accepted by `techStack.runtime`

- Node.js: `js`, `javascript`, `ts`, `typescript`, `node`, `nodejs`, `node.js`, `react`, `next`, `nextjs`
- Python: `py`, `python`, `python3`, `django`, `fastapi`, `flask`
- .NET / C#: `c#`, `csharp`, `dotnet`, `.net`, `cs`, `aspnet`, `blazor`
- Go / Rust / Ruby / PHP / Java: `go`, `golang`, `rs`, `rust`, `rb`, `ruby`, `rails`, `php`, `laravel`, `java`, `jvm`

## Full Per-Library Compatibility Notes & Caveats

- **`react-pdf-renderer`** *(Runs in: Node.js (incl. Next.js Route Handlers), React SPAs (Vite))*
  - Next.js App Router: Avoid using @react-pdf/renderer on the client side in Next.js — SSR and Turbopack frequently break PDFViewer/PDFDownloadLink. Render PDFs server-side inside a Route Handler with renderToBuffer() and add serverExternalPackages: ['@react-pdf/renderer'] to next.config.
  - Not HTML/CSS: Standard tags (<div>, <table>, <span>) and CSS Grid are unsupported; layouts must use Yoga Flexbox primitives.
  - Built-in fonts are limited to PDF Standard-14 (Helvetica, Times, Courier); register static .ttf/.otf/.woff files via Font.register() for custom typefaces or non-Latin text.
- **`pdf-lib`** *(Runs in: Browser, Node.js, Deno, Bun, Cloudflare Workers)*
  - Coordinate-based engine: pdf-lib has no built-in Flexbox, HTML, or table layout engine; CodePDF emits coordinate math, text-wrapping, and vertical flow-shift helpers.
  - Unicode & custom fonts: Built-in StandardFonts only support WinAnsi encoding. Install @pdf-lib/fontkit and call pdfDoc.embedFont(ttfBytes) for UTF-8 or custom fonts.
  - Low-level editing: Ideal when you also need to merge pages, stamp watermarks, or fill existing PDF forms in the same script.
- **`jspdf`** *(Runs in: Browser (any framework or vanilla JS), Node.js)*
  - Coordinate-based engine: jsPDF does not perform automatic CSS/Flexbox reflow; CodePDF pre-calculates point coordinates and emits pagination loops for repeating rows.
  - Custom fonts require Base64 TTF: .woff2 is unsupported. Custom or non-Latin fonts must be base64-encoded and registered via addFileToVFS() + addFont(), which increases browser bundle size.
  - Framework-agnostic: Runs in vanilla JS, React, Vue, Angular, Svelte, and Node.js without React or Chromium dependencies.
- **`pdfmake`** *(Runs in: Node.js (PdfPrinter), Browser (vfs_fonts.js))*
  - Different font setup in Browser vs. Node.js: Browsers require a virtual file system bundle (vfs_fonts.js), whereas Node.js uses PdfPrinter(fonts) with filesystem .ttf paths.
  - JSON tree, not HTML: Styling uses pdfmake's own style dictionaries and [left, top, right, bottom] margin arrays rather than CSS.
  - Client bundle size: Bundling pdfmake with full Roboto VFS fonts adds substantial weight to browser JS bundles; prefer Node.js server rendering for high-traffic web apps.
- **`pdfkit-node`** *(Runs in: Node.js Server (Express, Fastify, NestJS, Lambda))*
  - Node.js server-only: Relies on Node streams and filesystem APIs — not supported in Cloudflare Workers/Edge runtimes, and browser builds require heavy bundler polyfills.
  - Coordinate-based streaming API: No built-in table or Flexbox layout engine; CodePDF generates vector table grids and manual page-break tracking.
  - Unicode & custom fonts: Built-in Helvetica/Times/Courier are WinAnsi-only; register local .ttf/.otf/.woff files via doc.registerFont() for non-Latin scripts.
- **`puppeteer`** *(Runs in: Node.js Server / Docker / Cloud Run)*
  - Server-only with heavy Chromium footprint: Requires a ~300–400 MB headless Chrome binary, 263 MB RAM, and 1.35s warm PDF render on 19 pages (plus ~0.8–1.2s if launching Chrome cold per request); reuse a warm browser instance in production.
  - Serverless / Docker setup: AWS Lambda and minimal Linux containers need system Chrome libraries or @sparticuz/chromium instead of the default Puppeteer binary.
  - Dynamic bindings use Mustache: Install npm install mustache when exporting templates with dynamic {{variable}} fields.
- **`playwright`** *(Runs in: Node.js Server / Docker / CI Pipelines)*
  - Chromium-only PDF API: Playwright's page.pdf() works only in headless Chromium (not Firefox or WebKit) and requires installing the Chromium browser binary via your project's pinned Playwright CLI (playwright install chromium).
  - Server-only: Requires OS browser dependencies in Docker (playwright install-deps chromium via your project's pinned Playwright CLI) and does not run in browsers or Edge Workers.
  - Dynamic bindings use Mustache: Install npm install mustache when exporting templates with dynamic {{variable}} fields.
- **`html`** *(Runs in: Any HTML-to-PDF renderer (Browser print, Gotenberg, Chromium, WeasyPrint))*
  - Markup only — brings no renderer: Pair the exported HTML with a print engine (browser window.print(), Puppeteer/Playwright, Gotenberg, WeasyPrint, or PrinceXML).
  - Avoid html2pdf.js if you need sharp selectable text: html2pdf.js rasterizes HTML via html2canvas into a JPEG/PNG inside the PDF, resulting in larger, non-searchable files.
  - Browser print dialogs vary: Users printing via Ctrl+P/Cmd+P must keep "Background graphics" enabled unless rendered headless with printBackground: true.
- **`reportlab`** *(Runs in: Python 3 (Django, FastAPI, Flask, Celery, Lambda))*
  - Bottom-left coordinate origin: ReportLab's canvas draws from the bottom-left corner in points; CodePDF flips top-left canvas coordinates and emits row-shift helpers automatically.
  - Unicode & custom fonts: Built-in Standard-14 fonts are Latin-1 only. Register a .ttf file via pdfmetrics.registerFont(TTFont(...)) for UTF-8 characters or custom brand fonts.
  - Canvas mode vs. Platypus: CodePDF emits explicit pdfgen.canvas drawing calls for pixel-accurate layout (1.5 ms single-page, 170 ms across 22 pages) rather than Platypus Flowables, with automatic page-break checks for dynamic tables.
- **`weasyprint`** *(Runs in: Python 3 Server / Docker (requires native Pango/Cairo OS libs))*
  - Requires native OS libraries: Depends on Pango, Cairo, and GDK-PixBuf at the OS level — straightforward in Debian/Ubuntu Docker images, but requires extra setup on Windows, macOS (Homebrew), or AWS Lambda layers.
  - Higher layout cost on multi-page overflow: Full CSS Paged Media typesetting took 144 ms on a 1-page invoice and 4.34s (1,059.8 KB PDF) on our dense 18-page 26-component overflow suite — slower and larger than direct Python writers like ReportLab (170 ms) or fpdf2 (389 ms).
  - Avoid multi-page vertical flex containers & set base_url: Deep vertical Flexbox containers can trigger costly min-content re-layouts across page breaks (CodePDF automatically converts column containers to block flow for WeasyPrint), and pass base_url='.' when loading local assets.
- **`fpdf2`** *(Runs in: Python 3 (AWS Lambda, FastAPI, Flask, Pyodide))*
  - Coordinate-based engine: Uses explicit set_xy/multi_cell point positioning rather than HTML/CSS reflow; CodePDF emits cursor-offset loops for repeating tables.
  - Unicode requires a TTF font: Built-in core fonts (Helvetica, Times, Courier) only support Latin-1 — call pdf.add_font() with a Unicode .ttf/.otf file for international text or symbols.
  - Weak copyleft license (LGPL-3.0): Fine for server-side/SaaS apps, but review LGPL obligations before distributing inside closed-source desktop binaries.
- **`xhtml2pdf`** *(Runs in: Python 3 (Django, FastAPI, Flask — pip-only))*
  - Strict CSS 2.1 subset: xhtml2pdf's pisa parser does not support modern CSS Grid or full Flexbox; stick to tables and simple block layouts (or switch to WeasyPrint / ReportLab for complex layouts).
  - Font format limit: Only local .ttf fonts are supported in @font-face — .woff and .woff2 web fonts fail in pisa.
  - HTML parsing overhead over ReportLab: Pure PDF generation took 61 ms single-page and 2.06s across 23 stress-test pages (139.0 KB PDF) — faster and smaller than WeasyPrint (4.34s / 1,059.8 KB), though slower than direct ReportLab canvas code (170 ms).
- **`dompdf`** *(Runs in: PHP 8+ (Laravel, Symfony, WordPress))*
  - Incomplete CSS Flexbox & Grid: Dompdf's CSS engine is primarily CSS 2.1 with partial CSS3 — complex Flexbox/Grid layouts frequently misalign, so CodePDF emits Dompdf-tested positioning and table markup.
  - Security & asset paths: Remote images/fonts are blocked unless isRemoteEnabled is true, and local font/image paths must sit inside Dompdf's configured chroot directory with a writable fontCache folder.
  - Memory & dynamic barcodes: Large multi-page HTML tables can hit PHP's default memory_limit; static barcodes are embedded as PNG data URIs, while dynamic runtime barcode encoding is better handled in TCPDF or with a PHP barcode package.
- **`tcpdf`** *(Runs in: PHP 8+ (Laravel, Symfony, Magento, WHMCS))*
  - Upstream maintenance status: tecnickcom/tcpdf is largely in maintenance mode (successor tc-lib-pdf is separate), though v6.7.x remains stable on PHP 8.
  - Writable font directory: Custom TTF conversion via TCPDF_FONTS::addTTFfont() requires a writable K_PATH_FONTS directory (pre-convert fonts at build time for read-only containers).
  - Coordinate-based engine & LGPL-3.0: Uses explicit SetXY/MultiCell coordinates rather than HTML/CSS reflow; fine for server/SaaS workloads, check LGPL terms if distributing closed-source PHP packages.
- **`fpdf-php`** *(Runs in: PHP 8+ (Plain PHP, Laravel, Slim, Shared Hosting))*
  - No native UTF-8 support: FPDF supports ISO-8859-1 / Windows-1252 only. Non-Latin scripts, € / special Unicode symbols, or multilingual invoices require TCPDF or tFPDF instead.
  - Custom font pre-compilation: TrueType fonts cannot be loaded directly at runtime — you must pre-generate .php and .z metric files using FPDF's MakeFont utility.
  - Coordinate-based engine: Uses explicit SetXY/MultiCell point positioning with no HTML/CSS parser.
- **`questpdf`** *(Runs in: .NET 8/9 Server & Desktop (ASP.NET Core, Azure Functions — not Blazor WASM))*
  - Native SkiaSharp runtime required: QuestPDF relies on native Skia libraries; minimal Linux containers (Alpine/distroless) need the matching SkiaSharp native runtime dependencies installed.
  - Commercial license threshold: Not MIT/OSI open source — the free Community license applies only below $1M USD annual gross revenue (and excludes publicly traded companies and government entities). Set QuestPDF.Settings.License accordingly.
  - Server/desktop .NET only: Runs headless on .NET servers and desktop apps, not inside Blazor WebAssembly in the browser.
- **`gofpdf`** *(Runs in: Go (net/http, Gin, Echo, Fiber, AWS Lambda, scratch Docker))*
  - Upstream repo is archived: github.com/jung-kurt/gofpdf is in maintenance/archived mode. The exported API is drop-in compatible with the actively maintained MIT community fork github.com/go-pdf/fpdf.
  - UTF-8 requires AddUTF8Font(): Built-in core fonts only cover Windows-1252/CP1252; load a .ttf font via pdf.AddUTF8Font() for full Unicode.
  - Coordinate-based API: Uses explicit SetXY/CellFormat positioning in top-left PDF points; check pdf.Error() after font or image calls because gofpdf accumulates errors silently.
- **`gpdf`** *(Runs in: Go (net/http, Gin, Echo, Fiber, AWS Lambda, scratch Docker))*
  - Go 1.22+ required & newer ecosystem: gpdf (v1.0.x, MIT) requires Go 1.22+ and has a smaller community footprint than older Go libraries, though it is actively maintained with zero external dependencies.
  - Stream compression & WinAnsi hook: gpdf's PDFRenderer writes uncompressed page content streams and omits /WinAnsiEncoding on Standard 14 Type1 fonts by default; CodePDF's generated code automatically attaches a pdf.Writer ObjectHook for Flate compression and full WinAnsi punctuation support.
  - AcroForm authoring via incremental update: gpdf natively flattens existing AcroForms rather than authoring new interactive widgets; CodePDF appends standards-compliant ISO 32000-1 AcroForm widgets cleanly when form components are present.
- **`printpdf`** *(Runs in: Rust (Axum, Actix Web, Tokio, CLI))*
  - Pin exact version (0.8 vs. 0.12 breaking change): printpdf 0.12 switched from the legacy layer API to typed Op vectors — match the version selected in CodePDF with your Cargo.toml.
  - Explicit Cargo image feature flags: Each image format is gated behind its own feature (--features "images png jpeg"); omitting a format causes runtime decode failures.
  - Ahead-of-time Cargo build vs. runtime speed: Initial cargo build --release takes several seconds, while pure PDF generation runs in 0.3 ms single-page and 44 ms across 22 pages (consider pdf-writer at 16 ms / 5.9 MB RAM for lowest footprint).
- **`pdf-writer`** *(Runs in: Rust (Axum, Actix Web, Tokio, WASM / Embedded))*
  - Very low-level serializer: pdf-writer writes raw PDF objects, indirect Ref IDs, and content streams — there is no built-in layout engine, text shaping, or automatic font subsetting.
  - Manual Unicode font embedding: Built-in Standard-14 fonts work with zero assets, but custom Unicode fonts require constructing Type0Font, CidFont, FontDescriptor, and FontFile2 streams (or pairing with subsetter/ttf-parser).
  - Best suited for fixed or structured high-throughput Rust services where ~1.6 MB RSS and zero runtime bloat matter most.
- **`lopdf`** *(Runs in: Rust (Axum, Actix Web, CLI))*
  - Raw PDF object & stream API: Operates directly on PDF dictionaries and PostScript-style operators (BT, Tf, Td, Tj, re) with no layout or text-shaping engine.
  - Manual Unicode fonts: Standard-14 fonts are WinAnsi-only; embedding UTF-8 TrueType fonts requires constructing Type0/CIDFont streams in /Resources/Font.
  - Best when you need to manipulate existing PDFs (merge, inspect, stamp) alongside generating pages in Rust.
- **`pdfbox`** *(Runs in: JVM (Spring Boot, Quarkus, Micronaut, Kotlin))*
  - Breaking changes between 2.x and 3.x: PDFBox 3.0 replaced static PDType1Font constants with new PDType1Font(Standard14Fonts.FontName.*) and Loader.loadPDF() — match the version picker to your Maven/Gradle dependency.
  - Unicode requires PDType0Font.load(): Built-in Standard-14 fonts throw IllegalArgumentException on unsupported Unicode characters (including some punctuation/currency glyphs); embed a .ttf font for full UTF-8.
  - Bottom-left coordinates & cold JVM startup: Uses explicit PDPageContentStream drawing from bottom-left points; JVM cold starts add latency in short-lived serverless functions.
- **`prawn`** *(Runs in: Ruby 3 (Rails, Sinatra, Sidekiq, Hanami))*
  - Built-in fonts are Windows-1252 only: Prawn raises Prawn::Errors::IncompatibleStringEncoding on UTF-8 characters outside Windows-1252 unless you register a TrueType font family via pdf.font_families.update().
  - Bottom-left coordinate system: Prawn draws from the bottom-left origin in points; CodePDF flips canvas coordinates and emits cursor offsets for dynamic loops without needing prawn-table.
  - Triple-licensed (Ruby License / GPL-2.0 / GPL-3.0): Proprietary commercial apps should elect the Ruby License terms.
