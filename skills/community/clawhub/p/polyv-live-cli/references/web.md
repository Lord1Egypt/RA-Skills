# 观看页配置

命令族：`web`

用途：观看页基础信息、菜单、分享、通用设置、观看页鉴权、观看页打赏，以及账号级通用图片资源上传。

执行前必须先运行：

```bash
<CLI> web --help
```

help 描述：Manage watch page configuration

## 直接子命令

- `web auth`: Watch condition and authorization APIs
- `web donate`: Watch page donate APIs。调用旧版 v3 接口，新版后台的打赏设置用 `donate config get`
- `web image-upload`: Upload common image assets
- `web info`: Watch page basic info
- `web menu`: Watch page menu APIs
- `web setting`: Watch page common settings
- `web share`: Watch page share APIs

## 通用图片上传

`web image-upload` 对应 `/live/v3/common/upload-image`，用于上传频道图标、直播封面、播放器 logo、管理员/助教头像、授权二维码、暖场图、广告图、打赏图标、邀请卡、菜单图片、AI 抠像背景图等通用图片资源。旧入口 `web setting image-upload` 仅作为兼容别名保留，新任务优先使用 `web image-upload`。

```bash
<CLI> web image-upload --type logoImage --files /path/to/logo.png --force -o json
```

`--type` 按用途选，只有下表的取值，写别的会在发请求前报错（`type must be one of: ...`，退出码 1）：

| `--type` | 用途 | 建议尺寸与限制 |
|---|---|---|
| `coverImage` | 频道图标（直播间图标） | 140×140，jpg / jpeg / png，不超过 2M |
| `splashImage` | 直播封面（直播引导图） | 750×1334，jpg / jpeg / png，不超过 2M |
| `logoImage` | 播放器 logo | 不大于 140×50，jpg / jpeg / png，不超过 2M |
| `adminAvatar` | 聊天室管理员头像 | 140×140，不超过 2M |
| `assistantAvatar` | 助教头像 | 140×140，不超过 2M |
| `authCodeImage` | 授权观看二维码图片 | 不超过 200K |
| `warmImage` | 暖场图片 | 1280×720，jpg / jpeg / png / gif，不超过 2M |
| `adImage` | 广告栏图片 | 750×120，png / jpg 等，不超过 2M |
| `startAdImage` | 片头广告图片 | 1280×720，不超过 4M |
| `stopAdImage` | 暂停广告图片 | 1280×720，不超过 4M |
| `goodImage` | 打赏图标 | 180×180，不超过 300K |
| `invitationImage` | 邀请卡图片 | 750×1334，jpg / jpeg / png，不超过 4M |
| `menuImage` | 频道菜单图片 | 不超过 2M |
| `cameraImage` | AI 抠像背景图（开播端功能配置里的「设置AI抠像背景图」） | 1280×720，png / jpg，不超过 2M |

> 前 13 行的取值和限制来自公开接口文档。`cameraImage` 公开接口文档没有列，取自后台「角色权限 → 功能配置」上传 AI 抠像背景图时用的类型和限制。上传后把返回的图片地址写进 `channel role config-update` 的 `aiVirtualBgUrl`，恢复默认图的做法见 channel-management.md「角色权限-功能配置」。

- `-o json` 返回图片地址数组，`--files` 里有几个文件就有几项，单图取第一项。地址可能是 `//liveimages.videocc.net/...` 这种协议相对地址，补上 `https:` 再用。
- `--files` 逗号分隔，一次最多 6 个文件。
- 上传后的图片是账号级的对象，没有删除命令：只在确实要换图时上传，不要拿上传来试探取值或做演练。

## 使用规则

- 需要输出给用户或后续处理时，优先加 `-o json` 或 `--output json`，但必须以 help 是否支持为准。
- 写入、删除、推送、启停、导入、批量处理类子命令必须先确认；命令支持 `--force` 时，只有用户明确授权才使用。
- 参数名、短参数和必填项必须从最深层 `--help` 获取，不要从本文件猜测。
