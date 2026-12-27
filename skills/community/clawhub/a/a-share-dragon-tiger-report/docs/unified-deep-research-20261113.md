# 统一深度投研报告流水线 v4.0.2 · 2026-11-13 实战同步记录

> 同步日期：2026-11-14　｜　同步目标：GitHub `yjkj999999/a-share-dragon-tiger-strategy`、ClawHub `a-share-dragon-tiger-report`、WorkBuddy 定时任务 `f0c0c53b-c8b3-4830-821f-f13c7ba32c44`
> 主交付样本：[HTML](unified-report-20261113.html) · [PDF](unified-report-20261113.pdf)　｜　生成器：[`templates/unified/`](../templates/unified/README.md)

## 一、本次同步的内容

原三条独立定时任务（18:00 主研判 / 19:15 预判核验 / 20:30 五大战法）合并为**一次触发、四阶段顺序执行、一份主交付**。本次把 2026-11-13 实跑落地的生成器与交付样本同步进仓库：

| 阶段 | 脚本 | 产物 |
|---|---|---|
| A 主研判 | `templates/unified/assemble_v4.py` | `data.json`（v4.0 / limitup / 三层旁路 14+23+25）、`predictions.json`、BII 双栏 20 页 HTML/PDF |
| B T−1 核验 | `templates/unified/build_verify.py` | `预判核验-由20261111报告.md / .csv`（镜像 md5 一致） |
| C 五大战法 | `templates/unified/build_tactics.py` | 10 章单文件 HTML（11 内联 SVG） |
| D 统一报告 | `templates/unified/build_unified.py` + `charts.py` | 57 页 A4 PDF / 64 内联 SVG / 31 表 |

## 二、2026-11-13 实跑结果（真值）

- **一句话定性**：广度崩塌 · 冰点日。上证 3634.35（−0.59%）、创业板 −3.32%；涨 765 / 跌 4748，上涨占比 13.71%；涨停 38 / 跌停 39；封板率约 4.8%（估算）、炸板率 95.2%；两市成交 16,556.68 亿。
- **四层漏斗**：L0 849 → L1 10/31 → L2 51 → L2.5 剔除 5 → L3 否决 38 → **过会 8 只**。
- **α 预算（7 亿机构口径，仅参考）**：上限 2.10 亿，阶段 II 已用 27.3%，剩余 1894.39 万；**与 ¥100,000 实盘纪律分层隔离**。
- **两套闸门**：冻结闸门覆盖 15/38 = 39.5%（`validate()` issues=0、自检 8/8）→ 部分覆盖；情绪闸门六项全数否决 → 实盘取更保守者，总仓位 ≤15%（¥15,000），条件 C 已满足，预备 0%。分母失真未触发（全市场 0.97 / 主板 10.00 恰在边界未 >10）。
- **五条预判**：全部登记 `predictions.json`，目标日 2026-11-16，当期不可核验，未倒填命中率。
- **阶段 B 链路**：11-12 未产出主研判报告（如实登记缺口、不编造），回退补核 11-11 报告（目标日 11-12）：命中 2 / 未命中 2 / 不可核验 1，口径 A 40% / 口径 B 50%。
- **数据缺口**：21 类，见报告附录 B。
- **三重校验**：HTML 标签 0 错 / 0 外部依赖 / 64 图号唯一；PDF 57 页 A4、0 空白页、0 页眉残留、64 图号全命中；目视抽查封面 / 图表密集页 / 表格密集页 / 末页通过。

## 三、本次发现并修正的口径问题

`report_context.json` 的 `chain_d5 = +118.88 亿`、`chain_d20 = −318.66 亿` 只汇总了含 `d5` 子键的通信设备与半导体，**漏计元件分项**（5 日 −5.09 亿 / 20 日 −368.9 亿）。统一报告改用三链 `today_out.d5_yi / d20_yi` 全量求和：

| 口径 | 5 日 | 20 日 |
|---|---|---|
| 原落盘字段（两链） | +118.88 亿 | −318.66 亿 |
| **三链全量求和（采用）** | **+113.79 亿** | **−687.56 亿** |

差异已写入报告附录 B 与 `report_context.json` 的 `gaps`；两种口径下 20 日均为负，方向结论不变。

## 四、定时任务定位与更新

| 项 | 值 |
|---|---|
| 任务 ID | `f0c0c53b-c8b3-4830-821f-f13c7ba32c44` |
| 名称 | A股涨停板龙虎榜统一深度投研报告（全球广度·中国高度·金融科技深度｜每交易日 18:00 · v4.0.2） |
| 调度 | `FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR;BYHOUR=18;BYMINUTE=0` |
| 工作目录 | `/Users/wdj/WorkBuddy/2026-09-11-17-06-29` |
| 状态 | PAUSED（本次同步**未擅自启用**） |

本次把任务 prompt 的阶段 D「参考实现」由 11-11 旧模板改为指向 11-13 实战版 `dragon-tiger-20261113/unified/build_unified.py` + `charts.py`，并补入「阶段 D 实现基线」八条（64 SVG / 31 表 / ≥40 页、`--no-pdf-header-footer`、三重校验、三链口径修正、市场快照基准日、涨停源按代码聚合、失败隔离与幂等、样本仅作结构示例）。跨阶段纪律九条、资金口径、闸门、免责声明**一字未改**。

