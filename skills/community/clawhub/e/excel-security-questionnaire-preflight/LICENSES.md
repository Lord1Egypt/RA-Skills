# License scopes

- `SKILL.md`: MIT No Attribution (MIT-0), under the instruction-text license in `LICENSE`.
- `scripts/vendor-preflight.mjs`, the copied `scripts/vendor-preflight/` runtime, and the generated synchronization metadata: MIT. Preserve `scripts/LICENSE` and `scripts/vendor-preflight/LICENSE`.
- `scripts/third-party/fflate/`: its original MIT license in that directory.
- `scripts/third-party/xmldom/`: its original MIT license in that directory.
- `scripts/THIRD-PARTY-NOTICES.md` and `runtime-manifest.json` identify dependency versions and exact copied-source hashes.

The instruction-text license does not relicense code or dependencies. This folder is a local self-contained Agent Skill candidate, not a statement that a registry has accepted these combined terms.

The checked ClawHub skill-format documentation says published skills use MIT-0. This skill's instruction text uses MIT-0 while bundled code retains the notices listed above. The release controller will verify the platform's actual feedback and terms for the final artifact. Local validation alone does not establish platform acceptance or an automated security-scan result.
