# 小红书参赛帖

## 标题

外发密盾：本地文档敏感信息检查与脱敏

## 正文

合同、报价单或者工单截图发出去前，我总会多停一下：页脚的手机号删了吗？截图里的邮箱呢？日志里的 Token 会不会一起带出去？

靠肉眼一页页找，很容易漏。可如果为了检查，再把整份文档传到云端，心里也不踏实。

这也是我做「外发密盾」的原因。

在 Qoder 里直接说“检查这份 PDF 能不能外发”，它会在本地调用 Skill，跑 OCR、识别敏感信息、给出风险等级，再生成报告和脱敏副本。源文件不动，也不用把文档上传出去。

我拿一份合成 PDF 跑了一遍，结果是 high，命中 5 项，耗时 282.72 ms。报告和脱敏副本都正常落盘，源文件修改时间也没变。

PDF 脱敏还有个容易踩坑的地方：盖上黑框不等于删掉内容，下面的字可能还是能复制。所以外发密盾会直接移除命中的文本层。项目目前有 17 项自动化测试，本地通信、策略限制、现代令牌识别、正则超时、资源预算和脱敏复核都测到了。

想试的话，技术文章和公开 Skill 放在下面：

技术文章：
https://modelscope.cn/learn/435287

公开 Skill：
https://www.modelscope.cn/skills/a18976231571/local-doc-guardian/summary

@OpenVINO中文社区 @魔搭ModelScope社区

#英特尔 #openvino #魔搭 #agentic #skills

## 配图顺序

1. `docs/assets/xiaohongshu/01-cover.png`
2. `docs/assets/xiaohongshu/02-workflow.png`
3. `docs/assets/xiaohongshu/03-qoder-proof.png`
4. `docs/assets/xiaohongshu/04-engineering.png`

## 发布前检查

- 两个官方账号都已正确 @ 到蓝色账号链接，而不是仅输入纯文字。
- 五个指定话题都已从话题联想中选中。
- 文章链接和 Skill 链接完整、可复制。
- 公开账号无个人隐私、测试密钥或真实客户文件。
- 发布后把小红书作品链接补到比赛材料记录中。
