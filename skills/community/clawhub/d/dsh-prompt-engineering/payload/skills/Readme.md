# Skills 安装与卸载指南

技能目录：`D:\dsh_home\skills`（每个技能一个文件夹：`skills\<slug>\SKILL.md`）

---

## 一、安装 Skill

### 1. 从 ClawHub 安装

```powershell
$inst = 'D:\dsh_home\skills\GeneralConstraintsEndPonit\clawhub-skill-installer\scripts\dsh-skills.mjs'

node $inst install <owner>/<slug> --root D:\dsh_home
```

例：`node $inst install ivangdavila/regex --root D:\dsh_home`

- `<owner>/<slug>` 是 ClawHub 上的发布者/技能名，可在 `clawhub search <关键词>` 的结果里看到。
- 安装器会自动从 staging 铺平到顶层 `skills\<slug>\SKILL.md`。
- 替换用 `node $inst replace <旧slug> <owner>/<新slug> --root D:\dsh_home`（先验新包，再删旧包）。
- 常见问题：提示 `Skill not found` → 该条目可能是插件而非技能，或引用写错。

### 2. 手工新增（自己写的技能）

1. 建目录 `skills\<slug>\`，里面放 `SKILL.md`。
2. 文件开头必须有 frontmatter：

```yaml
---
name: my-skill
description: 一句话说明这个技能什么时候用
---
```

3. 跑一次校验，会提示该技能还没登记：

```powershell
node D:\dsh_home\skills\Tooling\validator.mjs
```

4. 打开对应领域的索引文件（如 `skills\ThinkingModule\SoftwareDevelopment\index.yaml`），在 `skills:` 下加一行：

```yaml
  - { id: my-skill, path: ../../my-skill/SKILL.md, dispatch_keywords: [触发词1, 触发词2], coverage_keywords: [覆盖判定词] }
```

5. 再跑一次校验，直到 `PASS`。

### 3. 完成检查

```powershell
node D:\dsh_home\skills\Tooling\validator.mjs
node $inst verify --root D:\dsh_home
```

都通过后，**重开一个新会话**，新技能才会出现在技能列表里。

---

## 二、删除 / 卸载 Skill

### 1. 是 ClawHub 装的

```powershell
node $inst remove <slug> --root D:\dsh_home
```

例：`node $inst remove ivangdavila/regex --root D:\dsh_home`

它会从 staging 卸载并删掉 `skills\<slug>\` 目录。

### 2. 是手工写的技能

直接删除文件夹 `skills\<slug>\`（建议先备份）。

### 3. 清理索引（必须做）

打开该技能所在的领域索引（如 `skills\ThinkingModule\SoftwareDevelopment\index.yaml`），把 `skills:` 里 `id: <slug>` 的那一行删掉。

> 如果只删文件夹、没删索引：校验会报 `ERR broken ref ... -> ../<slug>/SKILL.md`。

### 4. 复验

```powershell
node D:\dsh_home\skills\Tooling\validator.mjs
node $inst verify --root D:\dsh_home
```

直到 `PASS` 与 `verify passed.`，然后重开会话。

---

## 三、注意

- 删除前先备份：`Copy-Item -Recurse D:\dsh_home\skills D:\dsh_home\skills-backup-<时间>`（备份放 skills 外面）。
- 不要用安装器升级安装器自己，手工「备份 → 替换 → 校验」。
- 详细原理见 `skills\README.md`；实操手册见技能 `skill-extend`。
