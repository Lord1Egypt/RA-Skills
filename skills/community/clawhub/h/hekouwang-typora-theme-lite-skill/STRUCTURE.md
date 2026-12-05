# 目录结构（本仓库特例）

> 组织标准（目录）：`~/.user-agents/standards/huiyonghkw/skills/skill-structure.md`  
> 付费化口径：`~/.user-agents/standards/huiyonghkw/skills/skill-monetize.md`  
> 迁移执行手册：`~/.user-agents/standards/huiyonghkw/skills/skill-monetize-playbook.md`  
> 最终产物与公开交付：`~/.user-agents/standards/huiyonghkw/skills/skill-delivery-quality.md`  
> 本文件只写本仓特例与成熟度档位。渠道 × 版本见 [`RELEASE.md`](RELEASE.md)。  
> 公开面策略：**A. Lite 引流**（monetize 第 2.1 节）。版本同号：根 `VERSION` ↔ `edition/VERSION` ↔ `SKILL.md` / `_meta.json` / `edition/meta.paid.json`（`bump_version.py --check`）。  
> 更新：2026-12-02（渠道轴四目录齐：clawhub / skillhub / opencoder / skillpay；社区 skillhub 同哈希镜像）

---

## 成熟度

| 档 | 本仓状态 |
|---|---|
| **现况** | **L3** + 付费化：**SkillPay 商品已过审上架**；主仓 = Lite；Pro ∈ `edition/`；白名单 Pro 包；免费渠道 ClawHub + SkillHub 社区 + OpenCoder；bump；**渠道轴** `dist/<channel>/`（单包 + 当版材料）；日常 `git push origin`；Pages = `docs/` |
| **商品深链** | `scripts/links.sh` → `HKW_URL_SKILLPAY`（P0806000213890180） |
| **E1 留证** | 商品门已过；订单/安装留证随对话回执返回（playbook；不落盘） |
| **OpenCoder** | **已接入**：`pack-opencoder-zip.py` 自 ClawHub zip 生成净化 Lite（同号变体，不新增产品线） |
| **SkillHub** | **社区免费版**与 ClawHub 共用 Lite zip；**按次不做**（C1） |

---

## 命名

| 版本 | 命名 | 交付 |
|---|---|---|
| 专业版 | `hekouwang-typora-theme-skill` | `dist/skillpay/…-paid.zip` + `skillpay.md` / SkillPay |
| 免费版 | `hekouwang-typora-theme-lite-skill` | GitHub + Pages + ClawHub + SkillHub 社区 |

根 `SKILL.md` = Lite（MIT）；`edition/SKILL.paid-section.md` = Pro 增补（`pack.sh` 拼接）。

---

## 目录树

```text
hekouwang-typora-theme-skill/   # 本机开发家；origin = 公开 Lite
├── SKILL.md · _meta.json       Lite（name: *-lite-skill）
├── scripts/ · references/ · theme/ · demo/
├── docs/                       GitHub Pages（含付费档预览图；品牌标 `images/icon-typora.svg` + PNG 档）
├── listing-skillpay.md         货架文案真源（入库；不进安装包）
├── materials/                  本机运营物料（本仓特例：gitignore，不入库）
├── RELEASE.md · STRUCTURE.md · AGENTS.md · .clawhubignore
├── VERSION                     = edition/VERSION（镜像；真源 edition/VERSION）
├── edition/                    本地仓：Pro 增量（无公开远程）
├── roadmap/                    本地仓：升级与作战地图（规划平铺根目录；不留过程凭证）
├── services/README.md          本期无按次服务（C1）
└── dist/                       不版控；渠道轴（见下）
    ├── README.md               渠道索引（打包脚本生成）
    ├── clawhub/                Lite zip（ClawHub）
    ├── skillhub/               社区免费版同哈希镜像 + skillhub.md（本仓无按次）
    ├── opencoder/              净化 Lite + opencoder.md / self-test / media
    └── skillpay/               Pro zip + skillpay.md
```

```text
专业版 zip  =  主仓（Lite）  ∪  edition/
免费版/公开 =  主仓本身（git push origin → *-lite-skill；Pages = docs/）
```

