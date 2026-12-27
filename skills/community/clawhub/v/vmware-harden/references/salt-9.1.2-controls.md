# Salt 9.1.2 control source and collector coverage

[中文](salt-9.1.2-controls-CN.md) · [Machine-readable field matrix](salt-9.1.2-controls.json)

## Source identity

Read on 2026-12-20 from the [official VCF Configuration IDs catalog](https://developer.broadcom.com/xapis/vmware-salt-for-vcf-components-api/latest/vcf_config_ids.html).
HTML SHA256: `23fe9ebf713b0ff11407df3d8faadc2abfec8f5a50737ced4ef751cf393c60ce`.
The table contains **329 rows**: 223 tagged9.1.0.0, 81 tagged9.1.1.0 and **25 tagged9.1.2.0**.
The earlier recorded catalog had304 rows and only9.1.0/9.1.1 tags.
These25 are the current release-tagged set. A complete added/changed/removed history
needs immutable old/new exports; equal row-count growth alone does not establish
that older rows stayed identical.

Use **(component, configuration ID)** as the row key: IDs4001 and4003 occur under
both VCF Automation and VCFMS. All329 composite keys are unique. The25 selected
rows have schema paths and54 field entries. Six older rows lack a published schema
path in this snapshot (HCX3714; SDDC Manager1607; VCF Automation4003/4103;
VCFMS4003; VM2112).

## Release-tagged fields

| Component | Configuration ID | Desired-configuration schema path | Field entries |
|---|---|---|---|
| License Server | 3900 | `compliance_config.ls.dns` | 2 |
| License Server | 3901 | `compliance_config.ls.ntp` | 2 |
| License Server | 3903 | `compliance_config.ls.syslog_os` | 3 |
| License Server | 3907 | `compliance_config.ls.local_accounts` | 7 |
| SDDC Manager | 1606 | `compliance_config.sddc_manager.password_age` | 1 |
| SDDC Manager | 1610 | `compliance_config.sddc_manager.tls_min_version` | 3 |
| SDDC Manager | 1611 | `compliance_config.sddc_manager.ssh_config` | 1 |
| SDDC Manager | 1615 | `compliance_config.sddc_manager.ssh_session_timeout` | 1 |
| SDDC Manager | 1616 | `compliance_config.sddc_manager.ssh_protocol_config` | 3 |
| SDDC Manager | 1617 | `compliance_config.sddc_manager.local_os_users` | 4 |
| vCenter | 411 | `compliance_config.vcenter.secure_ssh_host_keys` | 4 |
| vCenter | 412 | `compliance_config.vcenter.local_os_users` | 4 |
| vCenter | 414 | `compliance_config.vcenter.ssh_session_timeout` | 1 |
| VCF Automation | 4104 | `compliance_config.vcfa.secure_ssh_host_keys` | 3 |
| VCF Automation | 4105 | `compliance_config.vcfa.local_accounts` | 2 |
| VCF Automation | 4106 | `compliance_config.vcfa.ssh_enabled` | 1 |
| VCF Automation | 4107 | `compliance_config.vcfa.fips_mode_enabled` | 1 |
| VCF Automation | 4108 | `compliance_config.vcfa.password_age` | 1 |
| VCF Automation | 4109 | `compliance_config.vcfa.tls_version` | 1 |
| VCFMS | 4004 | `compliance_config.vmsp.secure_ssh_host_keys` | 3 |
| VCFMS | 4005 | `compliance_config.vmsp.local_accounts` | 2 |
| VCFMS | 4007 | `compliance_config.vmsp.ssh_enabled` | 1 |
| VCFMS | 4008 | `compliance_config.vmsp.fips_mode_enabled` | 1 |
| VCFMS | 4009 | `compliance_config.vmsp.password_age` | 1 |
| VCFMS | 4010 | `compliance_config.vmsp.tls_version` | 1 |

The JSON matrix preserves field paths and required/type/default/constraint facts.
The official schema describes desired configuration and assessment semantics;
a schema path alone does not identify a supported read endpoint or observed value.

## Existing collector comparison

All25 require a new observed-property producer before harden can assess them.
The current `VCenterCollector` produces version/build/AboutInfo metadata only
(`vmware_harden/collectors/vcenter.py::PRODUCIBLE_VCENTER_ATTRS`); its output does
not include vCenter appliance SSH keys, local users or session timeout.
The remaining **22** controls target License Server, SDDC Manager,
VCF Automation or VCFMS; the current collectors have no corresponding component
configuration reader. The12 ESXi advanced-setting controls in
`baselines/stig.py::CONTROL_SETTINGS` address a different component/property set.

Local coverage for this25-row set: **0 matching collectors, 25 missing producer
contracts, 25 runtime NOT_TESTED**. This denominator is separate from the existing
STIG subset, its tests and the previous ESXi8.0.3 observations.

## Colleague evidence to return

1. Exact component/build, supported read role and stable component alias.
2. For each `(component, ID)`: versioned read method/path or supported collector,
   response field/type and the corresponding schema field in the JSON matrix.
3. Same-time sanitized read result, UTC/exit/HTTP status and audit correlation;
   distinguish collected, missing property, denied, unsupported and unknown.
4. Compare actual fields with the documented expected configuration. Record the
   owner-approved desired policy separately from observed platform state.

[Issue53](https://github.com/vmware-skills/VMware-Harden/issues/53) collects these
inputs. Source ID/schema acquisition is complete for the25 tagged rows; exact
read producers, historical catalog changes and component runtime evidence remain
separate inputs. The checklist requests reads and source exports.
