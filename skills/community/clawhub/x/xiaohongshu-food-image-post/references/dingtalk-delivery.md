# 飞书额度不足时改用钉钉

只在本次用户明确授权钉钉交付且确认账号后切换。没有该授权时保留本地草稿，暂停写入。格式、每篇4图和10标签不变，不退回HTML、ZIP或仅发外链。

## 何时切换

文件额度错误示例为 code=90003082，message明确含 `user file quota exceeded`，发生在创建文档的保存事务。只有这类明确的文件额度错误且本次授权涵盖钉钉才切换；登录失效、缺权限、频率限制、网络超时、未知错误不能当额度问题，不无限重试或绕过访问控制。

已有成功飞书稿不重复创建；未完成篇转钉钉。若飞书出现部分文档或图片已写入，内部记录原链接和状态，不删旧文档。写入结果不确定先核对，不以换平台掩盖重复操作风险。

## dws环境与当前账号

- 检查当前Agent是否能执行dws；没有则引导安装/启用钉钉CLI，按客户系统的官方安装渠道完成，不凭空编造下载地址，也不改成浏览器或手写HTTP模拟。
- `dws profile list --format json`，复用明确的当前账号；多账号没有默认时请用户选择，不能取第一项。使用返回的稳定profile=corpId:userId作为脚本参数，不把本机实际profile硬编码进Skill。
- 未登录时查 `dws auth login --help`，按当前设备扫码/Device Flow完成；已就绪不重登。不收集、导出或打包客户Token。
- 操作前查 `dws doc +create --help`、`dws doc +media-insert --help`、`dws doc +fetch --help`及相应 `dws schema --cli-path 'doc +create' --compact --format json`，按实时能力使用。所有dws命令带 `--format json`。

## 实际写入

优先用 `scripts/publish_delivery.py <manifest.json> --publish [--allow-dingtalk-fallback --dingtalk-profile <已确认profile>]`，默认先飞书，不跨平台。明确获准后才加 `--allow-dingtalk-fallback`，仅在明确的额度错误时改用钉钉。manifest由标准稿件整理脚本产生。

已在本次任务确认飞书额度不足、且需从已保存材料继续时，可直接：

```bash
python3 scripts/publish_dingtalk.py 本次目录/manifest.json --publish --profile <已确认profile>
```

脚本只通过dws操作钉钉：`doc +create`一次写入标准正文、`doc +media-insert`逐图上传、`doc +fetch --detail full`回读。不把图片URL写成占位文本，不以上传到云存储当已插图。用户已授权完整图文交稿时，图片写入的--yes用于兑现此授权；不扩展到消息发送、转移owner或改别人文档。

使用实际JSONML段落创建，标签直接存成文字。Markdown 输入的第一枚“#苏州美食”会被解释成h1，故不要重新用Markdown拼标签行；JSONML可避免该问题。回读检查完整段落顺序、标题、正文、10标签、每张图片src及数量，不只看success。

已建文档、每张已插图均写入dingtalk-publish-state.json，恢复时不重复创建或插图；pending写入必须先核对。成功篇保持，输入变更时定向更新原文档。失败时保留成品与状态，按CLI真实错误处理，不静默切成第三个平台。

## 交付前核验

交付前须逐篇回读标题、正文、标签和图片节点。报告实际图片尺寸、可访问链接与未完成项，不把请求尺寸或历史结果当作本次交付结果。
