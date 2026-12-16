# 法大大 MCP 工具索引

本页用于查找工具名及用途。实际可用性以当前会话实时发现的工具列表、权限和 Schema 为准，旧版工具仅在实时清单提供时使用。

按用户本次意图读取 Skill 对应业务引用，再核对适用条件和输入输出契约。当前账号、身份及实名优先使用下列只读工具；仅在当前授权清单实际暴露时按实时 Schema 调用，并执行[实名前置规则](signing-identity.md#先查当前授权账号不试发)。不得用主体认证查询代替。

| 分组 | MCP 工具名 | 用途 |
| --- | --- | --- |
| 签署任务组 | `open_signing_card` | 打开空白发起卡（不创建、不发送） |
| 签署任务组 | `cancel_sign_task` | 撤销签署 |
| 签署任务组 | `create_sign_task_by_file_new` | 通过文件创建签署任务草稿 |
| 签署任务组 | `create_sign_task_by_file_old` | 通过文件创建签署任务草稿-旧版 |
| 签署任务组 | `create_sign_task_by_sign_template_new` | 通过模板创建签署任务草稿 |
| 签署任务组 | `create_sign_task_by_sign_template_old` | 通过模板创建签署任务草稿-旧版 |
| 签署任务组 | `delete_sign_task_draft` | 删除签署草稿 |
| 签署任务组 | `extend_sign_task_deadline` | 延长签署截止时间 |
| 签署任务组 | `query_business_type_list` | 查询业务类型列表 |
| 签署任务组 | `query_corp_sign_task_list` | 查询企业签署任务列表 |
| 签署任务组 | `query_my_sign_task_list` | 查询我的签署任务列表 |
| 签署任务组 | `query_sign_task_detail` | 查询签署任务详情 |
| 签署任务组 | `query_sign_task_file_list` | 查询签署任务文件 |
| 签署任务组 | `remind_sign_task` | 催办签署 |
| 签署任务组 | `start_sign_task` | 发起签署 |
| 签署任务组 | `update_sign_task_draft_new` | 修改签署任务草稿 |
| 签署任务组 | `update_sign_task_draft_old` | 修改签署任务草稿-旧版 |
| 签署模板组 | `query_sign_template_detail` | 查询签署模板详情 |
| 签署模板组 | `query_sign_template_list` | 查询签署模板列表 |
| 文件组 | `confirm_file_upload` | 确认文件上传完成 |
| 文件组 | `get_download_urls` | 获取下载链接 |
| 文件组 | `get_upload_urls` | 申请文件上传地址 |
| 当前用户组 | `query_current_verification_status` | 只读核对当前授权用户的身份与实名；当前连接是否提供该工具及其输入和结果，以实时 Schema 为准。 |
| 企业信息组 | `query_entity_verification_status` | 查询主体的认证状态 |
| 企业信息组 | `query_member_entity_list` | 查询成员可见的企业主体列表 |
| 合同查询组 | `query_agreement_detail` | 查询合同详情 |
| 合同查询组 | `query_agreement_field_list` | 查询合同字段定义列表 |
| 合同查询组 | `query_agreement_file_list` | 查询合同正文文件列表 |
| 合同查询组 | `query_agreement_list` | 查询合同列表 |
| 合同查询组 | `query_agreement_type_list` | 查询合同类型列表 |
| 合同查询组 | `search_agreement_content` | 检索合同条款 |
| 合同查询组 | `search_agreement_summary` | 检索合同摘要 |
| 合同维护组 | `import_agreements` | 导入合同 |
| 合同维护组 | `query_agreement_import_result` | 查询合同导入结果 |
| 合同维护组 | `update_agreement_fields` | 更新合同字段 |
| 履约组 | `query_obligation_detail` | 查询协议履约详情 |
| 履约组 | `query_obligation_list` | 查询协议的履约列表 |
| 履约组 | `update_obligation` | 更新履约信息 |
| 相对方组 | `create_opposite` | 创建相对方 |
| 相对方组 | `query_opposite_directory` | 查询企业目录、层级与目录 ID |
| 相对方组 | `query_opposite_list` | 查询相对方列表 |
| 相对方组 | `update_opposite` | 修改相对方基本资料 |
| 调用记录组 | `query_call_list` | 查询调用记录 |
