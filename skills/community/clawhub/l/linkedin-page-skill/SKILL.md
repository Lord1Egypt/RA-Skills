---
name: linkedin-page-skill
description: Manage a LinkedIn member account via the official LinkedIn REST API - publish text, image, and article/link posts, upload images, and delete your own posts. Use when the user wants to post to LinkedIn, share an update, upload a LinkedIn image, publish a link card, or manage their own LinkedIn content. Also reports token scope and proxy status.
allowed-tools: Bash
metadata:
  openclaw:
    emoji: "💼"
    requires:
      anyBins: ["python3", "python"]
      env: ["LINKEDIN_ACCESS_TOKEN"]
---

# LinkedIn Page Skill

用 LinkedIn 官方 REST API 以**本人会员身份**发帖、传图、发链接卡片和删除自己的帖子。只依赖 Python 标准库，不需要额外安装依赖。实际可用能力取决于你的 LinkedIn 应用被授予的 scope（发帖需要 `w_member_social`），以 LinkedIn 返回为准。

## 能力范围

| 操作 | 所需 scope | 说明 |
| --- | --- | --- |
| 发文本帖 | `w_member_social` | `POST /rest/posts`（失败时回退旧版 `/v2/ugcPosts`） |
| 发图片帖 | `w_member_social` | 先走 legacy Assets API `registerUpload` 上传，再 `/v2/ugcPosts` |
| 发链接/文章卡片 | `w_member_social` | `content.article`（`--article` 系列参数） |
| 删除自己的帖子 | `w_member_social` | `DELETE /rest/posts/{urn}`，必须显式加 `--yes` |
| 读取本人资料 | `openid` + `profile` | 用官方 `/v2/userinfo`；`whoami` 会实时探测 |
| 读取帖子列表/评论 | `r_member_social` | 本技能未提供 |
| 以公司主页发帖 | `w_organization_social` | 本技能不支持 |

> 上表是"需要什么 scope"，**不是对当前 token 的验证结果**。`whoami` 的 `probes` 只实时检查 `/v2/userinfo` 和 `/v2/me`；其他能力请以 LinkedIn 实际响应或开发者后台为准。

## 参数说明

所有配置都通过环境变量传入（不使用配置文件）：

| 环境变量 | 必需 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `LINKEDIN_ACCESS_TOKEN` | 是 | 无 | OAuth 2.0 access token |
| `LINKEDIN_AUTHOR_URN` | 是 | 无 | 发帖作者 URN，格式 `urn:li:person:XXXXXXXX`（必须是本人） |
| `LINKEDIN_PROXY` | 否 | 无 | HTTP(S) 代理，如 `http://127.0.0.1:7890`；只有在 API 返回 451 或需要代理访问时设置 |
| `LINKEDIN_VERSION` | 否 | `202606` | `LinkedIn-Version` 请求头。若返回 426 `NONEXISTENT_VERSION`，改成一个当前有效的版本号 |

## 详细配置步骤

### 1. 创建 LinkedIn Developer 应用

1. 打开 <https://www.linkedin.com/developers/apps>，点 **Create app**。
2. 填写 App name，选择关联的 LinkedIn Page（公司主页，仅用于应用注册），上传 logo，同意条款后创建。
3. 进入 **Auth** 标签，记下 **Client ID** 和 **Client Secret**。Client Secret 等同密码，不要提交到代码仓库或公开分享。

### 2. 申请产品与权限（Scopes）

在应用的 **Products** 标签中申请：

- **Share on LinkedIn** → 提供 `w_member_social`（发帖必需）。
- 可选：**Sign In with LinkedIn using OpenID Connect** → 提供 `openid`、`profile`、`email`。

通常立刻通过；状态变成 Added 后生效。

### 3. 配置回调地址

在 **Auth** 标签的 **Authorized redirect URLs** 中添加一个回调地址，例如 `http://localhost:8080/callback`（或你自己的 HTTPS 回调）。

- 建议使用**你自己控制**的回调地址（本机 localhost 或自己的服务器）。
- 不要使用第三方托管回调服务，除非你明确知道该服务会收到你的 OAuth 授权码；授权码拿到后可以换取访问 token。
- 后面的 `redirect_uri` 必须与这里完全一致（含协议、端口、路径）。

授权完成后浏览器会跳到 `redirect_uri?code=...`。如果本地没有服务接收请求，页面可能打不开，但地址栏里仍然能看到 `code`，复制它即可。

### 4. 获取 access token（OAuth 2.0 授权码流程）

浏览器打开授权地址（把占位符换成自己的值）：

```
https://www.linkedin.com/oauth/v2/authorization?response_type=code&client_id=YOUR_CLIENT_ID&redirect_uri=YOUR_REDIRECT_URI&scope=w_member_social
```

如还申请了 OpenID Connect，把 scope 改为 `w_member_social%20openid%20profile`。

同意授权后，浏览器会跳到 `YOUR_REDIRECT_URI?code=YOUR_AUTH_CODE...`。复制 `code` 并用下面的命令换取 token：

```bash
curl -s -X POST "https://www.linkedin.com/oauth/v2/accessToken" \
  -d "grant_type=authorization_code" \
  -d "code=YOUR_AUTH_CODE" \
  -d "redirect_uri=YOUR_REDIRECT_URI" \
  -d "client_id=YOUR_CLIENT_ID" \
  -d "client_secret=YOUR_CLIENT_SECRET"
```

响应里的 `access_token` 就是所需 token。设置到环境变量（或保存到仅自己可读的文件，再 `source` 到环境变量）：

```bash
export LINKEDIN_ACCESS_TOKEN='YOUR_ACCESS_TOKEN'
```

注意：授权码有效期很短（通常几分钟）且只能用一次；access token 有效期约 60 天，过期后返回 401，需要重新授权。

