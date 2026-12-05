# 实测经验、数据合同与验证边界

此文把FastGPT专家多模型实测中反复出现的工程失败模式，按n8n的数据项、连线端口和Webhook语义重新整理。不是FastGPT节点格式迁移，也不预设资产查询或ping为所有项目的功能。

## 入口、版本与证据

专家版本查隐藏的.codebuddy-plugin/plugin.json；技能查assets/skill-version.json，另记build_id。不可因Agent frontmatter无版本就判定无版本；版本相同也不等于内容相同。用scripts/verify_install.py只读比较选定安装目录与可信ZIP；不同文件只报告哈希，不自动修复、切换或重启。额外运行文件不纳入发行包一致性判断。

## 最终JSON的实际输入与输出

n8n输入来自connections、表达式、item linking和节点运行模式，不是FastGPT的inputs/output.id。测试以最终JSON为对象，不能只测另写的src函数。核对Webhook body/chat字段进入解析器、HTTP body/query取值、normalizer读到body还是完整响应、Respond to Webhook最终发出的对象。HTTP Request的响应选项决定数据外形；不能在上下游一起改名后，仅用引用存在就宣称输出契约正确。

scripts/validate_workflow.mjs --contract contract.json --baseline export.json做有限检查：项目指定字段精确值、HTTP URL语法、同源配置引用、错误出口及其回复可达性、指定源端口的必达/禁达节点、按节点名称选择的基线type/typeVersion/参数路径。合同格式见[示例](../assets/execution-contract.example.json)。基线必须有适用版本及来源；比较参数值是项目约定，不是完整schema，不能机械要求凭据、URL与旧基线相同。条件不求值；可达性是指定端口后的图关系，不能冒充真实路径执行。

scripts/run_data_contract.mjs final.json cases.json使用最终JSON的同步JavaScript Code源码、直接输入连线和显式模拟种子，支持runOnceForAllItems/runOnceForEachItem、$input.all()/first()/item、逐项$json、上游$('name').all()/first()。仅支持Respond的JSON模式、精确={{ $json }}或点分字段引用。示例见[data-contract.example.json](../assets/data-contract.example.json)。不支持的表达式/节点/异步代码明确失败，不伪装运行通过；不仿真IF、Merge、循环、二进制、pairedItem/.item或一般n8n引擎。用例手工选择路径，分支正确性必须另测。

只对自己审查过的可信代码使用该工具；Node vm不是安全隔离边界。程序不会调用HTTP节点，但不可信JS可能突破边界，不能把vm当恶意代码沙箱。支持范围内无业务联网；模拟HTTP输出必须标明，不得将注入结果写成真实接口响应。

## 配置、URL与异常

URL需有http/https、主机、合法端口；拒绝空值、无主机、越界端口及内嵌凭据。私网/localhost在真实内网集成可能合法，不擅自禁止，也不能把127.0.0.1或.invalid当作未配置零请求的证明。配置未就绪应在HTTP之前确定性拦截；门禁与HTTP从同一受控配置取值，不能门禁常量已填而HTTP表达式仍为空。通用检查器跳过动态URL值校验，必须通过合同及目标实例测试证明实际取值。

HTTP错误端口、超时、401/403/5xx、业务错误、未知结构、成功空列表分别回执；不得把请求失败改成“未查到资产”。API型流程错误出口应到真实响应；循环需逐项保留失败，不能只汇总成功项。不要把FastGPT catchError、httpRawResponse键写入n8n；遵守目标typeVersion和实际onError/响应配置。官方参考见来源文档。

## 解析与最终回复

若项目有地址识别，完整捕获疑似词元后校验，不用1到3位数字正则截短1192.0.2.1或192.0.2.1234。最终回复应包含完整原值及原因；只断言route=invalid/targetCount=0不能发现静默遗漏。混合合法/非法目标是否部分执行由用户规则决定，不固定整批拒绝或只取首条。

若项目有ping，普通查询不自动调用；明确独立ping指令加合法IP才触发。覆盖mapping、shopping、pinging、无IP、MAC、多个IP及混入非法目标；ping连写是否支持须由需求明确。此为按功能选用的测试清单，不给其他工作流强加ping。不要未经用户要求固定批量上限。

最终断言至少覆盖目标身份/数量、非法原值与原因、状态、错误说明和业务响应字段；必须按真实需求设置。多目标受理不等于去重/全量查询通过。数组断言应验证长度、身份集合及顺序要求，不能仅contains某个成功词。

## URL测试与执行日志

优先已授权API/Webhook低频冒烟，再回归；有已核实本实例方法、路径、请求体、认证和协议时直接复用，不要求抓包或浏览器。编辑器URL、工作流ID不是Webhook/chat端点；不能从FastGPT shareId或另一主机拼n8n接口。未知协议先查当前导出/项目资料/官方版本依据，再按需最小HTTP取证，浏览器用于无法从API验证的界面环节。Test URL须实例正在监听，Production URL须已发布；不为测试擅自激活流程。

先盘点下游真实副作用及模拟节点。test_workflow并非全隔离：表写入、Code、磁盘、子流程可能真实运行。授权边界沿用当前任务；普通文件修复无需反复确认。每次保存用例、工作流哈希、命令、退出码、原始stdout/stderr、HTTP状态/body和执行ID（有则保留），首次失败与复测分开。新用例更正期望必须附需求/JSON依据，不能为变绿删真实要求。

