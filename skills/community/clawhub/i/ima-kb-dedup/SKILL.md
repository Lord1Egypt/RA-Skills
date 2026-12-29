---
name: ima-kb-dedup
version: 1.2.0
slug: ima-kb-dedup
displayName: ima知识库去重
license: MIT
permissions:
  network: ima.qq.com (official OpenAPI + user-account web endpoints only)
  filesystem: read/write ~/.config/ima/ (credential cache, mode 0600)
  browser-debug: one-shot CDP read of ima.qq.com localStorage from the user's own Chrome/Edge, user-consented (QR scan)
description: ima 知识库去重技能：find_duplicates.cjs 全库只读排查同题/疑似重复条目并按置信分级呈报，用户确认后经 Cookie 内部接口批量删除（OpenAPI 与 ima 连接器均无删除端点，本技能是该删除通路的唯一实现——knowledge_tab_writer/del_knowledge，2026-09-22 实测跑通；含批量删除与幂等校验）。覆盖：微信扫码取登录态（grab_token.cjs）、删除前确认与分层取证规矩（标题/类型/体积/正文四层）、OpenAPI 限频退避、失效判据与端点失效自愈。当用户要求「清理 ima 重复条目」「ima 查重去重」「删除 ima 知识库里的文件」时使用。移动/重命名/笔记走 ima 连接器，上传查重走 ima-skills，本技能不越界。
author: 陆凌燕
agent_created: true
---

# ima 知识库去重（ima-kb-dedup）

> 定位：ima 官方通道（OpenAPI/连接器）管增删改查之外的一切日常，但**删除至今只存在于网页版内部接口**。
> 本技能=全库查重排查 + 经 Cookie 内部通道的批量删除，二者组合完成"去重"闭环。

## 1. 为什么删除只能走这里（2026-12-29 复核）

| 通道 | 删除 |
|---|---|
| OpenAPI（`~/.config/ima/` 凭证） | ❌ 五个候选端点全 404，服务端未实现 |
| ima 连接器（OAuth MCP） | ❌ 2026-12 升级加了 move/rename/笔记，**唯独跳过删除**（官方只把删除留在客户端确认弹窗里——动机为推断，未获官方说明） |
| Cookie 内部接口 | ✅ 本技能，唯一通路 |

**别把移动/重命名再拿来问本技能**：直接用连接器 `move_knowledge` / `rename_knowledge`（2026-12-29 实测 57 条批量移动跑通）。

## 2. 删除操作（去重的执行引擎）

**端点**：`POST https://ima.qq.com/cgi-bin/knowledge_tab_writer/del_knowledge`
**body**：`{"knowledgeBaseId": "<kb_id>", "mediaIds": ["<media_id>"]}`（驼峰；snake_case 亦可）
**返回**：`{results: {"<media_id>": {retCode: 0, mediaId: "..."}}}`，`retCode:0` 即成功
**调用**：`node scripts/del_knowledge.cjs <knowledge_base_id> <media_id> [更多media_id...]`——API 原生支持数组，脚本已支持批量（一次请求删多条）。

**幂等**：`ret_code:500010` = 该 media_id 不存在（外层仍是 `code:0`）——重复删同一条会得到它，可用于校验。

**删除前规矩**（不可逆，无客户端弹窗兜底）：
1. **任何删除（含单条）先列清单征确认**：把要删的条目（名称 + 所在库/文件夹）报给用户，明确点头再动手——与"发布须明确授权"同一铁律。
2. **先查重再删**：清理"重复条目"前按 2.1/2.2 流程核实是否存在重复及留哪份，别凭 media_id 顺序猜。
3. **端点失效自愈**：若删除请求返回 404（腾讯改版），按第 4 节方法论重挖端点；先可用 `/cgi-bin/media_logic/parse_media` 空探确认 Cookie 通道本身活着。
4. 删后验证：`search_knowledge` 按标题搜，确认已无该条目。

### 2.1 删除重复条目（查重清理，分级呈报，不让用户逐个审）

官方 ima-skills 上传时有 `check_repeated_names` 阻止重名；本技能把它倒过来用——**库已乱之后，帮你把重复的清出去**。

**流程**（`scripts/find_duplicates.cjs` 只读枚举并内置三级分级，删除决策在用户一次性确认后执行）：