### 5. 配置技能参数（环境变量）

```bash
export LINKEDIN_ACCESS_TOKEN='YOUR_ACCESS_TOKEN'
export LINKEDIN_AUTHOR_URN="urn:li:person:YOUR_PERSON_ID"
export LINKEDIN_PROXY=""                 # 需要代理时填 http://127.0.0.1:<port>
export LINKEDIN_VERSION="202606"
```

要持久化，可以把这些行写进一个仅自己可读的 env 文件（例如 `~/.openclaw/workspace/.linkedin_env.sh`，`chmod 600`），每次使用前 `source` 它。技能本身不读取任何配置文件。

### 6. 获取本人的 author URN

推荐方式：在 LinkedIn 应用 **Products** 中开通 **Sign In with LinkedIn using OpenID Connect**，并在第 4 步的授权 scope 中加入 `openid profile` 重新授权，然后运行：

```bash
python3 scripts/linkedin.py resolve-author
```

它调用官方 `GET https://api.linkedin.com/v2/userinfo`，读取 `sub`（member id），生成 `urn:li:person:<sub>`，并打印一条 `export LINKEDIN_AUTHOR_URN=...` 命令供你设置。如果返回 403，说明 token 没有 openid/profile scope；此时可以在 LinkedIn 开发者后台或自己的授权流程中找到 `urn:li:person:...`，直接设置 `LINKEDIN_AUTHOR_URN`。

⚠️ author URN 必须是 token 所属的本人；用错会返回 401 `Submitter is not authorized to apply operation CREATE on post`。

### 7. 验证配置

```bash
cd <skill_dir>
python3 scripts/linkedin.py whoami
python3 scripts/linkedin.py scopes
```

`whoami` 会显示 author URN、token 来源与长度、代理、API 版本和各项能力；不会打印 token 明文。

### 8. 发第一条帖子

```bash
# 先 dry-run 只打印请求体，不发网络请求
python3 scripts/linkedin.py post --text "Hello LinkedIn" --dry-run

# 确认后正式发布（必须加 --yes；不加只打印预览）
python3 scripts/linkedin.py post --text "Hello LinkedIn" --yes
```

## 常用命令

```bash
# 检查配置与权限
python3 scripts/linkedin.py whoami
python3 scripts/linkedin.py scopes

# 发文本帖 / 从文件读正文（不加 --yes 只预览，不发送）
python3 scripts/linkedin.py post --text "今天上线了新功能 🚀" --yes
python3 scripts/linkedin.py post --text-file post.txt --yes

# 发图片帖
python3 scripts/linkedin.py post --text "新品到货" --image ~/Desktop/cover.png --image-alt "产品封面" --yes

# 发链接卡片
python3 scripts/linkedin.py post --text "推荐阅读" \
  --article https://example.com/post --article-title "标题" --article-description "一句话简介" --yes

# 只上传图片，拿 asset URN 复用
python3 scripts/linkedin.py upload-image --file cover.png

# 解析本人 author URN（需 openid/profile scope）
python3 scripts/linkedin.py resolve-author

# 删除帖子（发帖成功时会返回 postUrn；不加 --yes 只预览、不执行）
python3 scripts/linkedin.py delete --urn "urn:li:share:7xxxxxxxxxxxxxxxxxx" --yes
```

可选参数：`--visibility CONNECTIONS`（仅好友可见，默认 PUBLIC）、`--disable-reshare`、`--text-file`。所有 `post` 命令都必须加 `--yes` 才会真正发送。

## 安全与确认（必须遵守）

- **发帖、传图、删帖都是对外公开动作。** 发布前必须先给用户看 `--dry-run` 结果或确认最终文本/图片/链接，得到明确同意后再真正发送。`post` 和 `delete` 都必须显式加 `--yes`；不加时脚本只打印预览/目标并退出（退出码 2），不会发网络请求。
- 不要自动把帖子发到用户没确认的账号，也不要批量删除。
- Token 和 Client Secret 当密码处理：只放在环境变量或权限 600 的本地文件，不要粘贴到聊天、日志或仓库。
- 脚本只请求 `api.linkedin.com`，不抓取个人主页，也不会把 token 发送到其他主机。
- `scopes` 输出只是文档说明，不代表对当前 token 的验证；不要把它当作权限证明。
- 换账号或换 token 后，记得重新确认 author URN。

## 行为说明与坑

- **正文上限 3000 字符**；脚本发送前会校验。
- **author URN 必须是自己**：用错 URN 会 401。可用 `resolve-author`（需 openid/profile scope，走官方 `/v2/userinfo`）解析，或手动配置 `LINKEDIN_AUTHOR_URN`。
- `/rest/posts` 返回 401/403 时，文本帖会自动回退旧版 `/v2/ugcPosts`；两条路都不行通常是 token 权限或过期。
- 图片走旧版 Assets API（`registerUpload` → 上传二进制 → `/v2/ugcPosts`），因为部分 token 调 `/rest/images?action=initializeUpload` 会返回 403。
- 图片支持 jpeg/png/gif。
- 发帖频率约 150 条/天，超限返回 429。
- API 版本放在 `LinkedIn-Version` 头，默认 `202606`；返回 426 `NONEXISTENT_VERSION` 时改 `LINKEDIN_VERSION`。
- 大陆直连可能返回 451 `Restricted Location`，此时设置 `LINKEDIN_PROXY`。
- Token 有效期通常 60 天，过期返回 401，需要重新授权。
- 脚本不会打印 token；`whoami` 只显示 token 来源和长度。

## 文件结构

```
linkedin-page-skill/
├── SKILL.md
└── scripts/linkedin.py     # 纯标准库 CLI（配置全部来自环境变量）
```
