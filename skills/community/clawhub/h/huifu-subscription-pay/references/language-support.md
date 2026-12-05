# Java / PHP / Python接入选择

三语言示例统一以每接口独立文件和场景函数组织，显式参数、中文字段注释、具名调用、实际返回分支均在该文件。每种语言有9个主动接口的23个场景和5类通知各3个场景；按对应语言页选择运行入口。公共签验与传输通过Util共享；独立Skill生成代码时遵循同样的可读结构，不依赖Demo目录。

本Skill支持按调用方指定的Java、PHP或Python生成KAC代码。三语言共用9个主动接口、5类后台推送和2类交易异步的字段定义；第15项不覆盖。先选业务接口，再读取一种语言的接入页及公共协议，不要求安装其他语言运行时或另一Skill。

| 语言 | 按需参考 | 现有可运行资料 | 边界 |
| --- | --- | --- | --- |
| Java | [Java接入](java-integration.md)、[原Demo证据](java-demo-evidence.md) | 独立Java Demo，9个主动方法和5类推送，Java8基线，验证JDK 8/11/17/21 | 按资料实现的示例，不是官方SDK；原Java ZIP仍只有7个直接调用证据 |
| PHP | [PHP接入](php-integration.md) | 独立PHP Demo，9个主动方法和5类推送 | 按资料实现的示例，不是官方SDK |
| Python | [Python接入](python-integration.md) | 独立Python Demo，9个主动方法和5类推送 | 按资料实现的示例，不是官方SDK |

Java/PHP方法名是本项目适配层约定，不是官方SDK类名；Python使用下表snake_case。路径、字段、条件以各业务页为准。

| 接口页 | Java/PHP适配方法 | Python方法 |
| --- | --- | --- |
| subscription-open | openSubscription | open_subscription |
| subscription-query | querySubscription | query_subscription |
| multiperiod-query | queryMultiperiod | query_multiperiod |
| bill-query | queryBill | query_bill |
| subscription-stop | stopSubscription | stop_subscription |
| bill-stop | stopBill | stop_bill |
| refund | refund | refund |
| refund-query | queryRefund | query_refund |
| sms-send-record | recordSms | record_sms |

无需其他语言运行时即可用[固定规范化向量](canonical-json-vectors.md)核对输出UTF-8字节；跨语言互验签是维护者的额外验证。三语言共同遵循[签验传输](protocol-and-crypto.md)、[默认来源头](shared-request-header-policy.md)、[通知](notify-transport.md)、[状态幂等](state-and-idempotency.md)。请求金额/日期/流水保持String，HTTP公共层默认带`jpt-x-skill-source: hfss/1.0.0`，并必带`jpt-x-skill-huifu_id`，原样等于本次外层sys_id且无独立覆盖项。同步验签后保留完整解析数据，不执行字段表校验、金额转换或请求一致性检查；推送验原字符串并持久化后ACK；custom_notify_url两类未知传输暂不实现接收器，使用查单补偿。

Skill包无需包含独立Demo、原Word或原Java工程才能指导生成。Demo只在用户提供或仓库可用时作为可选实现参考。密码学互通验证不等于完整网关联调；新Java完整9方法与原Java的7个直接示例证据需区分；三语言离线通过均不能补齐未知交易异步协议。

接口文件名带Demo，工具带Util，通知带Asyn；每个接口可独立启动，具体命令见语言页。Demo不包含数据库、通用流程入口或重复examples目录；测试代码和test_data由仓库维护，不随Demo分发。在线资料入口见[来源索引](source-index.md)。
