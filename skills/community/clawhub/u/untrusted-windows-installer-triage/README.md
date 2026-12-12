# Untrusted Windows Installer Triage

An OpenClaw skill for cautious, layered static assessment of suspicious Windows installers, driver bundles, archives, and firmware packages.

## What it does

- hashes and inventories the original files;
- extracts archives without launching the payload;
- checks signatures, PE metadata, strings, imports, and capabilities;
- uses ClamAV, YARA, and capa when they are installed and current;
- reports evidence and limits without treating a clean scan as proof of safety.

## What it never does

- execute or install a submitted payload;
- upload an artifact to a third party without explicit permission;
- recommend dynamic execution outside an isolated Windows VM.

## Optional local tools

`sha256sum`, `file`, and a non-executing archive lister are the baseline. ClamAV, YARA, capa, signature inspection tools, and PE metadata tooling improve coverage but are optional; missing tools must be reported.

## License

MIT. See [LICENSE](LICENSE).
