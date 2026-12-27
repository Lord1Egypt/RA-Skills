# 产品/组件响应矩阵选定行

`vmware-harden advisories assess inventory.json`只读本地JSON，对NSX、Avi、Tools、
Operations、Horizon及VKS的选定官方行给出条件版本判定，不做发现或远程调用。
原ESXi/vCenter构建号比对与目录日期不变；新增行各自保留公告修订和来源核对日期。
两个目录的覆盖均为选定来源，环境资产和全部公告覆盖为unknown。

[英文输入示例](component-matrices.md)中的target、稳定asset_id、component、version、
source及带UTC偏移的observed_at均为调用者报告。version必须是组件实际版本，套件版本、
安装承载包和GuestInfo Tools原始代码不能代填。缺来源、时间、组件、平台或分支依据时
返回unknown。build只保留证据，本批用官方版本标签，没有构造数字build门槛。
Product为套件的行还需deployment_product（vcf或vsphere-foundation）与独立的
 deployment_version，组件version仍需单独提供。

| 产品/组件键 | 来源与边界 |
| --- | --- |
| nsx / nsx | VMSA-2025-0012.1：4.2.1.x具体分支优先于4.2.x；4.1/4.0、NSX-T3.2分别匹配。仅在来源列明的分支内比较数字版本。 |
| avi / avi-controller | VMSA-2025-0002：精确匹配修复标签，如30.2.1-2p5。未列出的厂商补丁后缀保持unknown。 |
| tools / tools | VMSA-2025-0015.1：os=windows且architecture显式为x86/x64。32位12.4.9子包和12.5.4承载包分开；把12.5.x承载标签填作x86组件版本时为unknown。其它架构未列。 |
| operations / operations | VMSA-2025-0015.1：Aria8.x和VCF Operations套件行保留独立版本作用域及CVE集合。 |
| horizon / horizon-client | 官方Windows2503发行说明确认修复CVE-2025-25230。公告PDF及修订日期未能读取，旧受影响版本、其它客户端和Server仍unknown。 |
| vks / supervisor或vkr | VMSA-2026-0013：独立Supervisor8.x、显式VCF9.1.x及客体Kubernetes分支分开。补丁待定行仍affected，缓解未知；VKS服务版本不能替代这些版本。 |

Linux Tools的CVE-2025-41244依赖发行商包/回补来源，本目录未映射，提供distribution、
package_version也保持unknown。CVE-2025-41246对Linux/macOS11.x/12.x有明确不受影响行。
Operations的CVE-2025-41245不套到Tools。缺OS/架构/产品分支或修订依据均保留unknown。

每项保留官方Product/Component、URL、公告修订、正文更新日期、可读门户更新时间及
日精度checked_on；门户修改日期与公告修订分开。status是给定版本对选定行的条件判定，
既有四事实投影把它保留在historical_catalog_verdict。调用者报告及未知覆盖下，当前
Exposure保持unknown；Mitigation、Patch、Baseline也保持unknown。版本标签不足以
证明正在运行的进程已打补丁。

IDS/App-ID导出只提供检测/识别目录上下文；CVE、修订、action或应用名称不能提供已安装
组件版本、有效缓解或已应用补丁事实。导出不作为此命令的组件清单，原过滤条件和观测
上下文单独保留。

[准确来源数据及英文说明](component-matrices.md)。

## 评估执行史表述

最终执行说明逐项对齐尝试调用：命令/用途、宿主接受或拒绝、实际启动后的进程退出码，
以及是否返回评估payload。成功advisories assess与被拒绝的发现/help或组合shell调用
分列。宿主拒绝没有评估进程退出码或评估结果；后续成功assess保留其条件判定，之前的
拒绝也保留。分别报告两组范围和实际错误。“评估调用全部成功”只对应核实过的评估子集；
只有核遍本session每次尝试，才能称无工具错误。缺执行证据时保持未知。
