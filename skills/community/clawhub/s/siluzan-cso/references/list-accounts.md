# list-accounts — 媒体账号列表

> 账号 ID（entityId / mediaCustomerId）是发布配置和数据查询的基础字段，使用 `publish` 或 `report` 前通常需要先运行本命令。

---

## 常用场景速查

| 用户意图                                 | 命令                                                                                   |
| ---------------------------------------- | -------------------------------------------------------------------------------------- |
| 账号列表明细（每个账号一行，含视频数和帖文数） | `siluzan-cso list-accounts`                                                            |
| 全公司账号总览累计（账号数、总播放、图文阅读） | `siluzan-cso report overview`                                                          |
| 按平台筛选账号                           | `siluzan-cso list-accounts --media-type <平台>`                                        |
| 按名称搜索账号                           | `siluzan-cso list-accounts --name "账号名"`                                            |
| 获取账号完整字段（用于发布配置或脚本）   | `siluzan-cso list-accounts --json-out ./snap-cso`                                      |
| 精准定位单个账号（名称 + 平台）          | `siluzan-cso list-accounts --name "账号名" --media-type YouTube --json-out ./snap-cso` |
| 只看异常/过期账号                        | `siluzan-cso list-accounts --state abnormal`                                           |
| 只展示基础信息（隐藏总览数据）           | `siluzan-cso list-accounts --no-overview`                                              |

---

## 平台名称对照表

| 用户常说                                    | `--media-type` 参数值   |
| ------------------------------------------- | ----------------------- |
| 抖音                                        | `Douyin`                |
| TikTok                                      | `TikTokBusinessAccount` |
| YouTube                                     | `YouTube`               |
| 微信视频号 / 视频号                         | `Wechat`                |
| Instagram / IG                              | `Instagram`             |
| Facebook / FB                               | `Facebook`              |
| Twitter / X（同一平台，Twitter 已更名为 X） | `Twitter`               |
| Kwai / 快手                                 | `Kwai`                  |

> 同一平台名称在 `--media-type`（list-accounts）和 `report fetch --media` 中通用。

---

## JSON 输出字段说明

`--json-out` 落盘的每个账号对象中，常用字段如下（处理落盘 JSON 前先读同名 `*.outline.txt`，见 `references/core/agent-conventions.md`）：

| 字段                          | 用途                                                                   |
| ----------------------------- | ---------------------------------------------------------------------- |
| `entityId`                    | 发布配置 `accounts[].entityId`（UUID 格式）                            |
| `mediaCustomerId`             | `report fetch --maids <id>` 的参数；也用于账号分组                     |
| `mediaAccountType`            | 发布配置 `accounts[].mediaAccountType`；`--media-type` 参数值          |
| `mediaCustomerName`           | 发布配置 `accounts[].mediaCustomerName`                                |
| `externalMediaAccountTokenId` | 发布配置 `accounts[].externalMediaAccountTokenId`（UUID 格式）         |
| `invalidOAuthToken`           | `true` 表示 Token 已失效，需重新授权（参见 `references/authorize.md`） |
| `expiresOn`                   | Token 到期时间                                                         |
| `overview.fansCount`          | 当前粉丝数。各平台账号接口原有的粉丝数                                 |
| `overview.videoCount`         | 已入库视频数。作品累计，不是 YouTube 公开视频数                        |
| `overview.playCount`          | 已入库视频播放数。作品累计，不是 YouTube 频道播放                      |
| `overview.diggCount`          | 已入库作品获赞。作品累计，不是 TikTok 账号获赞                         |
| `overview.postCount`          | 累计帖文数                                                             |
| `overview.postViewCount`      | 累计帖文阅读数。不是本期阅读数                                         |
| `overview.postDiggCount`      | 累计帖文获赞数                                                         |
| `overview.postCommentCount`   | 累计帖文评论数                                                         |
| `overview.platformTotalLike`  | TikTok 账号接口累计点赞。空值表示未同步，不是 0                        |
| `overview.platformViewCount`  | YouTube 频道累计播放。空值表示未同步                                   |
| `overview.platformVideoCount` | YouTube 公开视频数。空值表示未同步                                     |
| `overview.platformFanCount`   | Facebook 主页获赞。空值表示未同步                                      |
| `overview.platformFollowsCount` | Instagram 正在关注的人数。空值表示未同步                             |
| `overview.platformMediaCount` | Instagram 账号作品数。空值表示未同步                                   |

---

## 示例

```bash
# 查所有账号总览
siluzan-cso list-accounts

# 只看 TikTok 平台
siluzan-cso list-accounts --media-type TikTokBusinessAccount

# 精准定位 + 获取完整字段（用于填写发布配置），落盘后用脚本读盘（见 references/core/tips.md）
siluzan-cso list-accounts --name "品牌账号" --media-type YouTube --json-out ./snap-cso

# 搜索所有平台中名称包含关键词的账号
siluzan-cso list-accounts --name "品牌名" --json-out ./snap-cso

# 只看异常账号（Token 过期等）
siluzan-cso list-accounts --state abnormal
```

---

## AI 行为规则

- 用户要找一个具体账号时，**优先用 `--name` + `--media-type` 双重过滤**，通常可直接得到唯一结果。
- 找到账号后，`entityId` + `externalMediaAccountTokenId` + `mediaCustomerId` 即可直接填入发布配置，无需再次询问用户。
- 每一行的 `overview` 里有两套数。`videoCount` / `playCount` / `diggCount` / `post*` 是已入库作品累计。`platformTotalLike`、`platformViewCount`、`platformVideoCount`、`platformFanCount`、`platformFollowsCount`、`platformMediaCount` 来自平台账号接口。同一筛选下的合计用 `report overview`，不要把当前页 overview 加总。
- 用户要单个账号的 TikTok 账号获赞、YouTube 频道播放或公开视频、Facebook 主页获赞、Instagram 正在关注或账号作品数时，读上面的 `platform*` 字段。空值不按 0，也不用作品累计补齐。多个账号的合计用 `report overview --media`，看 `platform*` 和 `*AccountCount`。LinkedIn、X 没有这些字段，粉丝仍看 `fansCount`。全平台不要把不同平台的 `platform*` 加在一起。
- 表格里的「获赞数」「播放数」「视频数」仍是作品累计。平台账号指标只出现在对应平台那一组，空值显示为 `-`。
- `total` 与网页账号列表同一数据权限（账号列表菜单）。这是当前用户能管理的账号，不限于本人名下那几条。
- 本期阅读数、本期获赞数、本期播放量用 `report period`，参见 `references/report.md`。
- `invalidOAuthToken: true` 的账号需先重新授权，再发布（参见 `references/authorize.md`）。

---

## 交叉引用

- 发布时需要账号字段 → 参见 `references/publish.md`
- 用账号 ID 查运营数据 → 参见 `references/report.md`
- 将账号加入分组 → 参见 `references/account-group.md`
- 账号 Token 失效需重授权 → 参见 `references/authorize.md`
