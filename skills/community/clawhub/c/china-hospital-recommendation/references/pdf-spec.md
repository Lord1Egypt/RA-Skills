# PDF Spec

Optional report layout for users who explicitly select the supported English report format. Other languages use a conversational text draft. No language is forced; China-specific hospital names may be retained as helpful labels.

## Layout

- Clear headings, cover title, date, opaque report identifier and a compact contents list
- Consistent blue/neutral palette, readable contrast, A4 margins and page numbers
- CJK-safe typography for Chinese hospital names
- Comparison and cost tables, hospital option cards, limitations and public source notes
- Neutral medical disclaimer; no promotional footer or compulsory external contact

## Local export boundaries

- ReportLab only, preinstalled by the operator. Use the version described in `../requirements-pdf.txt`; no automatic installation.
- Structured JSON input only (regular selected file, at most 512 KiB); never parse patient-provided executable markup or arbitrary documents.
- Every dynamic PDF text field is escaped. Markdown data is escaped and kept inert instead of injecting markup or YAML.
- No user-provided file references, image loads, external converter subprocesses or network requests are required. Use a local filesystem-restricted, network-disabled environment.
- Require explicit existing private output directory (POSIX mode 0700 or stricter, owned by current user, no symlink path components). Filename stem is ASCII and independent of report ID. Exclusive creation uses mode 0600; existing files, symbolic links and hard-link destinations are refused.
- PDF output is generated in memory before creating either file. On failure, do not automatically switch tools or upload. Offer separately authorized Markdown-only export.
- Output and input are not transmitted by the script. Retention and sharing remain the user's decision.

## Reviewed dependency limitation (2026-12-29)

ReportLab 5.2.0 requires Pillow 13.0.0 or newer. The current released Pillow 13.0.0 still has [CVE-2026-137940](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9), a denial-of-service condition when ImageMath divides or takes a remainder of certain signed integer image pixels. The upstream advisory names 13.1.0 as the patch, but that version is not released on PyPI as of this review. The renderer accepts only structured text, performs no image decoding/math, and escapes image tags. A synthetic regression blocks Pillow Image.open, ImageMath operations and ReportLab URL reads while rendering image-like text, and still produces valid output. Keep image support out of this renderer. Recheck the dependency when a patched release is available; if the operator cannot accept this residual dependency risk, use the Markdown-only route. A dependency-consistency check is not a clean security audit.
