# Salt 9.1.2 控制来源与 collector 覆盖

[English source](salt-9.1.2-controls.md) · [逐字段矩阵](salt-9.1.2-controls.json)

## 来源与分母

2026-12-20读取[官方配置ID目录](https://developer.broadcom.com/xapis/vmware-salt-for-vcf-components-api/latest/vcf_config_ids.html)；HTML SHA256：`23fe9ebf713b0ff11407df3d8faadc2abfec8f5a50737ced4ef751cf393c60ce`。
当前329行：9.1.0.0标记223行、9.1.1.0标记81行、**9.1.2.0标记25行**。
此前记录的目录为304行且只有9.1.0/9.1.1标记。这里提取的是当前版本标记集合；
完整新增/修改/移除历史需要固定的新旧导出，行数增加25不能证明旧行内容全部相同。

主键使用**组件＋配置ID**。4001、4003在VCF Automation和VCFMS间复用，329个组合键唯一。
25项均有schema路径，共54个字段条目；JSON保存字段路径、必需性、类型、默认值和约束。
另有6个旧条目在本次页面缺schema：HCX3714、SDDC Manager1607、VCF Automation4003/4103、
VCFMS4003、VM2112。

## 9.1.2版本标记集合

| 组件 | 配置ID | 期望配置schema路径 | 字段数 |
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

## 现有实现与接续条件

这25项本地对照为：**匹配collector 0项、缺实测字段生产契约25项、真机未测25项**。
其中vCenter3项要求设备SSH密钥、本地用户或会话超时；当前
`collectors/vcenter.py::PRODUCIBLE_VCENTER_ATTRS`只采版本/build/AboutInfo。
另外22项属于License Server、SDDC Manager、VCF Automation、VCFMS，当前collector
没有对应配置读取器。`baselines/stig.py::CONTROL_SETTINGS`的12项ESXi高级设置是另一组分母。

官方schema描述期望配置及判定语义。配置路径与设备实测值、可用读取接口分别核实。
同事按[Issue53](https://github.com/vmware-skills/VMware-Harden/issues/53)回传：

1. 准确组件/build、角色及稳定脱敏别名。
2. 每个“组件＋ID”的版本化读取method/path或受支持collector，以及响应字段/类型对应关系。
3. 实测值、UTC、命令/退出码/HTTP、审计关联；采到、缺属性、拒绝、不支持、未知分别统计。
4. 期望策略由环境负责人给定，与设备实测状态分列。

25项的ID/schema来源已取得；精确读取契约、完整历史变更和组件运行证据分别等待对应输入。
