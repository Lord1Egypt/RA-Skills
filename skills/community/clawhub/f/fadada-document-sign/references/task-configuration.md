# 主体、业务类型与任务配置

仅在用户要查询或使用下述配置时读取本页。普通文件或模板发起沿用默认流程，未请求的高级配置不主动开启。使用实时 Schema 与企业权益，保持既有任务、主体、审批和文件的真实 ID。

## 可用发件主体与认证

- 「我能用哪些主体」「以某主体发起」在企业身份下用 `query_member_entity_list`，个人身份不调用；可按 `corpEntityName`、`pageNo`、`pageSize` 缩小候选。返回成员可见的已认证主体。用户指定名称且结果有歧义时只确认目标。用实际 `entityId` 作为文件或模板创单的 `initiatorEntityId` 候选，最终发起主体权限仍以平台校验为准。可签主体清单不等于 MCP 当前授权企业，跨企业请求仍先按连接规则核验授权。
- 「主体是否已认证、是否失效」调用 `query_entity_verification_status({req:{entityIds:[...]}})`，每批最多100个，ID来自已核实的主体记录。按返回的 `identStatus`（0 未认证、1 已认证、2 失效）、名称及有效期交付。未返回的ID只能说本次未查到，不能视为未认证。相对方资料ID、主体ID和签署账号ID不能混用。
- 主体认证查询不替代当前经办人实名。经办人签署前按[签署实名认证前置](signing-identity.md)独立核对和分流。查询不执行认证，认证也不能替代签约授权。

## 业务类型、编号和关联审批

用户点名业务类型、编号规则或审批配置时，用 `query_business_type_list` 按 `businessTypeName`、`pageNo` 和显式 `pageSize` 查询（每页最多100），先选定真实类型。仅查询时给类型、编号生成方式及相关审批，不建草稿。

文件创单和文件草稿修改的 `businessTypeId`、`approveTemplateId` 仅适用企业身份；个人身份不传。企业文件创单传所选 `businessTypeId`。关联业务编号时，`businessNumberGenerateType=1` 按用户确认的内部编号传 `initiatorContractNo`；=2 由规则生成，编号留空。业务类型关联的发起审批自动挂载，不能再同时传互斥的显式 `approveTemplateId`。类型定义中的发起、定稿和作废审批分别说明，不混当同一种审批。

模板创单不接受 `businessTypeId` 或 `initiatorContractNo`，模板配置按实际返回继承。文件草稿修改按实际 Schema 保留原业务类型关联审批或独立审批，显式配置遵守互斥关系。模板草稿仅传其支持的修改字段并沿用模板审批规则。必填截止时间的秒值、可选字段省略及审批保留统一按[修改草稿](management.md#修改草稿)处理，无法核实原配置时交原编辑页。

## 用户明确要求的高级设置

| 用户请求 | 文件创单或文件草稿修改的映射与限制 |
| --- | --- |
| PDF/OFD、合同到期日或全员消息 | 创单用 `signDocType`（0 默认、1 PDF、2 OFD）；`contractDueDate` 为合同到期日，与签署截止 `expireTime` 分开；消息用 `generalMessage`。草稿改单只传该工具实际支持的键。 |
| 发起部门、定稿方式与审批 | 部门用已核实的 `initiatorDeptId`；定稿用 `isDocAutoFinalize` 及所需 `docApproveTemplateId`。这些企业字段仅在身份和权益适用时传。无部门或审批模板查询工具时，从已确认配置、模板详情或官方编辑页取得真实 ID，不凭名称构造。 |
| 指定签署账户、企业经办人、身份核对 | 按 Schema 使用 `partySaveBase.accountId`、`joinEntityId/joinEntityName`、`partyCorpMember`、`partyIdentityInfo`。自然人联系信息与企业资料联系人分开，按既有相对方规则确认本次角色。 |
| 或签、顺序、私信及阅读/附件/双录要求 | 分别使用 `oneOfAll`、`nodeExtend` 和 `signDemand` 对应字段，带齐必填子字段。用户只请求某项时保留其他配置，未知身份、成员或枚举不猜值。 |
| 高级证书、FDA及副本 | `certLevel=2`、`isEnableFda`、`isOfferCopyDoc` 仅在明确请求且企业有对应权益时传；副本另受保密件白名单约束。 |
| 文字或图片水印 | 须已开通水印。文字用 `stampType=1`、`watermarkContent`、`fontInfo`；图片用 `stampType=2`、已确认上传的 PNG/JPG/JPEG `watermarkFileUuid` 和 `picInfo`；定位等必填项按 Schema。修改时非空水印数组为全量覆盖，保留未要求删除的水印。 |
| 电子律师函签发 | `industryScene=2`，仅企业身份适用；确认实际文件、签署及抄送角色。此流程负责发送用户已给文件，不自动起草或发送律师函。普通任务用缺省0。 |

模板创单可选覆盖项限于实时定义的 `subject`、`industryScene`、`approveTemplateId`、`docApproveTemplateId`、`initiatorDeptId`、`initiatorEntityId`、`contractDueDate` 及必填截止时间。文档、节点、签署顺序、水印和附件由模板继承。模板草稿修改仍仅支持 `subject`、`expireTime`、`generalMessage`、`contractDueDate`。

发起前用同一任务详情核对已保存配置，并按[正式发起](signing.md#正式发起)展示当前摘要、等用户明确第二次确认，摘要变化则重确认。`start_sign_task` 是正式发起或提交审批，不能当作只读预检工具；独立额度、印章管理或审批处理工具未开放时，沿现有工作台入口办理。
