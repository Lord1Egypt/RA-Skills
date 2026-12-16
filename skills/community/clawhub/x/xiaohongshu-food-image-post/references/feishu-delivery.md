# 单篇飞书文档交付

## 单篇稿件格式

按顺序写入文档名、独立加粗的“标题”段、实际标题、加粗的“正文”段、正文各段、底部 10 个标签、加粗的“图片”段和 4 张成品图。图片按顺序逐张插入。正文不加入过程、来源台账、提示词或调用日志。只用已核实的店名和真实素材，不虚构亲历。无需访问旧文档。

## 首次环境检查与引导

1. 使用当前系统查找 `lark-cli`（Windows用Get-Command/where，macOS/Linux用command -v），并看版本。不存在则引导按[飞书官方CLI](https://github.com/larksuite/cli)安装对应系统版本；经用户单独授权后可按官方步骤协助安装，不能假装已安装。没有终端执行能力的Agent说明需换到支持CLI的环境，不拿HTML/ZIP代替。
2. `lark-cli skills read lark-shared`，检查 `lark-cli auth status --json --verify`。已有可用用户授权不重复申请。首次应用配置缺失按 `lark-cli config init --help` 引导；默认复用现有应用配置，不覆盖。若要新建应用、接入已有组织应用，按CLI当前输出完成用户侧操作，不索取明文Secret。
3. 用户身份缺权限则按实际错误的missing_scopes申请；首次可用 `lark-cli auth login --domain docs --domain drive --no-wait --json`。原样向用户展示授权URL，按当前CLI说明生成二维码，不把授权URL/设备码打包进Skill或稿件。用户完成后Agent亲自完成device-flow登录并复查。需人工授权时暂停依赖写入的步骤，保留已完成材料。
4. 写入前读取CLI自带匹配文档：`lark-cli skills read lark-doc`，以及 `references/lark-doc-create.md`、`references/lark-doc-xml.md`、`references/style/lark-doc-style.md`、`references/style/lark-doc-create-workflow.md`、`references/lark-doc-media-insert.md`、`references/lark-doc-fetch.md`（均通过 skills read lark-doc <路径>）。具体命令以实时help为准。本机验证版本1.0.76；不把某版本字段假定永远有效。

## 生成和交稿

内部输入JSON（图片已实际下载且检查通过），每个对象是独立一篇：

```json
{"date":"YYYY-MM-DD","notes":[{"id":"suzhou-01","city":"苏州","category":"美食测评","title":"本次核实后的标题","body":"真实依据支持的正文\n第二段","tags":["十个实际标签"],"images":[{"path":"images/01.png"}]}]}
```

实际必须10个不同标签、至少4张图片；上海/北京/广东按共同要求加对应地区标签。禁止把过程、参数塞入body。实际素材、店铺依据和检查记录保存内部目录；本地输入不是客户最终交付。

先整理标准稿件，脚本只准备内容、不访问飞书：

```bash
python3 scripts/build_feishu_drafts.py 本次目录/notes.json --output 本次目录/飞书待写入
```

准备完后创建并上传，调用方已获得用户“生成/交付飞书稿件”的授权可直接运行，不增加每篇确认步骤：

```bash
python3 scripts/publish_delivery.py 本次目录/飞书待写入/manifest.json --publish
```

脚本使用参数数组和stdin调用CLI，避免Shell拼接中文/引号；会先写状态再调用，创建一篇正文后按序上传图片并回读验证，只返回标准稿件。CLI文件路径只接受当前工作目录内相对路径，脚本为图片选择对应目录运行，适配macOS/Windows/Linux。`--parent-token`可选，只有用户指定目录才传；不擅自改权限、转移owner或发送消息。

默认无 `--publish` 只显示本地稿件摘要；`--check-cli`检查真实CLI安装授权。客户最终要的是飞书稿件，不是这个预览摘要。

## 重试与验收

每篇维护 `publish-state.json`，包含文档ID、URL、图片块ID与回读结果。已成功文档复用；已插入图片不重复上传。超时/响应不确定时标为needs_reconcile并停止，先通过CLI查已有文档和块，再修正内部状态；不直接重跑导致重复建稿/重复插图。完成文档需要修改时更新原文档，不再建相同副本。

每篇回读确认：实际文档URL、标准字段顺序、标题正文标签一致、实际图片数与返回token序列一致且不为空。回读不是视觉验收；Agent仍需确认图片在文档可读，受工具能力限制不能目检则单独说明。部分失败仅给已完成篇链接并说明剩余项，不能说整批完成。无权限时清楚指引授权，不能输出占位飞书链接。

本版删除原HTML构建器及说明；ZIP仅为安装完整Skill的分发包，不再作为内容稿件交付。

## 飞书额度不足时的已授权处理

飞书明确返回用户文件额度不足且用户已授权钉钉交付时按[钉钉交付](dingtalk-delivery.md)继续，保留相同标准格式，每篇独立文档。认证、权限、限流或网络错误仍先处理原问题，不自动切平台。
