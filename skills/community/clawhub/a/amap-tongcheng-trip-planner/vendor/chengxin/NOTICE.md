# 内置第三方代码：同程程心 chengxin

`scripts/` 下的文件来自同程官方技能 `chengxin`：

| 项目 | 内容 |
| --- | --- |
| 作者 | 同程网络科技股份有限公司（ClawHub 账号 `tongcheng-ai`） |
| 来源 | https://clawhub.ai/tongcheng-ai/skills/chengxin |
| 版本 | 0.9.0 |
| 许可 | MIT-0（见上游 `skill-card.md`） |
| 网络请求 | 只请求 `https://wx.17u.cn/skills/gateway/api/v1/gateway` |
| 依赖 | 只用 Node.js 自带模块（`https`、`url`） |

上游的 `SKILL.md` 和 `references/` 没有带进来，调用说明整理在 `../../references/chengxin.md`。

## 相对上游的改动

改动处都标了 `[vendored]` 注释，其余代码与上游一致，方便以后对比升级。

| 文件 | 改动 | 原因 |
| --- | --- | --- |
| `scripts/lib/query-response.js` | 成功横幅只保留 `✅ 查询成功`，删掉"📋 输出要求""💡 请不要忽略…"等面向 AI 的指令 | 工具输出不应该指挥调用方，本技能按自己的规则处理结果 |
| `scripts/lib/query-response.js` | 往返查询的提示从"请确认…需再次查询"改为事实说明"结果可能只包含其中一程" | 同上 |
| `scripts/lib/query-response.js` | 鉴权失败提示改为检查环境变量 `CHENGXIN_API_KEY` | 不再读取 `config.json` |
| `scripts/lib/formatters.js` | 行程规划结果前删掉"📋 输出要求"五条指令 | 同第一条 |
| `scripts/lib/api-client.js` | 只从环境变量 `CHENGXIN_API_KEY` 读取 Key，删除读取 `config.json` 的代码和 `fs`、`path` 依赖 | 和本技能的高德 Key 一致：只读环境变量，不读配置文件 |
| `scripts/*-query.js` | 文件头注释里的配置说明同步改为只读环境变量 | 与代码一致 |

## 升级步骤

1. 下载新版：`clawhub install chengxin --dir <临时目录>`，或从上面的来源页下载。
2. 用新版 `scripts/` 覆盖本目录的 `scripts/`。
3. 搜索 `输出要求`、`请不要忽略`、`请确认`、`config.json`，按上表重新打补丁，并检查有没有新增的面向 AI 的指令。
4. 更新本文件的版本号，检查 `../../references/chengxin.md` 的参数表是否需要调整。
5. 跑一次 `node scripts/scenery-query.js --destination "杭州" --extra "灵隐寺" --channel webchat --surface webchat`，确认能返回结果。
