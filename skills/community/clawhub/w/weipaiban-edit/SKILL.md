---
name: weipaiban-edit
slug: weipaiban-edit
displayName: 微排版作品编辑
description: 微排版官方技能，从模板克隆一件作品，或按编辑网址局部修改已有作品。创建时搜索并选择模板；主题与模板一致则保留原文和图片，不一致则改文本、配色，并按图片名称和尺寸用官方 AI 素材替换，不看图。编辑时可改图片、文本、富文本和矩形配色。当用户要从模板创建微排版作品、改已有作品、贴上编辑网址、替换图片或运行 /weipaiban-edit 时使用。
summary: 从模板克隆微排版作品，或按编辑网址局部修改图片、文本、富文本和配色。
version: 0.3.2
tags: [微排版, 模板创建, 作品编辑, 编辑网址, 富文本, 配色]
license: Apache-2.0
homepage: https://github.com/21epub/weipaiban-edit-skill
iconUrl: https://skillhub-1388575217.cos.accelerate.myqcloud.com/skill-icons/uploads/443801/e554847135344610b175d738b6bb40c1.png
metadata:
  openclaw:
    emoji: '✏️'
    requires:
      bins:
        - python3
      env:
        - WEIPAIBAN_API_KEY
    primaryEnv: WEIPAIBAN_API_KEY
    optionalEnv:
      - WEIPAIBAN_API_BASE
    externalServices:
      - weipaiban.cn
    writes:
      - /tmp/weipaiban-edit-*/
---

# 微排版作品编辑

做两件事：从模板创建一件作品，或编辑用户自己的已有作品。

`SKILL_DIR` 是本文件所在目录的绝对路径。脚本和参考都从这里读，不依赖当前工作目录。

## 路径与依赖

| 变量 | 何时需要 | 说明 |
| --- | --- | --- |
| `WEIPAIBAN_API_KEY` | 读作品、取素材、上传、提交 | `sk-` 开头，只从环境读取。用户在 [API 密钥](https://weipaiban.cn/settings/api-keys) 创建或复制 |
| `WEIPAIBAN_API_BASE` | 可选 | 默认 `https://weipaiban.cn` |
| `python3` | 全部脚本 | 必需 |

没有密钥或接口返回 401 时，告诉用户打开上面的密钥页，创建或复制密钥并设为环境变量。不要向用户索要密钥，也不要写进任务文件。

## 入口

先确定模式，写进 `meta.json` 的 `mode`。任务目录见 [task-contract.md](references/task-contract.md)。

- 用户贴了编辑网址：`edit`。复述是在编辑这件作品，然后走编辑模式。
- 用户说从模板创建，或直接给了要做的主题：`template`。复述是从模板创建，然后走模板模式。
- 都没说清：问「从模板创建作品」还是「编辑已有作品」，等回复。不要两头一起做。

## 编辑模式

只改用户点名的图片、文本、富文本或矩形颜色。

1. 目录已在且用户要接着改时，先读 `meta.json` 和 `elements.json`。否则：

```bash
python3 "$SKILL_DIR/scripts/fetch_work.py" --url "{编辑网址}"
```

接受 `/vectors/{作品ID}` 和 `/editor/{作品ID}`。`/links/` 预览链不能用来改作品。对话里只展示名称、类型和摘要。

2. ⏸️ 按 [elements.md](references/elements.md) 定位元素。换图读 [assets.md](references/assets.md) 的「挑图」，默认一个 tag 的官方 AI 素材。用户给出图片或点名生图技能时，那些元素改读 [upload.md](references/upload.md)。未点名时不查找、不调用其它生图技能。展示旧值 → 新值，确认前不要提交。

3. 确认后写入 `changes.json`，先 `--dry-run` 再提交：

```bash
python3 "$SKILL_DIR/scripts/apply_changes.py" --task-dir "{taskDir}" --dry-run
python3 "$SKILL_DIR/scripts/apply_changes.py" --task-dir "{taskDir}"
```

成功后给出 `editUrl` 和改了哪些元素。

## 模板模式

读 [template.md](references/template.md)。搜索并让用户选模板。主题与模板一致就只克隆。不一致才改文本、配色，并按名称和尺寸换图。换图读 [assets.md](references/assets.md) 的「模板创建」一节，不看图。

## 失败

| 情况 | 处理 |
| --- | --- |
| 401 | 请用户到密钥页更新 `WEIPAIBAN_API_KEY` |
| 403 | 未订阅且不是 developer |
| 404 | 核对作品 ID 和这把密钥是否属于该用户 |
| 429 | 稍后重试 |
| 素材接口失败 | 停止取图，不改拉全库。用户可以改 tag、改交图片或点名生图技能 |
| 上传失败 | 停在 [upload.md](references/upload.md)，失败的那张保持原图 |

字段细节见 [api.md](references/api.md)。

## 参考路由

- [模板创建](references/template.md)：选择模板模式后读取。
- [任务契约](references/task-contract.md)：建目录、续作、`changes.json`。
- [元素与补丁](references/elements.md)：定位元素、允许修改的字段、确认表。
- [AI 素材](references/assets.md)：换图且用户没有自己给图时读取。
- [图片上传](references/upload.md)：用户图片或点名生图需要入库时读取。素材库图片不读。
- [作品接口](references/api.md)：parser 读写失败时读取。
- [AI 素材接口](references/api-ai-assets.md)：取图脚本失败或要核对字段时读取。
- [OSS](references/oss-process.md)：得到可写入 `src` 的地址时读取。

## 来源与支持

这是技能本身的支持信息，不是作品内容。不要把二维码或本仓库地址写进作品。

- 开源仓库：<https://github.com/21epub/weipaiban-edit-skill>
- 微信交流群二维码见 [README.md](README.md) 的「交流群」。用户问如何加群或找支持时，把这一节指给用户。
- 整篇 SVG 互动图文用另一个技能 `weipaiban`。
