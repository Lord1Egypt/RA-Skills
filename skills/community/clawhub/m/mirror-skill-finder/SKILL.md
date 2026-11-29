---
name: mirror-skill-finder
description: Find and install agent skills across ClawHub, SkillHub (CN), GitHub, Gitee, AND the current agent platform's built-in skill store (WorkBuddy, CodeBuddy, DSH, Hermes, Qoder, Raccoon Work, OperitAI, pi, etc.), optimized for network-restricted regions (mainland China, Iran, Russia, etc.) — automatic GitHub connectivity probing, mirror speed-testing, and deduplicated comparison tables. Use when the user wants to find, discover, compare, or install agent skills.
---

# Mirror Skill Finder

Search and discover agent skills across **four public platforms** (ClawHub, SkillHub, GitHub, Gitee) **plus the current agent platform's built-in skill store** — with built-in mirror fallback for restricted networks.

## When to Use

✅ **USE this skill when:**

- "Find skills for [task]" / "Search for skills"
- "Is there a skill that can do X?"
- "Compare skills from different sources"
- "Install a skill" (after comparing options)

❌ **DON'T use this skill when:**

- Managing installed skills → `openclaw skills list` / `skillhub list`
- Creating new skills → use `skill-creator`
- The user already named the exact skill AND platform → install directly

## MANDATORY Workflow (3 Phases)

> **Hard rule: Phase 1 ends with a table and a STOP. Never install anything before the user explicitly picks an entry.**

### Phase 1 — Search & Deduplicate

Run all five searches **in parallel** (bash background jobs or sequential, whichever your runtime allows). Each search returns up to 10 candidates.

**1. ClawHub**

```bash
npx --yes clawhub@latest search "<keyword>" --limit 10
```

Extract: skill name, author, version, last-updated date.

**2. SkillHub (skillhub.cn, CN-accelerated registry)**

```bash
skillhub search "<keyword>" --limit 10
```