本仓按组织标准第 8.2 节采用默认**渠道轴**：产物写在根 `dist/<channel>/`；每个「渠道 × 产品 × 版本线」只保留一个最新 ZIP 与当版填写材料，新包验收后删除同目录旧 ZIP。版本真源仍是 `edition/VERSION`，不由目录名承载。整个 `dist/` 不进 git、不放进 `edition/`。

**本仓特例（相对标准默认「`skillhub/` = 按次」）：** 拍板 C1 不做按次，但 SkillHub **社区**仍发免费 Lite。因此 `dist/skillhub/` 放社区免费版渠道副本（与 `clawhub/` 同哈希），附 `skillhub.md`；不得在此混放 Pro、OpenCoder 或虚构按次包。

**不再使用 `public/` worktree。**  
**不另开本机旁路目录 `hekouwang-typora-theme-lite-skill/`。**  
**禁止再建 `plans/`（已更名为 `roadmap/`；roadmap 下不建子目录）。**

---

## 推送

| Remote | 用途 |
|---|---|
| `origin` | 公开 Lite：`hekouwang-typora-theme-lite-skill`；**日常 `git push origin`** |
| `paid` | 可选；专业版仓 `hekouwang-typora-theme-skill`（private / 备份），**不要**把 Pro 源推进 `origin` |

禁止给 `edition/`、`roadmap/` 加公开远程。

---

## 导出与打包

| 命令 | 作用 |
|---|---|
| `python3 scripts/bump_version.py --check` | 双产物同号门 |
| `python3 scripts/build.py --tier free\|paid` | 构建 CSS |
| `./scripts/pack.sh` | Pro → `dist/skillpay/…-paid.zip` + 生成 `skillpay.md`；刷新 `dist/README.md` |
| `./scripts/pack-skill-zip.sh` | Lite → `dist/clawhub/`，并镜像 `dist/skillhub/` + `skillhub.md` |
| `python3 scripts/pack-opencoder-zip.py --force` | OpenCoder 净化 Lite（依赖 ClawHub zip；不改主仓源码） |
| `python3 scripts/sync_dist_materials.py` | 单包清理 / skillpay.md / skillhub 镜像 / 渠道索引（由 pack 调用） |
| `./scripts/unlock.sh <zip>` / `.\scripts\unlock-windows.ps1 <zip>` | 装付费包；macOS unlock 在开发树可同步回 `edition/` |

对外 URL 真源：`scripts/links.sh`（必须指向 `*-lite-skill` Pages）。

---

## 最终交付门禁映射

| 验收轴 | 本仓原生路径 |
|---|---|
| 版本与构建 | `bump_version.py --check`、`build.py --tier free\|paid`、`pack.sh`、`pack-skill-zip.sh`、`pack-opencoder-zip.py` |
| 视觉与安装 | `verify_layout.py --all`、真机截图、macOS / Windows 安装与重启验证 |
| 公开交付 | `docs/`、公开 `origin/main`、ClawHub / SkillHub latest 与文件清单回读 |
| SkillPay 文案 | `listing-skillpay.md` → 当版 `dist/skillpay/skillpay.md` 逐字一致；上传 ZIP 后从该文件重贴 |

**尚未覆盖**（delivery-quality；项目前不记 PASS）：最终包 Markdown 链接与锚点扫描、双构建 zip 内容哈希一致门禁、公开外链 HTTP 校验、完整宿主 Agent 行为验收、确定性 zip 时间戳。后续按原生工具最小增量补齐，不重写现有构建链，也不照抄 writer/terminal 脚本名。

---

## 禁止

- 免费版与专业版同名  
- 给 `edition/`、`roadmap/` 加公开远程  
- 把「必选 `public/`」或「旁路 lite 工作树」或根目录 `plans/` / roadmap 子目录写回本仓流程  
- `materials/` / listing 进 Skill/ClawHub 包  
- `materials/` 提交进主仓 git（本仓特例：本机挂载，见 `.gitignore`；与「可进 git」的组织默认不同，以本特例为准）  
- 把 Pro 源 / 付费 CSS 提交进 `origin`（公开 Lite）  
- Lite 包内出现无扩展名 `LICENSE`/`VERSION`、`docs/fonts/` 字体二进制（SkillHub 400）  
- 在 `dist/` 堆积历史 ZIP，或用 `archive/` / 版本目录规避单包清理  
- 把 SkillHub **按次**写成已启用；或把 OpenCoder **审核中/候选**写成已上架  

