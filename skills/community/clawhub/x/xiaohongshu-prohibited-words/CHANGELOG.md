# Changelog

All notable changes to this skill will be documented in this file.

## [1.1.0] - 2026-12-12  ✅ 去平台化改名 + 词库补强

- **改名**：`xiaohongshu-prohibited-words` → `prohibited-words`，去平台化，统一小红书/公众号/抖音违禁词检测
- **词库补强**：补 §5.1 站外链接/置顶评论导流新规（2026-09-18 生效），新增 §五·白 已辟谣词，新增「每周巡检 + 事件驱动」双触发更新机制
- **文案**：SKILL.md / README / skill-card 全面去平台化；README 补 GEO 答案化开头段 + 统一署名行
- **弃用**：明确 multi-wordcheck（付费 API）已弃用，统一走本离线库

## [1.0.3] - 2026-09-19  ✅ 已发布

### Fixed —— 消灭词库副本，修掉已发生的漂移

**背景**：`check_prohibited.py` 原先内嵌一份「精简可运行版词库」，靠人工与
`references/prohibited-words.md` 同步。2026-09-19 实测两边**已经漂移**：

- md 标为 **P0** 的「免费（全文≥2次）」→ 脚本**没拦住**（只匹配「免费+领取/白拿/白送」组合）
- md 标为 **P0** 的「答案/答案合集 + PDF + 主页群」→ 脚本**没拦住**（正则要求三词间距 ≤4 字，实际文本间距更大）
- 反向：脚本自造的「免费领取」判 P0，而 md 把它列在价格诱导（P1）

### Fixed（复核轮，跨工具一致性验证时发现）

- **`XHS_WORDLIST` 有文档、没实现**：SKILL.md 与 README 都写了「可用环境变量指定词库」，
  但 `find_wordlist()` 从没读它 —— 指定一个不存在的路径会被**静默忽略并回落到默认词库**，
  等于一次假通过。现已实现，且**指定了却找不到就返回 None → 退出码 3**，不静默回落
- **解析器被绑死在词库路径上**（`xiaohongshu-preflight-check` 侧）：原先按
  `<词库>/../../scripts/wordlist.py` 反推解析模块，于是 `--wordlist` 指向一个
  **纯数据文件**（如家目录里的 `my-words.md`）就报「共享解析模块缺失」。
  解析器是代码、词库是数据，两者不该绑死 → 改为「先看词库旁边，再回落到词库 skill 安装位置」

### Added

- `scripts/selftest.sh` —— 退出码回归自测（11 个用例），**把漂移事故钉成用例**：
  「免费×≥2」「答案+PDF+主页群」两条曾完全失效的 P0 各一条，外加 fail-closed 三条

### Changed

- 新增 `references/sections.json` —— 段落配置（哪一段归哪一组、默认级别、逐词覆写）。
  改级别**只改这一个文件**，两个消费方自动跟上
- 新增 `scripts/wordlist.py` —— 解析与匹配的**单一实现**，被本 skill 与
  `xiaohongshu-preflight-check` 共用（后者按同级 skill 目录载入）
- `scripts/check_prohibited.py` —— **删掉内嵌词库**，改为运行时解析 md；保留原 CLI、
  原输出格式、原退出码语义
- 退出码新增 `3` = 依赖缺失（词库读不到 / `sections.json` 缺失 / 解析出 0 条）
  —— **fail-closed，绝不等价于「通过」**
- 输出新增「须逐条核对的平台强制标注项」（词库「七」段）
- 新增能力：手机号 / 邮箱 / 扫码话术判定（此前脚本完全没有这几条）

### 行为变化（如实记录，已用 17 个用例做 before/after 对比）

**收紧 4 条**（修好漏判）：「免费 ×≥2 次」、「答案+PDF+主页群」、「手机号」、「最省时」类词干。
**放松 2 条**（对齐 md）：「免费领取」单次 P0→P1；外部平台名（LinkedIn / GitHub / 公众号）
P0→P1（**联系人信息微信/微信号/vx/卫星/加V 仍为 P0**）。
认为该收紧回去 → 在 `sections.json` 的 `levelOverrides` 加一行即可。

## [1.0.0] - 2026-09-13

### Added

- 首版发布：小红书违禁词离线检测 skill
- `references/prohibited-words.md`：7 大类违禁词库（实测硬词 / 外部平台名 / 极限词 / 价格诱导 / 导流话术 / 账号禁区词 / 强制标注项），含入库/出库维护机制
- `scripts/check_prohibited.py`：纯离线扫描脚本（零依赖），只扫「标题+正文」段避免误报，退出码 0=PASS / 1=有硬词 / 2=错误
- 违禁词来源：2026-09-12/13 实测限流（白嫖/0元/¥0/免费×≥2/官方连用/答案PDF+主页群/LinkedIn 等）+ 小红书社区规范通用违禁词