If the CLI is missing, install it first (CLI only, don't change install-source priority without asking):

```bash
curl -fsSL https://skillhub-1388575217.cos.ap-guangzhou.myqcloud.com/install/install.sh | bash -s -- --cli-only
```

**3. GitHub**

```bash
curl -s --max-time 10 "https://api.github.com/search/repositories?q=<keyword>+skill+in:name,description&sort=updated&per_page=10" \
  | jq '.items[] | {full_name, description, pushed_at, stargazers_count, html_url}'
```

A repo qualifies as a skill if it contains a `SKILL.md`. Verify quickly when in doubt:

```bash
curl -s -o /dev/null -w "%{http_code}" "https://raw.githubusercontent.com/<owner>/<repo>/HEAD/SKILL.md"
```

**4. Gitee**

```bash
curl -s --max-time 10 "https://gitee.com/api/v5/search/repositories?q=<keyword>+skill&per_page=10&sort=updated" \
  | jq '.[] | {full_name: path_with_namespace, description, pushed_at: updated_at, html_url, stars: stargazers_count}'
```

Same `SKILL.md` check applies (via `https://gitee.com/<owner>/<repo>/raw/master/SKILL.md`).

**5. Platform compatibility check (built-in store + install target)**

Detect the current platform (check for its config/skills directory under `~`, its CLI on PATH, or simply ask the user), then consult the compatibility matrix. If the platform has a built-in store, search it **in addition to** the public platforms and prefer it for the final install (first-party source, better network route).

#### Platform Compatibility Matrix (30+ platforms)

> **Vendor ≠ model ≠ agent product.** Always search the *product*, never the vendor or model name. Correct mappings: 智谱 → AutoGLM / AutoClaw(澳龙); Kimi → Kimi Work / Kimi Claw / Kimi Code; 讯飞 → AStudio / AstronClaw / ACode Harness; 阶跃星辰 → 阶跃 AI 桌面伙伴 / StepClaw; 360 → 纳米 Work; MiniMax → MiniMax Agent; 蚂蚁 → 灵光 / 阿宝 / 阿福; 美团 → LongCat 深度研究 / Tabbit / CatPaw. Open-weight models (MiniMax M2, LongCat-2.0, Ling 3.0, Step 3.7 Flash, 星火 X2.5) are **model layer only** — skills are never installed "into a model", they only power the runtime above.

**Tier A — SKILL.md-native, local directory, auto-install:**

| Platform | Install target | Notes |
|---|---|---|
| OpenClaw | `~/.openclaw/skills/` (shared) / `<workspace>/skills/` (workspace, higher priority) | `openclaw skills search/install/list`; restart gateway after manual install |
| Claude Code | `~/.claude/skills/` (global) / `.claude/skills/` (project) | |
| OpenAI Codex CLI | `~/.codex/skills/` | also reads `.agents/skills/` |
| Gemini CLI | `~/.gemini/skills/` | |
| Qwen Code | `~/.qwen/skills/` (user) / `.qwen/skills/` (project) | native installer: `qwen skills install <git-url\|zip\|dir> --scope user\|project` |
| OpenCode | `~/.config/opencode/skills/` (global) / `.opencode/skills/` (project) | also reads `~/.claude/skills/` and `~/.agents/skills/` |
| goose | `~/.config/goose/skills/` | |
| pi coding agent | `~/.pi/agent/skills/` (global) / `.pi/skills/` (project) | no central store; `git clone` community collections (e.g. `badlogic/pi-skills`) |
| Cline | `~/.agents/skills/` | community-documented |
| Kimi Code (CLI / VS Code / desktop) | `~/.config/agents/skills/` | community-documented; `/login` auth, K3/K3.1 Pro; Agent SDK open-sourced — verify dir against current docs |
| Astron Agent / Astron RPA (讯飞开源) | probe for skills dir (OpenClaw-style layout likely) | open-source harness; ACode Harness itself is AStudio's kernel |
| OpenHands | `~/.openhands/skills/` | |
| Cursor / Windsurf / Roo Code / Continue / ZCode | `~/.cursor/skills/` / `~/.codeium/windsurf/skills/` / `~/.roo/skills/` / `~/.continue/skills/` / `~/.zcode/skills/` | community-documented; verify against current docs if install fails |
| TRAE / TRAE CN (IDE) | `.trae/skills/<name>/SKILL.md` (project) / Settings → Rules & Skills → Skills → import SKILL.md or zip (global) | also CLI: `npx skills add <git-url> --skill <name>`, space-select **TRAE** (intl) or **TRAE CN** |
| TraeWork (SOLO) | 插件市场 → 技能页签 → 上传技能 (zip / .skill, SKILL.md must be at zip root) | also has a built-in market tab; project-level path `.trae/skills/`, global `~/.traecli/skills/` |

**Tier B — has built-in skill store (CLI or in-app):**

| Platform | Built-in store | How to search / install | Local skills dir |
|---|---|---|---|
| WorkBuddy | Built-in skill/plugin marketplace | Use the runtime's native skill-search tools | `~/.workbuddy/skills/` |
| CodeBuddy | Official SkillHub market (12k+ skills) | Ask the in-chat agent (natural-language install) or marketplace UI | `~/.codebuddy/skills/` (global) / `.codebuddy/skills/` (project) |
| DSH / DSH-go (DeepSeek Harness) | dsh-market + dsh-skill-store plugin (aggregates SkillHub / ClawHub / GitHub) | `dsh plugin --profile web add dsh-skill-store`, then search in DSH Web UI → Settings → Skill Store; chat command `/find-plugin` | `~/.dsh/skills/` |
| Hermes (Nous Research) | Hermes Marketplace | `hermes plugins install <name>` (CLI) or desktop deep link | `~/.hermes/skills/` |
| Qoder / Qoder CN (阿里灵码) | In-app 技能广场 (Extensions → Skills) | No verified terminal search (2026-11) — probe generically; manual fallback: install by placing the `SKILL.md` folder | `~/.qoder/skills/` / `~/.lingma/skills/` (CN IDE) / `~/.qoderwork/skills/` / `~/.qoder-cn/skills/` (CLI) |
| TeleAgent (中国电信星辰) | In-app 技能广场 (20k+ skills): left menu 技能·专家·应用连接 → 技能 | No verified terminal search (2026-11); in-app supports natural-language skill search with confirm-then-install — probe generically first | App-internal |
| OperitAI (Android) | In-app unified market (Skill / MCP / ToolPkg) | No verified terminal search (2026-11) — probe generically; manual fallback | App-internal |
| Raccoon Work (商汤小浣熊) | In-app 能力中心 → Skill 市场; official skills also published to ClawHub (`Raccoon-Office/*`) | No verified terminal search (2026-11) — probe generically; manual fallback | App-internal |
| 扣子 Coze | 技能商店 (free/paid skills) | No verified terminal search (2026-11) — probe generically; console/desktop manual path: 扣子编程 (code.coze.cn) → 技能 → 上传技能包 (.zip/.skill, root-level SKILL.md); desktop 端开启「允许 Coze 访问本地文件」后可扫描本机含 SKILL.md 的文件夹直接注册，无需上传；注意自定义技能单次生效，新任务需重新添加 | Cloud (desktop scan only) |
| HiAgent / AgentKit (火山引擎) | Enterprise 技能空间 | No verified terminal search (2026-11) — probe generically; console manual path: 创建技能 → 上传压缩包 (zip, batch ≤30) or TOS URL; requires enterprise console access | Cloud console |
| 智谱 AutoClaw (澳龙) | OpenClaw wrapper — 50+ preloaded skills | **Treat as OpenClaw-compatible**: probe `~/.openclaw/skills/` and its own CLI first; OpenClaw ecosystem commands likely work | probe (OpenClaw-style) |
| 讯飞 AstronClaw | 130+ built-in official skills; Astron SkillHub registry (`skill.xfyun.cn`, open-source `iflytek/skillhub`) | SkillHub is ClawHub-client compatible — `npx clawhub` style search works against it; probe its own CLI too | probe |
| 阶跃 StepClaw (阶跃龙虾 / 桌面伙伴) | OpenClaw-ecosystem compatible (5000+ skills) | **Probe OpenClaw paths first** (`~/.openclaw/skills/`), then its own store; global memory stored locally | probe (OpenClaw-style) |
| 360 纳米 Work | 50k+ skills factory-loaded, 100+ models, 500+ job experts | No verified terminal search (2026-11) — probe generically; supports remote PC takeover (麒麟/openKylin adapted) | App-internal |

**Tier C — cloud / hosted agents, no local skills directory (manual delivery only):**

Manus, Genspark, Flowith, ChatGPT Agent, Devin, 实在 Agent, 智谱 AutoGLM (cloud-phone/PC operator), Kimi Work / Kimi Claw, MiniMax Agent (M2, 闪电/专业 dual mode), 蚂蚁灵光 2.0 / 阿宝 / 阿福, 美团 LongCat 深度研究 / Tabbit (AI browser) / CatPaw / 小团·小美 — these run in the vendor's cloud or are vertical apps without a verified SKILL.md skills path. Do NOT auto-install. Probe generically first (vendor APIs may exist); if probing fails, deliver the skill folder as a ZIP and point them to the platform's skill/knowledge upload feature (e.g. Manus's skill upload in settings, if available in their plan). Aider has no skills system at all — best-effort fallback is converting the SKILL.md instructions into a `CONVENTIONS.md` for the repo.

Rules for this source:

- **Unverified stores — probe generically before assuming anything.** Vendors ship built-in skill stores frequently; this matrix may lag behind reality. For any platform without a verified search path (currently Qoder, TeleAgent, OperitAI, Raccoon Work, Coze, HiAgent — and anything not in the matrix), run the **generic probing sequence below first**. Only if probing fails, fall back to manual in-app guidance. Report it as *"could not verify programmatically"*, never as *"does not exist"*.

#### Generic Built-in Store Probing (any platform)

```bash
# 1) CLI probe — look for skill/plugin/store subcommands on the platform's CLI
<platform-cli> --help | grep -iE "skill|plugin|store|market|extension"
<platform-cli> skills search "<keyword>"
<platform-cli> plugin search "<keyword>"
<platform-cli> skill search "<keyword>"

# 2) Local manifest probe — stores often keep a local index of available skills
find ~/.<platform> ~/.config/<platform> -maxdepth 4 \( -iname "*.json" -o -iname "*store*" -o -iname "*market*" -o -iname "*registry*" \) 2>/dev/null

# 3) Docs/API probe — search for the vendor's skill-store API before giving up
#    e.g. WebSearch "<platform> skill store API search endpoint", then curl it with the keyword
```

Decision order: CLI subcommand found → use it; local manifest found → query it; official API found → `curl` it; all fail → manual in-app steps + honest "could not verify programmatically" note.
- **DSH's dsh-skill-store aggregates SkillHub / ClawHub / GitHub** — results will heavily overlap with the other searches; the dedup rules below handle this.
- Skills directories marked **community-documented** may change between versions — if a skill doesn't load after install, check the platform's current docs before blaming the skill.

#### Deduplication Rules

The same skill often appears on multiple platforms (SkillHub indexes ClawHub-style skills; ClawHub entries usually originate from GitHub repos). Merge duplicates:

- **Key**: normalized skill name (lowercase, strip `-`/`_`/spaces) + normalized author/org name.
- If the ClawHub / SkillHub entry points to a GitHub source repo, merge it into that repo's row and link to the **canonical repo**.
- Keep the row's **版本** from the platform that has versioning (ClawHub/SkillHub); if none, `—`.
- Keep the newest **最后更新时间** across merged entries (format `YYYY-MM-DD`).
- **所属平台** lists every platform hosting it, ordered by recommended install source: current platform's built-in store first, then official registries (ClawHub/SkillHub), then raw git platforms (GitHub/Gitee).
- Entries from aggregator stores (e.g. DSH's dsh-skill-store) inherit their upstream platform tag, with the store noted in parentheses, e.g. `SkillHub (via DSH store)`.

If GitHub API is unreachable but the other platforms returned results, say so — do NOT fake GitHub rows.

#### Output Format (in chat, NOT a file)

| skill名称 | 作者 | 版本 | 最后更新时间 | 所属平台 |
|---|---|---|---|---|
| [pdf](https://github.com/anthropics/skills) | anthropics | 1.0.0 | 2026-09-16 | ClawHub · SkillHub · GitHub |
| [sql-toolkit](https://gitee.com/openclaw/sql-toolkit) | openclaw | — | 2026-10-02 | Gitee · GitHub |

Rules:

- skill名称 is a hyperlink to the canonical repo / skill page.
- One row per unique skill, never one row per platform.
- If a platform returned nothing, say so in one line below the table — do not pad.
- End with: "请选择要安装的技能（输入序号或名称），并说明安装目录。"

**STOP HERE. Wait for the user's choice.**

### Phase 2 — Network Detection (only if the chosen source is GitHub)

Do not ask the user's country. Probe directly — networks change daily and this covers mainland China, Iran, Russia, and any other restricted region automatically.

```bash
# TTFB probe against GitHub
for host in api.github.com github.com raw.githubusercontent.com; do
  echo -n "$host: "
  curl -s -o /dev/null --max-time 5 -w "%{http_code} %{time_starttransfer}s\n" "https://$host"
done
```

- **All reachable with TTFB < 3s** → normal mode, use official URLs.
- **Any host failed / TTFB ≥ 3s** → restricted mode: run the mirror speed test below.

**Mirror speed test (always at runtime, never trust a hardcoded list):**

```bash
for proxy in https://ghfast.top https://gh-proxy.com https://ghproxy.net https://mirror.ghproxy.com https://github.moeyy.xyz; do
  echo -n "$proxy: "
  curl -s -o /dev/null -L --max-time 8 \
    -w "%{http_code} TTFB=%{time_starttransfer}s total=%{time_total}s\n" \
    "$proxy/https://raw.githubusercontent.com/git/git/master/README.md"
done
```

Pick the mirror with **HTTP 200 and the lowest total time** on a small real file. Then confirm with the actual clone:

```bash
git clone --depth 1 https://<mirror>/https://github.com/<owner>/<repo>.git
```

Fallback chain if all prefix-type mirrors fail:

1. `gitclone.com` (different format, no prefix concat): `git clone https://gitclone.com/github.com/<owner>/<repo>.git`
2. Domain-replacement mirrors (swap the domain): `kkgithub.com`, `bgithub.xyz`
3. Gitee: search whether the repo has an official mirror there (`gitee.com/api/v5/search/repositories?q=<owner>/<repo>`), then clone from Gitee directly.
4. jsDelivr for single files only (no clone): `https://cdn.jsdelivr.net/gh/<owner>/<repo>@<branch>/<path>`

Notes:

- GitHub **API search** cannot go through these proxies — if the API is blocked, GitHub rows from Phase 1 may be unavailable; rely on the other platforms and say so.
- Mirror sites die without notice. Re-test **every install**, report the winning mirror and its measured speed to the user.
- Third-party mirrors can tamper with content. For anything security-sensitive, verify checksums or compare against the official source.

### Phase 3 — Install the Chosen Skill

Use the **user's chosen platform**; if it's unavailable, ask before switching sources. If the skill exists in the current platform's built-in store, prefer that source (first-party, safer, better network route) — confirm with the user.

**Platform built-in store / native installer (per the compatibility matrix):**

- OpenClaw → `openclaw skills install <name>` (or drop the folder into `~/.openclaw/skills/` / `<workspace>/skills/`, then `openclaw gateway restart`).
- Qwen Code → `qwen skills install <git-url|zip|dir> --scope user` (or `--scope project`).
- WorkBuddy / CodeBuddy → use the runtime's native install tools (natural-language install or the marketplace UI).
- DSH → `dsh plugin --profile web add dsh-skill-store`, then install from the Skill Store UI.
- Hermes → `hermes plugins install <name>`.
- Tier A runtimes without a store (Claude Code, Codex, Gemini CLI, OpenCode, goose, Cline, OpenHands, pi) → copy/clone the skill folder into the platform's skills directory from the matrix.
- TRAE → `npx skills add <git-url> --skill <name>` (space-select TRAE / TRAE CN), or drop the folder into `.trae/skills/`; TraeWork → upload zip/.skill via 插件市场 → 技能.
- OpenClaw-wrapped products (智谱 AutoClaw, 阶跃 StepClaw, and similar 「龙虾」 variants) → try the OpenClaw paths/commands from the matrix first (`~/.openclaw/skills/`, `openclaw skills install`, `npx clawhub`), then the product's own CLI.
- Qoder / TeleAgent / OperitAI / Raccoon Work / Coze / HiAgent → run the **generic probing sequence** (Phase 1) first; if a CLI/API path is discovered, use it. Probing fails → give exact manual steps (which marketplace, which keyword; Coze wants a zip with SKILL.md at root uploaded in 扣子编程; HiAgent wants a console zip upload into a 技能空间).
- Tier C cloud agents (Manus, Genspark, Flowith, ChatGPT Agent, Devin, 实在 Agent) → deliver the skill folder as a ZIP with manual import instructions; do not auto-install.

**ClawHub** (into current OpenClaw workspace):

```bash
npx --yes clawhub@latest install <skill-name> --workdir .
```

**SkillHub** (must point `--dir` at the current agent's skills directory, or it installs to `./skills/` and gets ignored):

```bash
skillhub install <skill-name> --dir <skills-dir>
```

Skills directories for all supported platforms → see the **Platform Compatibility Matrix** in Phase 1 (Tier A).

**GitHub / Gitee** (git clone, mirror logic from Phase 2 applies to GitHub):

```bash
git clone --depth 1 <repo-url>
# then copy the skill folder (the one containing SKILL.md) into the agent's skills directory
```

## Pre-Install Safety Checklist

1. Check downloads / stars — prefer skills with real usage.
2. Read the skill's `SKILL.md` **before** installing; flag any script execution or credential access to the user.
3. ClawHub: check the security-audit status on the skill page.
4. Install one skill at a time; verify the agent picks it up (usually needs a session restart).

## Search Strategy Tips

- Try both English and Chinese keywords — SkillHub and Gitee hold many CN-authored skills that GitHub search misses.
- No results anywhere → try broader synonyms before giving up; report which platforms were queried.
- Rate-limited on ClawHub → wait, or fall back to SkillHub / GitHub raw search.

## Troubleshooting

- `npx clawhub` hangs → registry blocked; use `--registry https://registry.npmmirror.com` (CN) or install `clawhub` globally from a CN npm mirror first.
- Gitee API 403 → anonymous rate limit hit; retry later or pass `access_token` if the user has one.
- Skill installed but not recognized → wrong install directory or agent needs a restart; re-check with `--dir` and `skillhub list` / `openclaw skills list`.

## Related Skills

- `clawhub` — ClawHub CLI
- `skill-creator` — create your own skills