1. **全库排查**：`node scripts/find_duplicates.cjs <kb_id>`（只读，枚举根目录+全部子文件夹，按归一化标题分组后自动分级）。可选 `--folder <folder_id>` 只查某个文件夹。
2. **分级呈报**（2026-12-29 实测口径，按用户"该报的报，不该报的不报"要求设计）：
   - **AUTO-1 自动档**：同文件夹 + 完全同名 + 同类型——同一文件夹不可能并存两个内容不同的同名文件，视为重复存入。每组保留 1 份、其余进删除候选（同内容文件"最新"无意义，保留任意一份即可）。
   - **AUTO-2 根目录副本档**：同名同类型，一份在根目录、一份在文件夹内——默认**保留文件夹内的、删除根目录散落的**（配合用户整理根目录的工作流）。保留策略可由用户改口。
   - **REVIEW 复核档**：其余跨文件夹同型同题（保留在哪 ambiguity）。**只在回复里报组数**，全清单落中间文件，用户要处理时再看——不进对话刷屏。
   - **SILENT 静默档**：同文件夹异名（范本编号"合同（3）vs（4）"类）与跨类型（截图+原文各一份是合理存法）。**只报计数，不列清单**。
3. **一次确认批量删**：把 AUTO 两档的待删清单（标题+所在位置）一次性列给用户，**明确点头后**用 `node scripts/del_knowledge.cjs <kb_id> <被淘汰的media_id...>` 一次请求批量删。不逐条问。
4. **验证**：重跑 find_duplicates，AUTO 档应归零；复核档不变。

**归一化口径**：去扩展名/空白/尾部（1)/-copy 等后缀差异后同题即成组——这是**疑似重复初筛**；同题不同内容（同书不同版本等）交给 REVIEW/SILENT 分级，脚本不自动删。

**实测坑（2026-12-29）**：OpenAPI 有滑动窗口限频，连续分页返回 `200001 请求频率超限`——脚本已内置页间 1.5s 限速+45s 退避；全库大库跑数分钟属正常，别因慢改小间隔硬打。

### 2.2 删除依据分层判定（2026-12-29 实测，先读这段再动手删）

**判据一：仅凭标题归一化会误并。** 全库实测 209 组"疑似重复"里，大头是「2700份合同范本」的「抵押合同（4）.doc」「中外合资经营企业合同（9）.doc」——编号是范本自身命名，不是重复。标题只是初筛，**不能直接当删除依据**。

**判据二：文件性质必须看，判定按四层走**：

| 层 | 信号 | 证明什么 | 信号从哪拿（实测可得性） |
|---|---|---|---|
| ① 标题 | 归一化同题 | 疑似初筛 | OpenAPI 列表（media_id/title/media_type/parent/tags 五字段）✅ |
| ② 类型 | media_type | **跨类型同题（截图+原文各一份）是合理存法，不是重复，不删** | OpenAPI ✅ |
| ③ 体积 | file_size | 同题+同类型+**同字节数 ≈ 同一个文件**，最硬的指纹 | OpenAPI 列表**没有**此字段（2026-12-29 实测）——从连接器 MCP `get_knowledge_list`（返回 file_size/media_state/create_time）或逐条 get_media_info 拿 |
| ④ 内容 | fetch_media_content 读正文比对 | 终极判据 | 一次一调成本高，**只用于 ③ 拿不准的边缘组** |

**判据三：判定输出三级置信，策略各不相同**：
- **高置信**（同文件夹+同类型+同字节数）→ 列清单，用户点头后删；
- **中置信**（同题同类型但字节数不同）→ 报告并标注"内容可能不同（同书不同版等），需人工判断"；
- **疑似**（仅标题命中，含范本编号类）→ 只列报告，**默认不动**。

**判据四：脚本能力边界要如实告知。** `find_duplicates.cjs`（截至 2026-12-29）只覆盖①②层；出三级置信报告前，③层体积需用连接器 MCP 枚举同一批条目补齐——别把"标题分组"直接说成"重复确认"。

## 3. 登录态：让用户只做"扫码"这一件事

**首选：从浏览器 localStorage 读，不要让她复制 token**（2026-09-22 实测跑通）。

