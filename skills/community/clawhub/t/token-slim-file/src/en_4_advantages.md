# Advantages vs market alternatives

We do not claim higher raw percentages than vendor self-reports or single-stage paper numbers. Our advantage is **end-to-end verifiable fidelity**:

| Market route | Public figure (grade) | Market boundary | Our approach and advantage |
|---|---|---|---|
| One-click Markdown (MarkItDown / Pandoc) | up to 80% claimed (B, vendor) | Converts everything, no question filtering | Convert, then classify, denoise, take relevant sections, rank hits first |
| Token pruning (LLMLingua / Selective Context) | up to 20x / 50%, fidelity -0.038 (B / A paper) | Statistical deletion risks numbers, names, headers | Never rewrite text; structure-based selection with whitelist for conclusions, figures and actions |
| Retrieval-aware chunking (D-RAC paper) | 95.7% at chunk stage (B, paper) | Not end-to-end; needs models or index | Parse once, reuse many times; title tree, sheet list and slide outlines as zero-cost index |
| Layout reconstruction (Docling / MinerU / LlamaParse) | ParseBench 69.27-86.69 (B, benchmark) | Full rebuild; model deployment or per-page fees | Lightweight local unpack first; heavy layout only for scans and complex merges |

## Measured on our own real samples (single source of truth)

10 real samples, 8 measured formats (Word, PowerPoint, Markdown, plain text, PDF, CSV, JSON, HTML); 9 valid samples averaged **55.38%** fewer input tokens with **100.0%** key-information retention and **0** structure-equivalence errors.

| Material family | Role | Format | Baseline tokens | Slim tokens | Saved | Key retention |
|---|---|---|---:|---:|---:|---:|
| Container document | Representative | docx | 1,676 | 426 | 74.58% | 100.0% |
| Container document | Stress case | pptx | 8,484 | 6,255 | 26.27% | 100.0% |
| Plain text and markup | Representative | md | 2,697 | 1,275 | 52.73% | 100.0% |
| Plain text and markup | Stress case | txt | 22,172 | 9,746 | 56.04% | 100.0% |
| Tabular data | Representative | csv | 1,273,413 | 1,658 | 99.87% | 100.0% |
| Tabular data | Stress case | csv | 29,773,332 | 1,539 | 99.99% | 100.0% |
| Configuration and source | Stress case | html | 3,137 | 347 | 88.94% | 100.0% |
