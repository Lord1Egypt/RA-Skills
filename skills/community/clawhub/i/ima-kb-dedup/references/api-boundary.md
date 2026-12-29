# ima API 能力边界参考（OpenAPI vs Cookie 内部接口）

## 2026-12-29 实测更新（连接器升级后）

- **连接器新增 `move_knowledge`（批量、支持跨库跨文件夹，单次≤10）/ `rename_knowledge` / 笔记全套**——移动不再需要"重传+删"组合拳，重命名不再需要挖端点。删除仍缺，本技能职责不变。
- **连接器 `get_knowledge_list` 的 FOLDER 类型过滤参数不生效**（返回空），定位文件夹一律**不带过滤直接列目录**。
- **OpenAPI `get_knowledge_list` 不传 `folder_id` 即列根目录**，脚本分页（limit≤50，cursor 翻页）远比 MCP 逐页翻省上下文——批量整理时用它。

## 认证两套（本技能只用 Cookie 这套）

> OpenAPI（`~/.config/ima/client_id` + `api_key`，请求头 `ima-openapi-clientid` / `ima-openapi-apikey`）与本技能无关——删除不走 OpenAPI。细节见 `archived-ops-v1.md` 附录 A。

### Cookie 内部接口（ima App/网页用）
- Base URL：`https://ima.qq.com/cgi-bin/`
- 请求头：
  - `x-ima-cookie`: `PLATFORM=H5; CLIENT-TYPE=256053; WEB-VERSION=999.999.999; IMA-UID={uid}; IMA-TOKEN={token}; IMA-REFRESH-TOKEN={refresh}; UID-TYPE=2; TOKEN-TYPE=14`
  - `x-ima-bkn`: bkn 哈希（算法见下）——**2026-09-22 实测可省略（不带也返回 code:0），别为它绕路**
  - `from_browser_ima`: `1`
- bkn 算法（仅在确有需要时使用）：`h = 5381; for c in token: h += (h << 5) + ord(c); return h & 0x7FFFFFFF`
- Token 过期码：`41 / 100001 / 100002 / -1001 / -1002` → 用 refresh_token 走 `auth_login/refresh` 换新。

## 删除相关端点

> **2026-09-22 当日修正**：先前"`/cgi-bin/knowledge/*` 整组已失效、路由被移除"的结论**是错的**。
> 404 的真因是**前缀写错**——真实前缀是 `knowledge_tab_writer`（写）/ `knowledge_tab_reader`（读），
> 而第三方逆向表里的 `knowledge` 前缀不存在。
>
> **真实前缀的一手取法（别再猜、别再穷举）**：把 ima 网页开在浏览器里，读它已发出的真实请求——
> `performance.getEntriesByType("resource").filter(r=>["xmlhttprequest","fetch"].includes(r.initiatorType)).map(r=>r.name)`
> 会直接给出完整路径，例如 `/cgi-bin/knowledge_tab_reader/get_home_page_data`、`/cgi-bin/space/get_user_space`、
> `/cgi-bin/model_manage/get_models`、`/cgi-bin/user_info/get`、`/cgi-bin/activity_tab/get_available_activities`。
>
> **已实测确认**：
>
> | 完整端点 | 用途 | 确认依据 |
> |---|---|---|
> | `/cgi-bin/knowledge_tab_writer/del_knowledge` | 删除知识条目 | 空 POST → `200 + code:51 参数错误`（= 路由在）；补 `knowledgeBaseId`+`mediaIds` 后 → `code:41`（= 只差登录） |
> | `/cgi-bin/media_logic/parse_media` | 解析媒体 | 真实在用；Cookie 失效时返回 `200+code:41`，**永不 404**，可作"路由存活"的对照物 |
> | `/cgi-bin/knowledge_tab_reader/get_home_page_data` | 知识库首页数据 | 实网请求 |
> | `/cgi-bin/space/get_user_space` | 用户空间 | 实网请求 |
> | `/cgi-bin/knowledge_tab_sse/parse_knowledge` | 解析知识 | 页面 bundle |

| 端点名（**前缀一律按上文重取，本列不可信**） | 用途 | 状态 |
|------|------|------|
| `…/get_knowledge_list` | 知识列表（分页 limit/offset/sort_type） | ⚠️ 用正确前缀可通 |
| `…/del_knowledge` | **删除** | ✅ 前缀 = `knowledge_tab_writer`；body `{knowledgeBaseId, mediaIds}` |
| `…/rename_knowledge` | 重命名 | ⚠️ 端点名存在，前缀未定位 |
| `…/copy_knowledge` | 复制 | ⚠️ 端点名存在，前缀未定位 |
| `…/set_knowledge_top` | 置顶 | ⚠️ 端点名存在，前缀未定位 |
| `auth_login/refresh` | 刷新 token | ⚠️ 路由在，refresh key 已过期 |

> 端点**名**来源：GitHub 项目 `hdsz25/tencent_ima_mcp`（第三方逆向，非官方文档）＋ ima 网页 bundle（`knowledge_tab_writer` 一族由 bundle 的相对路径 + 实网请求交叉确认）。
> **教训**：第三方表里的**路径前缀不可信，端点名多半可信**。仅适用于用户本人知识库；共享知识库不支持（该项目已注明）。

> create_media / cos_credential / COS 上传签名等上传链路细节已移入 `archived-ops-v1.md` 附录 A（删除技能用不到）。
