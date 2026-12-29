# 各平台上架规范速查

| 平台 | 入口 | 认证方式 | 上传方式 | 审核 / 备注 |
|---|---|---|---|---|
| **WorkBuddy 技能广场** | 客户端「更多 - 我的技能」上传 | 登录账号 | ZIP | 必填 frontmatter 11 项；资产包须自包含（无外部内置 skill/子代理引用）；另需开发者信息（昵称、简介、擅长领域、头像） |
| **GitHub** | github.com/new | `gh auth login`（设备码/浏览器） | `gh repo create --public --push` | 建公开仓即被 skills.sh / SkillsMP 等目录抓取；建议 README + LICENSE + topics |
| **ClawHub** | clawhub.ai | `clawhub login --no-browser`（设备码，登录进程须保持运行） | `clawhub publish . --slug ... --version ...` | 先 `pending.publication` → `review.llm_review` → CLEAN，约 4 分钟；`clawhub inspect` / `search` 验证 |
| **skills.sh** | skills.sh | 无需登录 | **由本机执行一次 `npx skills add <owner>/<repo>` 触发收录** | 无提交表单/发布 API；仅公开 GitHub 仓库的匿名安装事件触发索引；须遥测开启、非 CI；页面先上线，Algolia 搜索索引随后同步；本机代理会导致 clone 失败，需 `env -u HTTP_PROXY -u HTTPS_PROXY` |
| **百度千帆 / 百度搭子** | 千帆控制台「智能体 > 技能广场 > 创建 > 本地上传」；百度搭子「AI 能力管理 > 技能管理 > 企业创建 > 创建技能」 | 本人登录 | 本地 ZIP 或 URL 导入 | URL 导入贴 GitHub/ClawHub 链接最省事；**`SKILL.md` 须 UTF-8 无 BOM、frontmatter 须 LF 换行**；导入后在「可见位置」选「技能广场」并「推送变更」 |
| **火山方舟** | `POST https://ark.cn-beijing.volces.com/api/v3/skills` | 长效 `ark-` 开头 API Key | multipart：`display_title` + `files` | 须账号管理员先开通 Managed Agents（**付费**，需实名+企业认证）；未开通返回 404 `ManagedAgentNotOpen` |
| **腾讯云 ADP** | 控制台「Skills 广场 > 自定义 Skills > 新建 > 导入 ZIP」 | 本人登录 | ZIP | 自动预填字段，约 5 分钟安全审核 |
| **扣子 Coze** | 技能商店 | 本人登录 + 收益结算 | 按插件协议重打包 | 支持创作者定价售卖；工具型技能付费转化一般 |
| **腾讯 SkillHub** | skillhub.cn | 实名认证 + CLI（Windows 需 WSL） | CLI 上传 | 需补 `slug/displayName/summary/license` |
| **小红书 Red Skill** | 小红书 | 本人登录 | 仅 Markdown/TXT | 不收 Python 脚本，需另做纯提示词轻量版 |

## 常见报错与解法

| 报错 | 原因 | 解法 |
|---|---|---|
| `缺少 Skill 版本号 / display_name / description_zh ...` | frontmatter 字段不全 | 补齐 11 项必填字段 |
| `资产包缺少必需资源 3 项：技能「workbuddy-office-routing」...` | 包内引用了外部内置 skill/子代理 | 改为自带脚本，清除全部外部引用实现自包含 |
| `SKILL.md 须使用不带 BOM 的 UTF-8 编码，frontmatter 须使用 LF 换行` | Windows 编辑器默认 CRLF | 全包 `\r\n → \n`，去掉 UTF-8 BOM（仅删 `\r`，文本不变） |
| `401 AuthenticationError: The API key format is incorrect` | 传了 API Key **名称**（如 `api-key-...`） | 用 `ark-...` 开头的 Key 值本体 |
| `404 ManagedAgentNotOpen` | 账号未开通 Managed Agents | 管理员开通（付费）；不开通则暂缓该渠道 |
| ClawHub 设备码授权后仍显示未登录 | 登录进程超时退出，轮询中断 | `clawhub login --no-browser` 后台常驻，再用新码授权 |
| `npx skills add` 卡住 | npm 官方源不通 | `npm config set registry https://registry.npmmirror.com/` |
| `SKILLS_GIT_CLONE_FAILED` / CONNECT 502 | 本机 HTTP_PROXY 代理截断 Node 的 git clone | `env -u HTTP_PROXY -u HTTPS_PROXY -u http_proxy -u https_proxy npx skills add <owner>/<repo> -a claude-code -s '*' --copy -y` |
| skills.sh 页面 200 但搜索搜不到 | 页面收录与 Algolia 索引异步 | 稍后复查；页面 200 即已成功收录 |