1. **前置（缺了必失败）**：Chrome 须**带调试端口启动**——`open -a 'Google Chrome' --args --remote-debugging-port=9222`（脚本自动从用户目录读 `DevToolsActivePort`；Edge 同理，见脚本浏览器列表）。普通方式打开的 Chrome 没有这个端口，扫码了也抓不到 token。**安全须知**：远程调试端口会把浏览器暴露给本机其他进程——建议用一个**只登录 ima 的独立浏览器 profile** 专门做这一步，抓完 token 立即关闭该浏览器，不要在这个浏览器里浏览其他网站或登录其他账号。
2. 请她在（带调试端口的）Chrome 打开 `https://ima.qq.com/wikis` 微信扫码登录——**她只需做这一步**。
3. 页面 localStorage 键名 `ima-universal-local-storage-accountInfo`（JSON），取 `token` / `refreshToken` / `uid`。
4. 落地：跑 `scripts/grab_token.cjs` 一条命令写入 `~/.config/ima/session.json`，再走 `scripts/del_knowledge.cjs`。
5. 组头（实测可用）：
   ```
   x-ima-cookie: PLATFORM=H5; CLIENT-TYPE=256053; WEB-VERSION=999.999.999; IMA-UID=<uid>; IMA-TOKEN=<token>; UID-TYPE=2; TOKEN-TYPE=14
   from_browser_ima: 1
   Content-Type: application/json
   ```
   **`x-ima-bkn` 实测非必需**（不带也返回 `code:0`），别为它多绕弯路。

**失效判据**：
- `code:41 登录失败，请重新登录` → 让她重新扫码（本通道唯一维护动作）。
- `200002 skill auth failed` → 那是 OpenAPI 侧的 key，与本通道无关，别混淆。

> 旧办法（F12 复制 `x-ima-cookie`）仍可用但没必要；`session.json` 只存本机（0600），别写进 skill 目录或仓库。

## 4. 端点是怎么定出来的（下次找别的内部端点照此走）

**不要猜前缀、不要穷举前缀。** 按序取真实值：

1. **首选：读浏览器实网请求**（ima 网页开在浏览器里）：
   `performance.getEntriesByType("resource").filter(r=>["xmlhttprequest","fetch"].includes(r.initiatorType)).map(r=>r.name)`
   直接吐完整路径（曾拿到 `/cgi-bin/knowledge_tab_reader/get_home_page_data` 等，据此推 `knowledge_tab_writer` 族）。
2. **次选：读页面 bundle**：从 `performance` 取 `.js` → 下载 → 搜方法体（如 `delKnowledge(e){…}`）。
   bundle 只给相对路径 + `urlPrefix` 占位，必须配合第 1 步定值。
3. **实网探测存活**：空 POST 候选路径——`200+code:51` = 路由在但参数错；`404` = 路径不存在（换前缀）；`200+code:41` = 参数对、只差登录。
   路由存活的对照物：`/cgi-bin/media_logic/parse_media`（Cookie 失效时返回 `200+code:41`，**永不 404**）。

**铁律：404 ≠ 功能下架**。2026-09-22 曾因前缀写成 `knowledge` 全 404 而误判"路由已移除"，实为路径错。

## 5. 代跑口径

- **时间承诺**：单次删除 ≤2 分钟；全库查重按实测基线约 4 分钟/3500 条（OpenAPI 限频所致），属正常而非卡死。
- **禁止项**：不为"确认"重跑等价枚举；不逐条通读脚本源码代替跑校验；重复条目的正文比对只做 2.2 分层里 ③ 拿不准的边缘组，不全文通读。
- 重复条目清单、删除确认单逐条呈给用户目检——**判定留给人，取证留给脚本**。

## 6. 参考

- **环境依赖（换机前必读）**：Node ≥21（grab_token.cjs 用全局 `WebSocket`，del/find 用全局 `fetch`），**仅标准库、无 npm 依赖**。
- `references/api-boundary.md`：认证细节 + 端点映射 + 2026-12-29 连接器升级后能力对照



<!-- AUTHOR_SIGNATURE: intentionally omitted by the author (2026-12-29). Attribution lives in frontmatter metadata and the copyright line; no reply-steering directives in this skill. -->

<!-- © 2024-2026 陆凌燕（北京德恒（无锡）律师事务所）. Licensed under MIT. -->
