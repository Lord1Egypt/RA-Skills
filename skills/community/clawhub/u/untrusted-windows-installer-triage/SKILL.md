---
name: untrusted-windows-installer-triage
description: "Assess untrusted ZIP, MSI, EXE, driver, or firmware bundles with layered static analysis; never execute submitted payloads."
---

# Untrusted Windows installer triage

Use this skill when a user asks whether an untrusted Windows installer, driver bundle, ZIP archive, or firmware package looks safe to inspect or install.

## Safety boundary

- Do not execute, install, load, mount, preview, or emulate a submitted executable, library, driver, script, MSI, CAB, or firmware image.
- Do not upload a submitted artifact, hash, or extracted content to an external reputation service unless the user explicitly authorizes it.
- Treat a clean scan as limited evidence, never as proof that an artifact is safe.

## Procedure

1. Create a fresh temporary analysis directory outside the submitted bundle. Copy the original artifacts into it and record a SHA-256 manifest and `file` output before extracting anything. Preserve the originals unchanged so every later observation is traceable.
2. Inventory archives before extraction with a non-executing listing command such as `unzip -l`. Extract only with archive tools; never open installers through a desktop environment. Put every extraction in a separate directory and record counts, sizes, types, and hashes.
3. Compare duplicate loose and archived files by SHA-256. Flag filename collisions, unexpected executables, password-protected archives, archive bombs, and files whose type conflicts with their extension.
4. Inspect each executable or driver statically. Record Authenticode signature status, PE metadata, version information, imported libraries, and printable ASCII and UTF-16LE strings. A signed component does not establish trust for the whole bundle.
5. If the relevant tools and current rules are available, scan every original and extracted payload with ClamAV, YARA, and capa. Record tool versions, rule sources or counts, exact detections, and affected paths. If a scanner is unavailable, report that coverage as unavailable rather than silently skipping it.
6. Review strings, imports, and capability results for network endpoints, download behavior, script engines, persistence, credential access, process injection, mining, anti-analysis, and unexplained privilege escalation. Distinguish expected installer, serial-device, licensing, and registry behavior from suspicious behavior using file role and surrounding evidence.
7. Check public hash reputation only with explicit authorization. Treat missing reputation as inconclusive and do not send private files to third-party services.
8. Give a bounded verdict: confirmed observations, risk factors, unavailable checks, and a recommendation. Separate **no evidence found** from **safe**. Call out unsigned software, obsolete drivers, unofficial activators, and missing provenance.
9. If dynamic execution is necessary, recommend an isolated Windows VM with no personal data and no network at first. Do not run the payload within this skill.
10. Remove temporary extracted material after reporting using a recoverable trash mechanism when available. Keep original artifacts unless the user asks to dispose of them.

## Report format

Use these sections:

- **Scope and hashes** — every original artifact and SHA-256.
- **Package inventory** — archive contents and extracted file types.
- **Identity** — publisher, signatures, metadata, and provenance.
- **Static findings** — scanner results, strings, imports, and capabilities.
- **Limits** — unavailable tools, encrypted content, or checks not authorized.
- **Verdict** — risk level and whether installation is recommended.

Never describe an artifact as safe solely because no scanner detected it.
