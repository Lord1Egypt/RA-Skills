# xiaohongshu-ai

用于准备小红书图文笔记、检查本地 MP4 及按授权投稿。完整流程见 [SKILL.md](SKILL.md)。根目录和 OpenClaw 目录均可独立使用，选择其中一个。测试会校验两份代码和说明一致。

## 升级到 2.0 系列

- 过去省略 `--dry-run` 会直接投稿。现在默认本地预览，`--yes` 和 `--verbose` 已移除。投稿需要本次预览的摘要，私密和公开都必须有用户明确授权。
- 预览只需 Python 3.11+，不加载账号凭据。仅在需要相应操作时，在独立环境安装下表依赖。不要把密钥、Cookie 或真实的投稿素材放进代码仓库。
- 移除自定义 `--ark-base-url`。不接受非默认 `OPENAI_BASE_URL` 或 `ARK_BASE_URL`。每次生成使用空目录，避免把旧卡片混入新笔记。
- 不再打印底层发布响应。`--debug-json` 只写入一个新文件，内容限于笔记 ID、私密标志和预约时间。

| 操作 | 经本地测试的依赖 | 环境变量与数据去向 |
| --- | --- | --- |
| 本地预览 | Python 标准库 | 不联网，不读取密钥 |
| 生成文案 | `openai==3.68.0` | 仅向选择的 OpenAI 或火山方舟提交文案请求，使用 `OPENAI_API_KEY` 或 `ARK_API_KEY` |
| 生成图片 | 再安装 `Pillow==13.0.0` | 向同一服务发送图片提示，生成调用可能计费 |
| 提交图文或视频 | `xhs==0.2.13` | 用完整的 `XHS_COOKIE` 会话向小红书上传所选媒体和文案，凭据泄漏可能危及整个账号 |

权限由宿主环境控制。只允许访问本次任务所指定的文件和目录。预览无需写文件或访问网络。生成时只为选择的服务注入凭据，投稿时仅提供小红书会话。不要为本技能预先授予通用命令执行权限。

## 先在本地检查

```bash
python3 scripts/publish_xhs.py --title "午后的窗边" --images ./cover.png ./card_1.png --dry-run
python3 scripts/publish_xhs.py --title "午后的窗边" --video ./walk.mp4 --cover ./poster.jpg --dry-run
```

默认私密。标题 1–20 字，正文最多 1000 字，话题最多 10 个。可用 `--desc-file` 指定 UTF-8 正文。图文按指定顺序使用 1–9 张图片，支持 PNG、JPEG、WebP。使用 `--images-glob "./rain-set/*.png"` 时 `cover` 优先，其余按自然顺序排列。配合 `--require-image-count` 核对总数。

视频与图文互斥。xhs 0.2.13 的单个 MP4 上传上限是 5 MiB。省略封面时，库会尝试获取首帧，`--video-wait-time` 默认为 3 秒。脚本只检查文件头和容器结构，投稿前请查看原图并播放视频。

预览会显示正文、路径、时间及 SHA-256 摘要。确认目标账号、内容、权限、时区和用户授权后，将同一条命令中的 `--dry-run` 替换为 `--confirm-publish` 加预览摘要。摘要只验证提交内容，无法确认账号身份或真实授权。每次只提交一次。若网络异常、响应不明或回执保存失败，先查创作中心，避免重复提交。

## 可选的生成流程

仅在已获准使用外部模型和相应费用时运行。文案和提示词会离开本机，先移除敏感信息。

```bash
python3 scripts/generate_xhs.py --provider openai --input-file ./brief.txt --image-count 3 -o ./rain-set
python3 scripts/generate_xhs.py --provider ark --input-file ./brief.txt --skip-image -o ./rain-copy
```

| 服务 | 固定地址 | 默认文案模型 | 默认图片模型与尺寸 |
| --- | --- | --- | --- |
| OpenAI | `https://api.openai.com/v1` | `gpt-5-mini` | `gpt-image-2`，1024×1536，比例 2:3 |
| 火山方舟 | `https://ark.cn-beijing.volces.com/api/v3` | `doubao-seed-2-0-pro-260215` | `doubao-seedream-4-5-251128`，2K |

在需求中写明目标语言或双语要求，未指定时沿用输入语言。文字描述限 32000 字符，文件输入仅接受本地普通文件。模型会收到保留文案语言和文字系统的提示，交付前仍需核对实际图片。

每次最多请求一次文案和九次图片。SDK 的请求超时参数为 300 秒，流式响应仍可能持续更久。按 [OpenAI Python SDK 的重试说明](https://github.com/openai/openai-python#retries) 设置 `max_retries=0`，避免重试已计费的请求。

通过 `--provider` 选择服务。若未指定，脚本会查看 `XHS_PROVIDER`、`XHS_IMAGE_PROVIDER`，再按 OpenAI、方舟的顺序检查可用密钥。可用 `--text-model`、`--image-size`、OpenAI 的 `--image-quality` 或方舟的 `--volcengine-watermark` 调整参数。模型是否可用取决于服务端和账号权限。

`--image-count` 包含封面。清单 `manifest.json` 最后写入，记录 `images` 顺序和使用的模型。只生成文案时图片列表为空。模型返回页数与请求不符时，不继续调用图片服务。已发出的调用可能计费，请先确认费用再决定是否重新生成。

## 离线验证

在装有上述依赖的环境执行 `python3 -m unittest discover -s tests -v`。测试以模拟响应验证生成和投稿流程，不会实际生成付费图片或上传笔记。仅有标准库时会跳过图片解码测试。
