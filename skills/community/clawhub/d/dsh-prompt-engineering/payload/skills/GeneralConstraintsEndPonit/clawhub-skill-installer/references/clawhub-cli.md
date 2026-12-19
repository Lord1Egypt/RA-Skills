# clawhub CLI 路径语义与错误对照

基于 clawhub 0.28.0 实测（含 `dist/cli/globalOpts.js`、`dist/cli/commands/skills.js` 源码核对）。

## 目录解析

```
最终技能目录 = resolve(workdir, dir ?? "skills")
锁文件      = workdir/.clawhub/lock.json
```

`workdir` 优先级：

1. `--workdir <dir>`
2. 环境变量 `CLAWHUB_WORKDIR`（旧名 `CLAWDHUB_WORKDIR` 兼容）
3. 当前目录 —— **仅当** 当前目录已有 `.clawhub` 标记
4. clawdbot 默认工作区
5. 回落到 cwd

`dir` 只接受**相对** workdir 的路径，默认 `skills`。

### 落盘位置的唯一决定式

```js
function skillTarget(dir, ref) {
  if (ref.sourceRef) return join(dir, ref.slug);
  return ref.ownerHandle ? join(dir, `@${ref.ownerHandle}`, ref.slug) : join(dir, ref.slug);
}
```

即：带 owner 的引用（几乎所有 ClawHub 原生条目）**必然**多一层 `@owner`，无开关可关。只有 `skills-sh:` / 带 sourceRef 的条目才是平铺，而这类当前装不上（见下）。

## 常用命令

| 命令 | 说明 |
|---|---|
| `clawhub search <query>` | 搜技能 |
| `clawhub inspect <ref>` | 只取元数据与文件清单，不安装（装前审查用） |
| `clawhub install <ref> [--version <v>] [--force]` | 安装；`--force` 覆盖已存在目录 |
| `clawhub list` | 列出 staging 中被追踪的技能与版本 |
| `clawhub update [<ref>] [--all]` | 更新 |
| `clawhub uninstall <ref> --yes` | 卸载；不带 `--yes` 在非交互环境会失败 |
| `clawhub pin <ref>` / `unpin` | 锁定/解锁某技能使其不被 update 改动 |
| `clawhub star <ref>` | 收藏 |

全局选项（写在子命令**之前**）：`--workdir`、`--dir`、`--site`、`--registry`、`--no-input`。

环境变量：`CLAWHUB_WORKDIR`、`CLAWHUB_SITE`、`CLAWHUB_REGISTRY`、`CLAWHUB_CONFIG_PATH`、`CLAWHUB_DISABLE_TELEMETRY`。

## 错误原文对照

| 输出 | 含义 | 处理 |
|---|---|---|
| `Installed <slug> v<x> -> <path>` | 成功，`<path>` 就是真实落盘位置，务必核对是否含 `@owner` | 若含 `@owner` 且加载器只扫一层，需铺平 |
| `Skill not found or unavailable to this account` | 引用不存在、写错大小写、或该版本已下架/被扫描暂缓 | 用 `clawhub search` 重取 reference；注意 slug 不等于包名 |
| `Downloaded skills.sh folder hash does not match the approved ClawHub resolver` | `skills-sh:` 前缀条目的解析结果与登记哈希不符，CLI 侧拒绝安装（当前为普遍现象，非本地问题） | 改用非 `skills-sh:` 的同功能包 |
| `Not installed: @owner/slug` | 该目录不在 lock.json 中（例如被手工拷进 staging） | 直接删目录即可，不影响其他技能 |
| `Pass --yes (no input)` | 非交互环境下 uninstall 等需确认 | 追加 `--yes` |
| `upstream connect error or disconnect/reset before headers` | 打到 `hub.openclaw.ai` 而非 `clawhub.ai` 时的网关错误 | 用 `https://clawhub.ai/api/v1/search?q=...` 检索 |

## 检索 API（用于批量筛包）

```bash
curl -s "https://clawhub.ai/api/v1/search?q=vue&limit=10"
```

返回 JSON，关键字段：`install.reference`（安装时用的引用）、`downloads`、`displayName`、`description`、`canonicalUrl`。

注意 `hub.openclaw.ai` 与 `clawhub.ai` 不是同一套可用端点，前者常返回 `upstream connect error`，检索请用后者。

## DSH 加载条件（与 ClawHub 落盘无关）

ClawHub 能装上，不代表 DSH 能识别。DSH 对 `skills/<slug>/` 还要求：

- 入口文件名精确为 `SKILL.md`（区分大小写，小写 `skill.md` 不认）
- 文件首行开始有 YAML frontmatter：`---` 开头、`---` 结尾，块内 `name` 与非空 `description` 都存在
- 目录直接位于 `skills/` 下，不能是 `@owner` 这一层
- 同一 slug 只保留一个 owner 的包

`clawhub inspect` 不会因为缺少 frontmatter 而报错；装前看 `skill.description` 是否以 `---` 开头，装后以 `dsh-skills.mjs verify` 为准。

## 已知无效写法

```bash
clawhub install ivangdavila/vue --workdir D:\dsh_home   # 错：全局选项必须在子命令前
clawhub install antfu/vue                                # 错：skills-sh 条目不能简写，
                                                         #     必须用检索返回的完整 install.reference
clawhub install "skills-sh:antfu/skills/vue"             # 能识别，但当前报 hash 不匹配
```