## 五、三处同步落点与平台安全标记

| 目标 | 落点 | 结果 |
|---|---|---|
| GitHub | `templates/unified/`（四阶段脚本 + `charts.py` + 示例 JSON + README）、`docs/unified-report-20261113.html / .pdf`、本文档；`skill/SKILL.md` 由远端 **v4.0.3 全量版（124KB）升级为 v4.0.5（133KB）**，含 §18.12/§18.13；新增 `skill/docs/unified-deep-research-pipeline-20261113.md`，同步 `skill/README.md` 与 `skill/skill-card.md`；README 追加统一流水线章节与 WorkBuddy 定时任务表（保留原有 220 行详细结构） | 已推送 `4cc0be6`（`3e50400..4cc0be6 main`），远端校验 `build_unified.py` 96,925B / 样本 PDF 4,880,718B / `SKILL.md` 132,970B 均存在 |
| ClawHub | slug `a-share-dragon-tiger-report`：**4.0.4** 引入 §18.12 与同步记录；**4.0.5** 增 §18.13 权限边界、README 安装脚本去 `rsync --delete`、示例数据快照化 | 两次发布接口均返回 `ok / versionId`。**发布为异步入库**：4.0.4 约 15 分钟后出现在公开版本列表并成为 `latest`；4.0.5 发布较晚，复核时仍在异步队列。对 4.0.4 重发返回 `Version already exists` 属正常去重，非审核拒绝 |
| WorkBuddy 定时任务 | `f0c0c53b-c8b3-4830-821f-f13c7ba32c44` 阶段 D 参考实现与实现基线写回 | 已写回并复核，`status` 保持 **PAUSED**，调度 / cwds / 跨阶段纪律九条均未变 |

**远端历史分叉处理（运维注记）**：本地克隆原为较旧的精简分叉（`0aeae2e`），远端 `main` 已被重写为技能包全量镜像
（`3e50400`，含 `assets/framework/reports/templates/bii`），两者**无共同祖先**、`git push` 被拒。
未使用强推：先建 `backup/unified-sync-20261114` 保留本地历史，再把工作分支重置到 `origin/main`，
以远端内容为基底叠加本次改动后正常 fast-forward 推送。原有远端文件与目录全部保留。

**推送网络注记**：本机代理 `http://127.0.0.1:49921` 在 HTTP/2 下对 `github.com` 报
`Empty reply from server / CONNECT tunnel 502`；用 `git -c http.version=HTTP/1.1 push origin main` 即通。

**平台安全标记（如实登记）**：ClawHub 4.0.3 版本级扫描为
`status=suspicious / hasWarnings=true / 73 issues / DO_NOT_INSTALL`，LLM 复核点名四项：
① 安装脚本 `rsync --delete` 可删除目标目录独有文件；② 固定 GitHub 远端整包发布超出报告生成范围；
③ 未声明工具权限边界；④ 示例硬编码数据可能被当作当期真值。
4.0.5 已逐条收敛（备份后逐文件覆盖 / §18.13 权限边界表 / `*.example.json` 与样本标注为快照 /
`git push` 与发布明确为人工运维动作），技能卡「Known Risks and Mitigations」同步登记。
**是否解除标记由平台复核决定**，本次未绕过扫描、未删除任何风险说明。

**最终复核（2026-11-14 14:38 CST）**：4.0.5 已完成扫描、公开可见并成为 `latest`（版本总数 10）；
远端 `SKILL.md` 哈希 `eeb1282e5a05…` 与本地完全一致，新文档 `docs/unified-deep-research-pipeline-20261113.md` 已入库。
扫描结论**仍为 `SUSPICIOUS / DO_NOT_INSTALL`**，但问题数 4.0.3 → 4.0.4 → 4.0.5 依次为 **73 → 72 → 70**，
LLM 复核置信度由 high 降为 medium；剩余提示集中在「研究用途与金融建议表述不一致、筛选链路 fail-open、
部分大文件（如 1MB 的 `assets/echarts.min.js`）扫描覆盖不全」。这些属于平台静态扫描口径，
本次未为消警告而删减历史语料或功能模块，留待后续版本按扫描项逐条处理。

## 六、纪律与免责

本金 ¥100,000（2026-11-13 由 ¥7,000 变更）只改绝对金额；比例纪律、情绪闸门六项阈值、分母失真规则、W1–W5 定级、五条铁律、两套闸门分别判定原则不变。三层只读旁路无决策权，7+3 投行量化穿透字段一律标「数据缺口·待核」。跨市场 / 跨期数据逐项标注基准日，基准日不一致只做方向与结构比较。

> 本报告基于公开数据生成，属研究框架与决策辅助工具，不构成投资建议、收益承诺或操作指令；历史数据不代表未来表现。

---
**Author**：Wang Dongjie 王东杰 · Wdj_@163.com
