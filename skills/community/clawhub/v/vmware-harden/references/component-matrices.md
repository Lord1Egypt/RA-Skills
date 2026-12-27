# Selected product/component response matrices

`vmware-harden advisories assess inventory.json` reads local JSON and emits conditional
version verdicts from selected official rows for NSX, Avi, Tools, Operations, Horizon
and VKS. It performs no discovery or remote request. Existing ESXi/vCenter build
assessment and its catalog date are unchanged. These additional rows have their own
advisory revisions and source-check dates; neither catalog enumerates every advisory
or establishes estate coverage.

```json
{"components": [{
  "asset_id": "ops-instance-1", "target": "lab", "product": "operations",
  "component": "operations", "version": "9.0.1.0", "build": null,
  "deployment_product": "vcf", "deployment_version": "9.1.2",
  "source": "explicit component inventory export",
  "observed_at": "2026-12-20T12:00:00Z"
}]}
```

The target, stable asset ID, component version, source and UTC-aware observation time
are caller-reported evidence. `version` is the actual component version, never a suite,
installer carrier or raw GuestInfo Tools code. A missing/unreadable source, clock,
component or scoped platform yields unknown. Builds are retained as evidence; the new
rows use published version labels, with no invented build threshold. A build alone is
insufficient. Deployment-product rows additionally require `deployment_product` (`vcf`
or `vsphere-foundation`) and its own `deployment_version`; this version cannot fill in
an unknown component version.

| Product / component keys | Selected source and evaluation boundary |
| --- | --- |
| `nsx` / `nsx` | VMSA-2025-0012.1: the more specific 4.2.1.x fix overrides 4.2.x; 4.1/4.0 and NSX-T 3.2 rows remain separate. Numeric versions compare only within a listed source branch. |
| `avi` / `avi-controller` | VMSA-2025-0002: exact fixed patch labels such as 30.2.1-2p5. Unlisted vendor suffixes stay unknown; no generic patch-order guess. |
| `tools` / `tools` | VMSA-2025-0015.1: `os=windows` and explicit `architecture=x86` or `x64`. The Windows 32-bit 12.4.9 subpackage differs from its 12.5.4 carrier; a 12.5.x carrier supplied as x86 component version is unknown. Other architectures remain unlisted. |
| `operations` / `operations` | VMSA-2025-0015.1: Aria 8.x and VCF Operations deployment-product rows use separate scopes and CVE sets. |
| `horizon` / `horizon-client` | Official Horizon Windows 2503 release notes resolve CVE-2025-25230. The advisory PDF/revision dates were unavailable: earlier affected versions, other clients and Horizon Server stay unknown. |
| `vks` / `supervisor` or `vkr` | VMSA-2026-0013: Supervisor standalone 8.x / explicit VCF 9.1.x scope and guest Kubernetes release branches are separate. Patch pending stays affected with mitigation unknown. A VKS service version cannot replace either version. |

For Linux Tools CVE-2025-41244, distribution package/backport applicability remains
unknown, including when `distribution` and `package_version` are supplied. This catalog
has no distribution-package mapping. CVE-2025-41246 has explicitly unaffected Linux /
macOS 11.x/12.x rows. Do not infer a CVE-2025-41245 Tools verdict from the Operations row.
Absent OS, architecture, product/branch or revision coverage is reported unknown.

Each verdict retains its exact response rows: official Product/Component, source URL,
advisory revision, body update date, available portal update date and day-precision
`checked_on`. Portal modification and advisory revision dates are separate. Inputs and
source rows remain distinguishable. `status` is the conditional version/catalog result;
the existing four-fact projection retains it as `historical_catalog_verdict`, with current
Exposure unknown for caller-reported/unknown coverage. Mitigation, Patch and Baseline
also remain unknown. A version label alone does not establish running-process patch state.

IDS signatures and App-ID exports support detection/recognition catalog context only.
Their CVE, revision, action or app names provide no installed component version, effective
mitigation or applied patch proof. They are not component-inventory input. Preserve source
exports separately with their filters and observation context.

Official rows and links ship in
[`response-matrix.yaml`](../../../vmware_harden/advisories/response-matrix.yaml).
[Existing advisory commands](cli-reference.md) describes the legacy build catalog.

## Reporting assessment execution

Reconcile the final execution summary with each attempted call: command/purpose,
host acceptance or rejection, process exit status when execution started, and
whether an assessment payload was returned. Keep successful `advisories assess`
results separate from rejected discovery/help or compound shell calls. A host
refusal has no assessment-process exit status or assessment result; later successful
assessments retain their conditional verdicts and do not erase that refusal. Report
both sets with their scope and actual errors. Say all assessment calls succeeded
only for that verified subset; claim no tool errors only after checking every
attempt in the session. Missing execution evidence stays unknown.
