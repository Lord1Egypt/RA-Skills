# 版本与升级

| 项目 | 值 |
| --- | --- |
| Skill | `huifu-subscription-pay 1.0.0` |
| API来源 | 订阅支付API(9.15)，2026-11-15 上传版，含 2026-11-24 单期查账修订 |
| 传输依据 | 给定Java Demo；不是斗拱三语言SDK |

Skill与Demo分别交付。升级时重新核对来源、字段全属性、签名向量、通知关联与跨产品路由；不能只变版本字符串。包内不依赖另一个Skill或维护目录。按用户指定的项目来源约定，所有主动请求默认附加`jpt-x-skill-source: hfss/1.0.0`，版本与本Skill同步；规则见[请求头策略](shared-request-header-policy.md)。显式来源配置原样透传。候选包与干净提交发布物区分。

2026-11-09候选修订：增加默认来源头及版本一致性检查。初版尚为1.0.0开发候选，本次产物使用新SHA/provenance和专项测试记录，先前复审记录保留为历史。

2026-11-10增加`jpt-x-skill-huifu_id`，取本次外层公共sys_id；按用户要求，Skill和PHP/Python Demo版本保持1.0.0，来源头仍为hfss/1.0.0。

2026-11-11新增完整Java Demo，默认带上述双头；Java/PHP/Python与Skill版本均保持1.0.0。Java8基线仅声明已验证的JDK 8、11、17、21，原Java7接口证据和新9方法实现分别表述。
