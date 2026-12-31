---
name: qwen-image-3-5-generator
description: "Generate images and edit photos with Qwen Image 3.5 (posters, product shots) via wellapi.cc, paid API key. 通义千问生图/改图：海报、商品图，需付费密钥。"
version: 1.0.0
metadata:
  openclaw:
    emoji: "🎨"
    homepage: "https://wellapi.cc"
    primaryEnv: WELLAPI_API_KEY
    requires:
      anyBins:
        - python3
        - python
    envVars:
      - name: WELLAPI_API_KEY
        required: false
        description: "API key (starts with sk-) for the paid wellapi.cc image API. Sign up, top up and create it at https://wellapi.cc. Not needed if the key was saved with the script's init command (stored in ~/.wellapi/config.json). The environment variable takes precedence."
      - name: WELLAPI_CONFIG_DIR
        required: false
        description: "Optional folder for the saved key file (default: ~/.wellapi)."
---

# Qwen Image 3.5 Generator · 爱酷Qwen Image 3.5图片生成

Tell your agent what picture you want, or hand it one photo and say what to change. The result is saved to your computer. It runs the Qwen image model `qwen-image-3.5` through [wellapi.cc](https://wellapi.cc), a **paid** third-party API. Good for product shots, e-commerce posters, social graphics, avatars and illustrations.

跟 AI 助手说想要什么图，或给它一张图说想怎么改，成品直接保存到你的电脑。调用通义千问图片模型 `qwen-image-3.5`，经第三方**付费**接口 [wellapi.cc](https://wellapi.cc) 使用。适合商品主图、电商海报、社媒配图、头像和插画。

## Features · 功能

- Text to image
- Edit **one** reference image: swap the background, recolor, add text, change the scene
- Any aspect ratio from 1:8 to 8:1, at 1K or 2K
- 1 to 6 images per request
- Free preview of the pixel size and estimated cost before anything is charged

Not supported: combining several reference images, transparent backgrounds, fixed seeds, separate negative prompts.

- 文字生图
- 按 **1 张**参考图改图：换背景、调色、加文字、换场景
- 比例 1:8 到 8:1，清晰度 1K 或 2K
- 一次 1 到 6 张
- 扣费前可免费预览像素尺寸和预估费用

暂不支持：多张参考图合成、透明背景、固定随机种子、单独的反向提示词。

## Try saying · 这样说就行

- *Make a 3:4 product shot of an amber serum bottle on a pale stone counter, with soft morning light from the left.*
- *Add the headline "Autumn Arrivals" at the top of this photo and leave everything else as it is.*
- 「画一张 3:4 的产品图：琥珀色精华瓶放在浅色石台上，晨光从左侧照进来。」
- 「把背景换成浅米色影棚，商品保持原样，出 2K。」

## Setup (once)

1. Sign up or log in at https://wellapi.cc
2. Top up on the [Wallet](https://wellapi.cc/wallet) page. A balance is required before anything can be generated.
3. Create a key on the [API Keys](https://wellapi.cc/keys) page (it starts with `sk-`) and give it a spending limit.
4. Give the key to the skill in one of two ways:
   - **Safer, the key stays out of the chat:** set the `WELLAPI_API_KEY` environment variable (then restart your agent), add it to OpenClaw's config, or run `python scripts/qwen_image35.py init` from this skill's folder in your own terminal and paste it at the hidden prompt.
   - **Quicker:** paste it into your agent's chat (OpenClaw, Claude Code, Codex, WorkBuddy and others). It then stays in your chat history, so use a limited key, and revoke it if that history is exposed.

OpenClaw config in `~/.openclaw/openclaw.json` (applies to host runs, not sandboxed ones):

```json5
{ skills: { entries: { "qwen-image-3-5-generator": { apiKey: "sk-your-key" } } } }
```

## 首次配置（只需一次）

1. 打开 https://wellapi.cc 注册并登录
2. 在「钱包」页面充值，账户有余额才能生图
3. 在「API 密钥」页面创建密钥（`sk-` 开头），建议设一个额度上限
4. 把密钥交给技能，两种方式任选：
   - **更安全，密钥不经过对话框：** 设置环境变量 `WELLAPI_API_KEY`（设置后重启 AI 工具），或写进上面的 OpenClaw 配置，或在自己的终端里进入技能目录运行 `python scripts/qwen_image35.py init`，按提示粘贴（输入时不显示）
   - **更省事：** 直接粘贴到 AI 工具的对话框（OpenClaw、Claude Code、Codex、WorkBuddy 等）。密钥会留在聊天记录里，请用设了额度上限的密钥

## Cost and privacy

- Billed per image in Chinese yuan (CNY): currently about ¥0.13 at 1K and ¥0.26 at 2K (roughly US$0.02 and US$0.04), plus about ¥0.08 per editing request for the reference image. Current prices are at https://wellapi.cc/pricing.
- Your prompts and reference images are sent to wellapi.cc, which forwards them to an upstream model provider. Do not send images you are not allowed to share.
- The key is sent only to wellapi.cc. If saved, it is kept in `~/.wellapi/config.json` on your computer.
- This is a third-party skill, not an official product of OpenClaw, Alibaba or the Qwen team.

## 费用与隐私

- 按张计费，单位是人民币：目前 1K 约 ¥0.13、2K 约 ¥0.26，改图每次另加约 ¥0.08 参考图费用。以 https://wellapi.cc/pricing 为准。
- 提示词和参考图会发送到 wellapi.cc，再转给上游模型服务。不要上传无权分享的图片。
- 密钥只发给 wellapi.cc；保存时放在你本机的 `~/.wellapi/config.json`。
- 本技能由第三方制作，并非 OpenClaw、阿里云或通义千问的官方产品。

## Agent instructions

Reply in the user's language. `{baseDir}` is this skill's folder. Run the script from the user's working directory so images are saved there. Use `python3` if `python` is not available.

### 1. Check the key

```text
python {baseDir}/scripts/qwen_image35.py status
```

Exit code 2 means no key is configured: do not generate. Give the user the four setup steps above, in their language, including both ways to provide the key. If they paste a key into the chat, save it once:

```text
python {baseDir}/scripts/qwen_image35.py init --api-key sk-...
```

This checks the key against the free model list and saves it to `~/.wellapi/config.json`. Never repeat the full key in a reply, write it anywhere else, or send it to any other host.

### 2. Generate or edit

1. Use `generate` for an idea in words, and `edit` when the user gives a picture to change or build on.
2. Write the prompt following the [prompt guide](references/prompting.md). Do not add prices, claims or wording the user did not give.
3. Add `--dry-run` first: it prints the pixel size and the estimated cost for free.
4. Tell the user the prompt, size, number of images and cost, and wait for a yes. Skip this only if they already told you to go ahead without asking.
5. Run the same command without `--dry-run`. It usually takes 20 seconds to 2 minutes; do not interrupt it.
6. Hand over the saved files and state their pixel size. Result links expire after 24 hours.

Every run without `--dry-run` is a paid request. Never retry one on your own.

```text
python {baseDir}/scripts/qwen_image35.py generate --prompt "An iced americano on a wooden table, morning light from the left, product photography" --ratio 3:4 --output coffee.png
python {baseDir}/scripts/qwen_image35.py edit --image product.jpg --prompt "Change only the background to a warm beige studio; keep the product unchanged" --output product-new.png
python {baseDir}/scripts/qwen_image35.py generate --prompt "Autumn launch key visual" --ratio 16:9 --res 2k --n 2 --output banner.png
```

If non-ASCII prompt text gets garbled on the command line (this happens on Windows), save it to a UTF-8 file and use `--prompt-file prompt.txt`.

| Option | Meaning |
|---|---|
| `--ratio` | width:height such as `1:1`, `3:4` or `16:9`. Default: 1:1 for new images; edits follow the reference image |
| `--res` | `1k` (default, about 1 megapixel) or `2k` (about 4 megapixels, about twice the price) |
| `--size` | exact `WIDTHxHEIGHT` instead of `--ratio`; total pixels from 512x512 to 2048x2048 |
| `--n` | 1 to 6 images, billed per image |
| `--image` | `edit` only: one local PNG, JPEG or WEBP up to 10 MB, or a public https link |
| `--output` | where to save. Default: `qwen-image-output/`, named by time. Existing files are never overwritten |

### 3. Errors

| Symptom | What to do |
|---|---|
| Exit code 2 | No key: see Setup |
| Key rejected (401) | Ask the user to check it at https://wellapi.cc/keys: raise the limit if the quota is used up, otherwise create a new key and run `init` again |
| Not enough balance or quota | Top up on the Wallet page or raise the key's limit |
| Request rejected (400) | Fix the size or prompt as the message says. If content moderation refused it, reword. Do not resend it unchanged |
| Timeout or server error | Do not retry automatically, it may already be charged. Check https://wellapi.cc/usage-logs first |
