---
name: gm-ssl-crypto-eval-audit
display_name: 政务信创国密 SM2/SM3/SM4 SSL 证书与密评四层量化核查评估器
version: "1.0.0"
description: Offline GM SSL inventory screening and four-layer weighted self-assessment. No certification.
description_zh: 按脱敏清单检查算法、协议、双证与有效期，汇总四层自评及否决项，生成整改清单。
examples_zh:
  - 核对门户签名证书与加密证书是否临期
  - 检查迁移前的旧协议、口令传输与密码机部署风险
---

# 政务信创国密 SM2/SM3/SM4 SSL 证书与密评四层量化核查评估器

仅供 GM/T 0054 与 GM/T 0024 辅助预检，不构成正式密评结论或密评机构认证。
适用于投标前清单复核、双证换发排期和整改复查。全部阈值、权重及否决规则均为**拟议 / PENDING_POLICY_PARAM**，须另行核对项目适用版本和要求。

## 运行

Python 3.10+，仅标准库。在仓库根目录运行。将下方示例保存为 UTF-8 的 input.json，允许 BOM。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一，路径 `-` 表示标准输入。`--format` 选 json 或 md（默认）。`-h` 或 `--help` 显示帮助。
成功默认退出 0。加 `--strict-exit` 后 CRITICAL 退出 2，CLEAN 和 WARN 仍为 0。输入或参数错误退出 1，错误写入 stderr。演示严格模式退出 2。

## JSON 输入

```json
{
  "as_of": "2026-07-01",
  "assets": [{
    "id": "Portal",
    "algorithms": ["SM2", "SM3", "SM4"],
    "protocols": ["TLCP"],
    "dual_cert_compatible": true,
    "certificates": [
      {"id":"Sign-A","role":"sign","algorithm":"SM2","not_before":"2026-01-01","not_after":"2026-07-31"},
      {"id":"Enc-A","role":"encrypt","algorithm":"SM2","not_before":"2026-01-01","not_after":"2027-01-01"}
    ]
  }],
  "layers": {"physical":90,"network":"75.5","device":80,"application":88},
  "controls": {"plaintext_password":false,"key_storage_authenticated":true,"hsm_present":true}
}
```

示例结果为 WARN，Sign-A 剩余 30 天，weighted_score 为 "83.38"，veto 为 false，严格退出 0。

示例中各级字段均必填。仅资产可按条件增加 rsa_bits。拒绝重复键、未知字段、null 与类型混用。数组长度 1 至 1000，日期为有效 YYYY-MM-DD。数字允许 JSON 数字或同格式字符串，整数部分最多六位，小数最多四位，禁用指数、前导加号、多余前导零、空白、布尔及非有限数。负零归零。

- as_of 为固定核查日。assets 中每项代表一个服务端配置。资产及证书 id 全局忽略大小写唯一，以 ASCII 字母开头，后接最多 39 个 ASCII 字母、数字、下划线或短横线。只用脱敏代号。
- algorithms 和 protocols 为字符串数组，忽略 ASCII 大小写，规范化后不得重复。算法限 SM2、SM3、SM4、MD5、SHA1、DES、3DES、RC4、RSA、ECDSA、AES、SHA256、SHA384、SHA512。SHA 后可加单个短横线。协议限 TLCP、TLS1.0、TLS1.1、TLS1.2、TLS1.3，TLS 后可插入单个空格或 v。仅当清单含 RSA 时必须提供 rsa_bits，填该配置最小 RSA 位数，正整数。
- certificates 每项 role 限 sign、encrypt、single（签名、加密、单证），每种至多一条。algorithm 为大写 SM2、RSA 或 ECDSA，须在算法清单内。not_before 不晚于 not_after。dual_cert_compatible 为申报的双证联调结果，布尔值。
- layers 为四项 0 至 100 自评分。physical、network、device、application 分别代表物理和环境、网络和通信、设备和计算、应用和数据。
- controls 为系统级布尔值，依次表示是否明文传输口令、密钥存储是否有认证、是否部署密码机。

## 边界与整改

|条件|级别及代码|
|---|---|
|MD5、SHA1、DES、3DES、RC4 或 TLS1.0、TLS1.1|CRITICAL，WEAK_ALGORITHM 或 OLD_TLS|
|RSA 位数小于 2048|CRITICAL，SHORT_RSA|
|RSA 等于或大于 2048，或其余非弱非 SM 算法|WARN，NON_SM|
|SM2、SM3、SM4 每缺一种|WARN，MISSING_SM|
|核查日早于生效日|CRITICAL，NOT_YET_VALID|
|核查日晚于截止日|CRITICAL，EXPIRED|
|有效期含首尾，截止日减核查日为 0 至 30 天|WARN，EXPIRING，超过 30 天无临期提醒|
|声明兼容但缺 SM2 签名或加密证书|CRITICAL，DUAL_CONFLICT|
|声明不兼容|CRITICAL，DUAL_INCOMPATIBLE|
|plaintext_password 为 true|CRITICAL，PLAINTEXT_PASSWORD|
|key_storage_authenticated 为 false|CRITICAL，UNAUTHENTICATED_STORAGE|
|hsm_present 为 false|CRITICAL，MISSING_HSM|

各层贡献为自评分乘 25% 。Decimal 精确相加后按 ROUND_HALF_UP 保留两位。未设及格线。任一 CRITICAL 独立否决，保留原始加权分。结构矛盾（如日期倒置、算法清单和证书冲突）按无效输入处理。

## JSON 输出

- title、disclaimer、policy 为标题、辅助预检声明和拟议标记。as_of 为核查日，rsa_min_bits、expiry_warn_days 为阈值。所有数值为普通十进制字符串。
- assets 各项含 id、algorithms、protocols（规范化）、rsa_bits（无 RSA 时为 null）、dual_cert_compatible、sm2_pair（是否同时具备 SM2 签名与加密用途，布尔值）、certificates。证书保留 id、role、algorithm、not_before、not_after，增加 days_left，可为负。controls 保留输入三项。
- layers 数组各项含 key（输入层键）、name（中文名）、score、weight_pct、contribution。weighted_score 为加权总分。
- veto 为否决布尔值。status 取最高级 CRITICAL 或 WARN，无提示为 CLEAN。alerts 数组每项含 level（级别）、scope（资产代号或层面）、code、detail（触发详情）、action（整改建议），均为字符串。Markdown 按四层、控制项、资产证书和整改清单展示。

仅核对结构化声明，不解析自由文本、证书文件或密钥，不发起握手，不验证信任链、吊销状态、设备资质或真实联调结果。日期精度为自然日。未覆盖的算法或协议须另行复核。请勿输入真实业务标识、凭据或个人信息。
