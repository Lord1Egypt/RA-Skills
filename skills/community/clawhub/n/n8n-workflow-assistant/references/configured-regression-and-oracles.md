# 配置变体、完整数据与验收依据（local-r3）

本节针对第二轮复测出现的“配置无法测试”“只取第一条也通过”“状态码不适用”和探针/断言混淆；这些是可迁移的测试方法，不固化资产平台字段或企业规则。

## 已配置分支不需要输出注入

禁止手工执行Config或给已执行节点注入outputs，不等于禁止测试配置已填写的JSON副本。使用scripts/prepare_config_variant.py：明确节点/常量名、旧值expected和测试值value，生成独立configured-workflow.json和variant-report.json（源/副本/spec哈希）。不改原件、不运行JS、不发请求；输出目录存在时拒绝覆盖。

常量编辑只支持单行简单const字符串/数字/布尔/null，要求准确匹配一次；不是任意JS/AST编辑器。复杂环境读取或表达式应由维护者生成独立候选并回读diff，不强改成常量。parameters编辑须明确现有路径/旧值，不支持改凭据或jsCode整段。不要把密钥放到测试配置。副本就绪只表示测试配置已变，不表示真实协议已确认。

包内可跑例：

```text
python scripts/prepare_config_variant.py assets/template-config-test.json assets/config-variant.example.json new-config-test
node scripts/run_graph_contract.mjs new-config-test/configured-workflow.json assets/config-graph.example.json
```

此最小例只验证配置复制与body保留，不含HTTP。业务测试应声明合成http_mocks及expected_request，使用副本走实际连接、方法、正文和真正Respond；保留源与副本哈希、差异及输出。对未知API只能模拟明确标注的假设，不宣称实例支持批量。

## 覆盖已配置的业务和错误分支

除了未配置提示，至少覆盖项目实际需要的asset/ping或其他HTTP分支，以及401/403/5xx/超时、正常空数组和多条数据。图合同支持required_coverage.nodes/http_nodes；只有passed用例的实际trace计入覆盖，缺少指定分支会报required_http_coverage_missing或required_trace_coverage_missing。11个“零HTTP”的用例不能替代已配置分支回归。

必须先确定预期协议再写断言。多个上游记录默认完整保留，测试数量及身份集合；不能根据$input.first()的现状把“只返回第一条”写成正确期望，除非用户明确要求且留有依据。assets/http-records-code.js演示全items聚合；full/body模式来自显式Config.responseMode，与HTTP响应选项同步，而非看到业务字段body就猜测它是包装。对象{}是否代表空结果必须有接口依据，不默认丢弃。

## 捕获阶段不设合法长度上限

IPv4候选数字段不能只捕获1~3或1~4位，MAC候选不能只捕获最多6组或只允许hex：这些恰好会吞掉不合法字符或接受合法子串。先抓完整疑似词元，再验证位数/范围/组数/字符，保留完整原值。正常MAC统一后再去重。

定向输入包括12345.0.2.1、192.0.2.12345、非常长数字段、GG:BB:CC:DD:EE:FF、AA:BB:CC:DD:EE:FF:00、双分隔符和裸MAC超长；与合法IP混入ping时必须仍按当前项目规则拒绝，不能因非法项被遗漏而执行检测。assets/address-query-code.js为按需采用的示例，支持中文自然语言独立ping；不是所有工作流必须使用的地址策略。

## 状态码是需求，不能自行变成不适用

对验收清单中必需行为，正样本尚未实现应标not_implemented并修复，不可因“目前恒200”把错误状态码变异标不适用。若项目协议明确所有业务结果都用200，必须记录此需求依据并调整验收范围，而不是测试后临时改口。非法输入、未就绪、请求失败的具体码以项目约定为准，本包不强推所有项目必须同一映射。

## 故障生效探针与正确性回归分开

探针可在fault_present=true时exit0，它只确认故障存在。正确行为回归须对同一有效期望运行：正样本exit0，变异样本以预期正常诊断/断言exit1。未改变哈希的“变异”是未生效，不算不适用或拦截通过。工具不支持、缺环境、语法崩溃不能冒充业务缺陷拦截。

scripts/check_mutation_evidence.py检查已保存证据，示例见assets/mutation-evidence.example.json（需替换为实际本地报告路径）。它比较真实文件哈希、报告中的workflow_sha256、声明退出码、角色和诊断：拒绝仅有probe、未变异、必需行为not_applicable/not_implemented及unsupported诊断。报告会明确“不重跑命令、不鉴定需求来源”；它不是对任意叙述的真实性认证。原始命令stdout/stderr仍要保存。

固定回复变异应使用有效JSON对象（如{"status":"ok","message":"固定回复"}）丢掉目标，而非工具不支持的字面量表达式或无效JSON，确保失败原因是正文合同而非格式解析。

## 阶段和交付边界

有限图模拟不是完整n8n引擎；认证、循环、复杂表达式等仍需目标实例。不要为迎合工具改变本来正确的设计。离线新增规范、包自测、WorkBuddy导入、真实n8n导入回读、运行和开放平台审核分别记录。本地配置、原始对话和业务JSON不进入公开通用包。


## local-r4：三项收尾

### 门禁在HTTP之前完成

URL校验必须在配置/解析/就绪节点算出语法合法性，IF引用该布尔值并与契约标志共同判断。图工具在HTTP模拟内报http_resolved_url_invalid，只证明工具拒绝坏URL，不代表工作流门禁通过。坏URL用例要求最终503（本项目测试约定）、expected_http_nodes=[]，并禁止HTTP节点出现在trace。

可按需参考assets/http-url-syntax.js的纯JS函数endpointSyntaxValid，不依赖Code沙箱是否提供URL全局。它不做DNS/网络检查，支持普通ASCII DNS、localhost、IPv4和带方括号IPv6；排除内嵌凭据、fragment、空主机和非法端口。目标接口使用其他合法URL形式时应按其实际版本调整，不宣称完整URL标准解析器或访问权限控制。

### 完整MAC形状不限制组长度

捕获阶段不仅不能限制最多6组，也不能要求每组已是2位。AAA:BB:CC:DD:EE:FF、AA:BBB:CC:DD:EE:FF和AA:BB:CC:DD:EE:FF:0都应先抓全，再验证长度/字符/组数，不能跳过前三位组或将末尾:0留在外面而接受合法子串。IP与MAC候选重叠时按词元区间处理，避免ping:192.0.2.1或标签冒号抢占IP。不要仅为每个反例逐一加分支。

### 每份不同合同都需要自己的正样本

故障专用合同要同时有正常分支和错接分支的mock：例如F的正确路径是HTTP Ping，而错误路径是HTTP Asset，不能只提供Asset mock再用另一份合同的全局正样本代替。

数据/图报告现在写入contract_sha256、tool_sha256、toolset_sha256。check_mutation_evidence.py对每个mutation可读取其positive（未指定则沿用全局positive），必须确认该正样本exit0、报告通过、工作流哈希正确，并与变异报告的合同/工具/依赖摘要相同。不同测试合同或正样本本身失败，会报paired_*诊断；不能靠expected_codes碰巧出现就算完成。

旧报告没有这些字段时重新实际运行生成，不手工补哈希。报告仍不重跑命令、不认证需求来源；原始命令与退出码需要独立留存。仅工具hash相同也不代表节点schema或目标n8n版本已验证。
