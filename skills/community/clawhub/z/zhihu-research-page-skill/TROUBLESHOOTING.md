# 常见异常与处理方法 (TROUBLESHOOTING.md)

> **使用规则**：遇到异常时，主流程/子代理**必须先读取本文件**查找匹配的方案。
> 若本文件中无匹配方案，才自行分析处理。

---

## 1. 搜索代理配额耗尽
**现象**：搜索代理报"搜索配额不足"、"请提升配额"
**根因**：per-session 搜索配额可能存在主子代理共享硬限（按宿主实测），多个代理并行时集体触顶
**方案**：
- 减少并发数至 `max(1, floor(剩余配额 / 72))`
- 优先直接抓取官方文档，独立计数；是否计配额以宿主为准
- 剩余配额不足 72 时集中给 1 个代理

---

## 2. task-notification 元数据不实
**现象**：代理通知"搜索 85 次"，但实际文件仅 20 条来源
**根因**：task-notification 声明由代理自述，未经独立核验
**方案**：
- 文件存在且非空仅是前提，父流程必须通过 workflow.py receipt/证据、字数与结构门禁，再进行语义核验
- 忽略所有元数据声明（"搜索 N 次"、"覆盖 M 个方向"等）
- 代理必须写入明确路径文件才算完成

---

## 3. `<code>` 标签导致字体异常
**现象**：全页等宽字体、正文颜色异常、块级标签样式泄漏
**根因**：`<code>` 开闭不匹配、`<code>` 内嵌套 `<p>`/`<table>` 等块级标签、`</code>` 写成 `</strong>`
**方案**：
- 运行 `python -X utf8 other/wordcount_check.py --min-chars N <文件>` 检查 `<code>` 完整性
- 问题消灭在草稿阶段，不要在 assemble 后才修

---

## 4. Windows 控制台 emoji 崩溃
**现象**：`UnicodeEncodeError: 'gbk' codec can't encode character '⚠'`
**根因**：Python 脚本含 emoji 输出（⚠️✅❌），Windows 默认 cp936 编码
**方案**：
- 所有 Python 脚本调用加 `-X utf8` 标志：`python -X utf8 scripts/xxx.py`
- 或设环境变量：`set PYTHONIOENCODING=utf-8`
- 已内置 `sys.stdout.reconfigure(encoding='utf-8')` 的脚本不需要

---

## 5. assemble.py 颜色归一误伤
**现象**：`.zh-answer__body code` 的 `background:#f8f8fa` 被替换成 `var(--zhihu-blue)`
**根因**：`is_blue()` 阈值 `b>0x80 and b>max(r,g)*0.8` 过宽，把浅蓝灰 #f8f8fa 也识别为蓝色系
**方案**：
- 阈值已收紧为 `b>0xC0 and b>max(r,g)*1.2`（v18）
- 如仍误伤，在对应 CSS 行加注释 `/* keep-hex */` 排除

---

## 6. autocheck 字典匹配失败
**现象**：autocheck 报"④ .zh-answer__body code 缺少 padding:3px 4px"
**根因**：CSS 压缩或格式化后 `padding:3px 4px` 可能变成 `padding:3px4px`（无空格）
**方案**：
- autocheck 已改用压缩格式匹配（v18），忽略空格差异

---

## 7. 子代理 Write/Bash 权限被拒
**现象**：agent 报 `Permission denied` 写入 `_draft_*.html`
**方案**：
- 确认宿主工具仅获任务所需的工作区路径授权；如被拒绝应通过正常审批请求，不自动修改权限
- 确认代理工作目录与任务实际产物路径匹配，不扩大访问范围

---

## 8. assemble.py 二次运行无效
**现象**：重跑 assemble.py 后页面无变化
**根因**：首次运行消费了 `<!-- ASSEMBLE -->` 标记
**方案**：
- 新版 assemble.py 优先使用 `./other/index_skeleton.html` 原始骨架直接重建
- 旧版需要手工恢复时，应先保留备份，确认唯一占位符后重建，避免在已组装页面追加重复内容

---

## 9. 头像图链全不可达
**现象**：curl 测试所有真实头像源都 timeout 或 403
**方案**：
- 降级到 DiceBear SVG 头像（已内置为默认策略）
- 标注"本轮头像因网络限制使用 DiceBear 替代"

---

