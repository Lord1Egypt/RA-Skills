# 提交表单文案草稿

以下内容不包含姓名、手机号、地址、微信、邮箱等个人字段，发布前再由参赛者补充。

## 作品名称

外发密盾：本地文档敏感信息检查与脱敏

## 作品简介（约 250 字）

外发密盾是一项面向 Qoder、WorkBuddy、TRAE Work 等生产力 Agent 的本地文档安全 Skill。用户只需说“检查这份合同能否外发”，Agent 即可调用本地常驻服务，对图片、扫描件和 PDF 运行 OpenVINO 加速的 PP-OCRv4，识别身份证号、手机号、邮箱、银行卡号、API Token、GitHub/Bearer/JWT 令牌及密级标记，并输出风险等级、推荐动作、命中位置和可审计报告。用户显式请求脱敏时，系统会生成新的 PDF 或图片副本，原文件保持不变。所有模型、文件、缓存和日志均留在 localhost，不上传云端。v0.3.0 使用限长 JSON 命名管道、PDF 单页与累计像素预算、自定义正则超时及命中上限，并通过 17 项自动化测试和真实图片/PDF 回归。

## AI 模型说明

使用 PP-OCRv4 的文本检测、方向分类和文字识别 ONNX 模型，通过 OpenVINO Runtime 在本地编译执行；设备选择使用 AUTO，并保留 CPU 回退。身份证校验位、银行卡 Luhn 校验和组织自定义敏感词规则用于提高识别精度与可审计性，不依赖云端 API。

## 链接字段

- 研习社文章链接：https://modelscope.cn/learn/435287
- Skills 中心链接：https://www.modelscope.cn/skills/a18976231571/local-doc-guardian/summary
- 小红书链接：可选，待发布
