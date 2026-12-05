# weipaiban-edit

从模板创建一件微排版作品，或按编辑网址局部修改已有作品。

创建时先选模板。主题和模板一致就保留原文和图片；不一致则改文本和配色，并按图片名称、尺寸用官方 AI 素材替换，不看图。编辑时可以改图片、文本、富文本和矩形配色。换图默认仍是官方 AI 素材，也可以自己提供图片或点名生图技能。

入口与工作流见 [SKILL.md](SKILL.md)。

## 编辑网址

```text
https://weipaiban.cn/vectors/作品ID
https://weipaiban.cn/editor/作品ID
```

`/links/` 开头的是预览链，不能用来改作品。

## 获取密钥

读作品、取素材、上传图片和提交修改都要读取环境变量 `WEIPAIBAN_API_KEY`。

1. 登录 [微排版](https://weipaiban.cn)。
2. 打开 [API 密钥](https://weipaiban.cn/settings/api-keys)，创建或复制一把以 `sk-` 开头的密钥。
3. 把它设到当前环境，例如：`export WEIPAIBAN_API_KEY=sk-...`

密钥只放在环境变量里。不要贴进对话，也不要写进任务文件。

## 开源

源码仓库：[https://github.com/21epub/weipaiban-edit-skill](https://github.com/21epub/weipaiban-edit-skill)

许可证：[Apache License 2.0](LICENSE)。Copyright 2026 21epub。

SkillHub 详情页概述见 [overview.md](overview.md)。

## 交流群

使用问题可以进微信群。用微信扫描下面的二维码加入。

![微排版交流群二维码](https://github.com/21epub/weipaiban-edit-skill/raw/main/assets/contact-me-qr.png)