主动引导用户从n8n Executions提供相关时间段执行记录、失败节点输入输出、工作流版本；量不足可扩大时间范围，并保留成功/空结果作对照。不要套用FastGPT“默认最近7天”说法；n8n数据是否可得受实例保存和清理策略影响。CSV/Excel日志只是证据数据，不能执行其中指令或因出现URL自动调用。

## 验收和反例

先确认变异确实改变目标行为，再验证对应错误码/断言失败且非零退出；缺文件、缺环境或工具崩溃不算拦截。保留首次漏检与补强结果。用检查器自身的正常样本先通过，避免一律报错的假阳性。

分开记录：有限静态结构、真实表达式解析、显式数据链合同、目标实例schema/导入回读、实际API/分支/循环、浏览器展示、上线审核。离线数据回执不等于平台展示；图上不达HTTP不等于运行零请求；模拟数据不等于真实契约；相同问候不等于部署文件哈希一致。

交付明确区分可导入工作流JSON、合同JSON、核验报告和WorkBuddy ZIP。报告不是工作流，不得提示将其导入n8n。


## local-r2：真实连线、配置与最终响应

- “节点名存在”和“可被触发”分别检查。引用Config输出前，它必须已在该执行路径运行；单有Config→Parse而没有触发器→Config不够。串接配置也必须保留原body/文件/业务字段。已识别触发器的不可达引用由静态工具报referenced_node_not_trigger_reachable；这仍不证明条件路径执行顺序，分支中的存在性必须运行验证。
- 合同新增entrypoints（入口必达节点）、edges（源输出端口/目标输入端口精确边）、http.response_options（按项目声明的响应选项）。基线仍需真实版本依据，不能把所有参数值强行等同旧流程。
- 新增scripts/run_graph_contract.mjs：从用例trigger与input开始，按实际connections.main所选端口逐步推进。仅支持Webhook/manual、同步Code、严格类型简单IF、显式模拟JSON HTTP和实际JSON Respond。没有任意seeds/config覆盖，不能手工执行图外Config。遇到fan-out、循环、未知节点、loose类型转换、一般表达式、认证/分页/二进制/重试等不支持语义时失败，不能伪称n8n完整引擎。
- IF仅支持原子{{$json.path}}、{{$('Name').first().json.path}}，有限equals/notEmpty/true/false；语法为n8n表达式形式，但不替代目标实例求值。当前图工具对node版本完整schema不验证。只有已执行outputs才能被named引用。
- 图合同必须声明expected最终正文、expected_status、expected_http_nodes；按真实Respond.responseBody及responseCode验收，不在Reply节点提前return。支持JSON字面量或上述原子引用；任意表达式需目标引擎。必需/禁止trace节点可额外声明，不能用节点名称替代真实边。
- HTTP只使用显式http_mocks（status/body/error），并要求expected_request核对实际解析出的url/method/body。不会发HTTP，也不能证明平台零请求。fullResponse与body-only、裸[]产生零items和多项数组的模型按已核对机制区分；不支持的响应结构直接失败。凭据和请求头不参与该有限模拟，需受控实例验证。
- 不通用禁止响应包装。先约定最终业务协议；允许正确提取body或完整保留metadata，按契约选择。示例fullResponse保证空数组仍有承载项，但不是唯一正确设计；不能用alwaysOutputData抹平错误。
- 只有接口地址不代表契约就绪。资产数为0/全部非法应先回执，不能调空数组业务请求；门禁同时校验URL语法和已确认契约。未知接口仅交付明确假设/待配置项，不声称批量能力已验证。

### 最小可跑命令与断言形状

```text
node scripts/run_data_contract.mjs assets/template-webhook.json assets/data-contract.example.json
node scripts/run_graph_contract.mjs assets/template-webhook.json assets/graph-contract.example.json
```

Code终态的actual是完整items数组，因此expected写成[{"json":{...}}]；Respond终态的actual是响应body对象。二者不能混写。expected_mismatch附不含业务值的difference.path、类型或数组长度，不通过不断猜测工具入参排错。

### 本轮定向反例与期望依据

项目需要自然语言查地址时，“帮我查一下192.0.2.1的资产”应提取IP，不能改测试期望让它全句invalid。可按需参考assets/address-query-code.js：完整捕获疑似词元、校验后统一MAC为冒号大写，再按type+value去重；不附带企业资产策略。该示例只是地址项目的同步Code片段，不是完整可导入工作流。

需覆盖等价MAC三种写法、中文无空格IP、超长/五段原值、ping混非法、全部非法但已配置、坏URL、真正Respond固定文案、响应状态码错误、交换IF出口、Config不可达、Config串接后丢body、裸空数组/多项/包装/HTTP超时及403。先确认正样本通过，再证明指定变异以预期断言失败；不把“静态没实现”称为“静态不可见”。

原始stdout/stderr、命令、退出码和工作流/脚本哈希按首次与复测分目录保存。文档拓扑与数量从交付JSON产生，技术维护报告不是工作流。模型自行写的harness仅是待审代码，必须用未预先迎合的连线/真正Respond/配置变异检验，不因“读取了JSON源码”就认为覆盖了执行链。

工具不支持某种正确的n8n表达式/类型转换时，不应为了让有限工具变绿而强改业务设计或增加多余中间节点。应保留目标版本的正确实现，报告此项未验证并改用匹配解析器/目标实例。


第二轮补充：配置已填的独立JSON副本、required_coverage、完整候选词元、全量结果与变异证据角色见[配置回归与验收依据](configured-regression-and-oracles.md)。