## 10. 章节字数 agent 自述严重失真
**现象**：agent 自报 12,215 字，独立脚本实测仅 9,140 字（差 25%）
**根因**：agent 把 HTML 属性内中文或数字链接计入字数
**方案**：
- 每章写完后必须运行 **独立** 脚本 `python scripts/wordcount_check.py <文件路径>` 验收
- 结果应达到本轮分配的有效中文字目标（N% 适配）；只定向补足有新信息的内容，失败保留缺口

---

## 11. 来源池 token 浪费
**现象**：每个撰写 agent 收到完整 50+ URL 来源池，8 个 agent 重复消耗 ~16K token
**方案**：
- 完整紧凑证据池写入 `./research_result/source_pool.json`
- agent prompt 仅传必要的本章证据 ID、事实/来源与文件切片；不全文注入；按阶段增量读取

---

## 12. scan_html.py 在 Windows 无响应
**现象**：双击或直接 `python scan_html.py` 无输出或闪退
**方案**：
- 必须加 `-X utf8`：`python -X utf8 scripts/scan_html.py`
- 或设 `PYTHONIOENCODING=utf-8`

---

## 13. 单文件打包时图片缺失
**现象**：`inline_images.py` 打印「缺失 M 张」，单文件里仍留着 `./images/xxx.png` 原路径
**根因**：`./images/` 下没有对应文件（curl 下载失败 / 文件名大小写或拼写与 HTML 引用不一致 / 扩展名被改名）
**方案**：
- 按「缺失清单」逐条核对 `./images/` 真实文件名，改 HTML 引用或补下载后重跑
- 补不回来则仅标注为部分草稿；新版打包拒绝完整交付，保留源文件及已有成品
- 不要手工在单文件 HTML 里贴 base64——重跑脚本更可靠

---

## 14. 单文件 HTML 体积超 100 MiB
**现象**：base64 内嵌后文件 > 100 MiB，WorkBuddy 资料库提示体积超限
**根因**：图片总量大（高清截图/多张大图），base64 编码膨胀约 33%
**方案**：
- 交付本身不受影响，只是跳过资料库上传，如实告知用户
- 如需上传：先压缩 `./images/`（转 webp / 降分辨率 / 减质量）→ 重跑 `inline_images.py`
- 大版本（200%+）建议在阶段 4.5 就控制图片数量与单图体积

---

## 15. 删除 index.html 后又要改内容
**现象**：已交付单文件，发现要改文字或补章节，但 `index.html` 已删除
**方案**：
- 骨架在 `./other/index_skeleton.html`，章节草稿在 `./other/_draft_*.html`
- 恢复流程：`cp ./other/index_skeleton.html index.html` → 重跑 `assemble.py` → 重跑 `inline_images.py`
- **不要**直接在单文件 HTML 上编辑——满屏 base64 会干扰定位，且改动无法回流到草稿


---

## 16. Agent 等待/任务状态轮询消耗巨大
**现象**：未产生实际进展，却持续对同一 TaskList/TaskGet 调用，反复处理长上下文。
**处理**：事件完成通知或阻塞等待优先。无此能力时保存运行句柄和检查点后交回宿主调度；不要让模型循环查询或派等待代理。只有事件/新任务时再执行 status。额外的预算用于查证实际缺口和有效内容，而不是等待。

## 17. 重复派发、草稿存在却未真正完成
**现象**：同一回答有多个 writer，被重做；占位报告存在，最终 HTML 仍是骨架。
**处理**：稳定 ID、父流程单写入账本；只有确认旧代理停止才 block/reopen；受限次数重试。完成通知只是线索，检查文件/收据/证据/哈希与语义结果。ready 检查缺稿、全页字数、引用及图片，通过后才 assemble --plan。不要将未组装工程标记完成。

## 18. 字数达标但引用/信息质量不足
**现象**：大量文字只链接少数泛泛页面，或反复扩写同义段；长文章不等于深研究。
**处理**：每个问题设证据覆盖要求，书写专属证据包；只补有新证据或可操作细节的段。明确搜索目标差额、事实未核验及无法完成的部分；拒绝编造或重复凑数。机器检查摘除明显问题，人工/主 Agent 核对 claim 与来源。

## 19. Skill 入口太长、重复读取静态说明
**现象**：每个代理读取完整 SKILL.md、多个模板和全部历史日志，缓存输入也不必然免费。
**处理**：只读薄入口；按阶段读单一参考手册，子代理只得当前任务模板和专属证据切片。确定性脚本直接处理 CSS、模板、哈希与统计，不将其转给模型。变更或异常时才加载相关文档。
