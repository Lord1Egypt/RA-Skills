# sync-notes

> 在整个本地笔记库（Obsidian / CloudNotes / 纯 Markdown 目录）与 **Cloudflare R2** 之间做端到端加密的双向同步，底层基于 [`rclone`](https://rclone.org/) 的 `bisync` + `crypt` 实现。

这是一个可直接在 [OpenClaw](https://openclaw.ai) / Agent 中调用的技能（skill），核心为两个自包含 bash 脚本，也可直接手工运行或接入 macOS `launchd` / `cron` 定时同步。

[English](./README.md)

---

## 核心特性

- 🔒 **零信任加密**：客户端经 `rclone crypt` 加密，Cloudflare 侧仅存密文与加密文件名。
- 🔁 **完整双向同步**：`rclone bisync` 双向同步新增、修改与删除，冲突时保留 `conflict1`/`conflict2` 标记，绝不静默覆盖。
- 📱 **兼容 Remotely Save**：默认使用 `filename_encoding = base64`，与手机端 Obsidian Remotely Save 插件无缝互通同一 R2 存储桶。
- 🛡️ **定时运行安全**：内置原子并发锁（支持僵尸 PID 自动回收）、同步前冲突检查、失败退出码透传，以及写入前滚动本地备份。
- 🧰 **轻量自包含**：所有路径基于脚本位置推导，仅依赖 `bash` 与 `rclone`。

---

## 目录结构

```
sync-notes/
├── SKILL.md                      # 技能清单与 Agent 执行规范
├── README.md / README.zh-CN.md   # 使用说明
├── config/
│   ├── rclone.conf.example       # rclone 远端模板
│   ├── rclone.conf               # 真实配置（gitignored，chmod 600）
│   ├── .env.example              # 非 rclone 设置模板
│   ├── .env                      # 真实设置，含 CLOUD_NOTES_PATH（gitignored，chmod 600）
│   └── filter.txt                # rclone 过滤规则（默认排除 .obsidian/、.trash/、.DS_Store 等）
├── scripts/
│   ├── setup.sh                  # 交互式配置向导
│   └── sync.sh                   # 主入口 / 调度脚本
├── state/                        # bisync 基线与并发锁（gitignored）
├── logs/                         # 每次运行日志与总日志（gitignored）
└── backups/                      # 滚动本地快照（gitignored）
```

---

## 快速开始

```bash
# 1. 运行配置向导（写入 CLOUD_NOTES_PATH、rclone.conf 与 .env，权限 600）
./scripts/sync.sh setup

# 2. 检查配置与状态
./scripts/sync.sh status

# 3. 只读预览本地与远端差异
./scripts/sync.sh diff

# 4. 首次建立 bisync 基线
./scripts/sync.sh init

# 5. 日常双向同步（可随时加 --dry-run 预演）
./scripts/sync.sh bisync --dry-run
./scripts/sync.sh bisync
```

---

## 子命令

| 命令 | 行为 |
|---|---|
| `sync.sh setup` | 运行交互式配置向导，写入 `config/rclone.conf` 与 `config/.env`（`chmod 600`）。 |
| `sync.sh init [--force]` | 首次建立 bisync 基线（`rclone bisync --resync`）；已有基线需显式加 `--force`。 |
| `sync.sh bisync [--dry-run]` | 默认命令。双向同步，具备并发锁、前置冲突检查、写入前本地备份与真实退出码透传。 |
| `sync.sh diff` | 只读对比本地与远端文件差异，若存在基线则附带 `bisync --dry-run` 预演。 |
| `sync.sh ls [subpath]` | 列出远端解密后的文件列表（遵循 `config/filter.txt`）。 |
| `sync.sh download <glob> [--dry-run]` | 按通配符从远端拉取匹配文件，同时保留 `config/filter.txt` 中的排除规则。 |
| `sync.sh upload <glob> [--dry-run]` | 按通配符推送本地匹配文件到远端，同时保留 `config/filter.txt` 排除规则。 |
| `sync.sh status` | 查看配置、本地路径、锁状态、基线状态、冲突文件、备份与最近日志。 |

---

## 定时自动同步（macOS `launchd` / `cron`）

由于 `CLOUD_NOTES_PATH` 支持写在 `config/.env` 中，且 `sync.sh` 内置原子并发锁，可直接配置 macOS `launchd`（如 `StartInterval: 300` 每 5 分钟同步）或 `cron` 调用 `scripts/sync.sh bisync`。

> ⚠️ **避免重叠定时任务**：若整个笔记库包含子目录（如 `agents-knowledge-base/`），启用全库 `sync-notes` 定时同步后请停用针对该子目录的独立定时任务，避免两个 `bisync` 进程竞争同一目录。

---

## 协议

MIT-0。
