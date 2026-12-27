---
name: ci-cd-pipeline-audit
description: Review GitHub Actions and Docker CI configuration using read-only evidence.
---

# CI and CD pipeline audit

Install: `npx skills add Wandersport/wandersport-agent-skills --skill ci-cd-pipeline-audit`

Synthetic input: In a fictional repository at revision `abc1234`, `.github/workflows/ci.yml` uses a mutable `@v4` action tag and lets a pull request job write a cache restored by a privileged release job. Job permissions, dependency scans and OIDC settings were not supplied.

Expected output: Cite the sanitized path and revision, mark dependencies/triggers and cache isolation failed, and mark privileges/identity and supply chain untested without running pipelines or claiming unverified controls pass.

Inspect only authorized workflow files, Dockerfiles and sanitized configuration. Do not run pipelines, build images or reveal secret values. Record a source and revision for each observation. Mark unavailable evidence untested.

1. **Dependencies and triggers.** Pass when third-party actions are pinned to verified full commit SHAs, reusable workflows and base images have immutable references, and event triggers and environments match the intended trust boundary. Fail on mutable action tags or untrusted pull request code with privileged execution. Record references and trigger paths without copying sensitive data.
2. **Privileges and identity.** Pass when workflow and job permissions grant only required scopes, protected environments constrain deployment, and OIDC uses narrowly scoped issuer, audience and subject conditions where supported. Fail on broad write permissions, unrestricted identity trust or unnecessary long-lived static secrets. If static secrets are required, record ownership, scope and rotation evidence without viewing values.
3. **Supply chain.** Pass when dependency and image scanning covers the relevant artifacts, findings have owners and severity-based resolution criteria, and build provenance and artifact integrity are checked where available. Fail when a required scan is absent or critical findings lack a disposition. A scan configuration alone is not proof of a successful scan.
4. **Cache and artifacts.** Pass when untrusted jobs cannot poison caches consumed by privileged jobs, cache keys separate trust boundaries and dependencies, and secrets are excluded from caches, logs and artifacts. Fail if a privileged job restores a cache writable by untrusted code or sensitive material is retained.
5. **Evidence and decision.** Record sanitized workflow paths, revision, job names, scan dates and unresolved items. Pass only if every required item has evidence; otherwise report fail or untested. Synthetic example: a pull request job writes a cache restored by a release job. Fail until isolation is evidenced.
