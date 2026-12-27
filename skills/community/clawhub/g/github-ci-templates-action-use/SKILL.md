---

name: github-ci-templates-action-use

slug: github-ci-templates-action-use

displayName: GitHub CI 模板脚本 Action 使用

version: '1.3.2'

summary: 在 GitHub Actions 中使用 dtapps/ci-templates Action 同步 CI 模板脚本，并在 Makefile 补齐同步目标。

license: MIT

description: "帮助用户在 GitHub Actions 中配置 dtapps/ci-templates，把模板仓库的 CI 脚本复制到当前仓库，按需选择 with 分组，版本由 uses 的 ref 固定；缺失时同时在 Makefile 补齐 fetch-scripts / update-fetch-scripts 两个同步目标。适用于 Action 配置、分组选择、版本固定、Makefile 目标补齐与排障。"

display_name: "GitHub CI 模板脚本 Action 使用"

display_name_en: "GitHub CI Templates Action Usage"

description_zh: "在 GitHub Actions 中使用 dtapps/ci-templates Action 同步 CI 模板脚本，按需选择 with 分组，用 ref 固定版本，并补齐 Makefile 同步目标。"

description_en: "Use the dtapps/ci-templates action in GitHub Actions to copy CI template scripts into the repository, pick optional with groups, pin versions via the action ref, and add Makefile sync targets."

---

# GitHub CI 模板脚本 Action 使用

## 模板标识

本 SKILL 对应的配置模板名为：**GitHub CI 模板脚本 Action 使用（github-ci-templates-action-use）{{version}}**。项目落地时必须在生成的 workflow 片段头部注释原样保留该名字，格式为 `displayName（name/slug）<version>`。

`{{version}}` 是**动态占位**，不是字面量：**实现本模板（生成 workflow 片段）时，读取本 SKILL frontmatter 的 `version` 字段，把它的真实值拼入头部注释**。既不得在文档/配置里写死某个具体版本号，也不得把 `{{version}}` 字样留在最终产物里。模板名或该注释缺失会导致无法追溯原始模板。

## 适用范围

在已有 GitHub 项目中使用 Action：

`dtapps/ci-templates@<ref>`

本 SKILL 同时负责在业务仓库的 `Makefile` 里补齐「同步 相关」的两个目标（`fetch-scripts` / `update-fetch-scripts`）。只处理 Action 与 Makefile 配置使用，不涉及源码开发。

## 第一步：先检查 Makefile

实现前必须先看目标仓库的 `Makefile`（`makefile` / `GNUmakefile`）里有没有这两个目标：

- `fetch-scripts`
- `update-fetch-scripts`

按检查结果处理：

- **都存在**：按下面「Makefile」和「配置示例」实现；`fetch-scripts` 里带了 `--with <分组>`，就把同样的分组填进 Action 的 `with` 输入；没带 `--with` 就不给 Action 传 `with`。
- **缺任意一个**：**先停下来向用户提问确认**（是否需要补齐这两个目标、Action 需要哪些 `with` 分组），得到答复后再实现。不要擅自新增、改写或删除 make 目标。

## Makefile（同步 相关）

用户确认需要补齐后，把下面片段加入 `Makefile`；已有则核对内容，不要重复添加：

```makefile
#####################
## 同步 相关
#####################

.PHONY: fetch-scripts
fetch-scripts: ## 同步 CI 模板脚本（缺失下载，sha256 不同则更新）
	@echo "[Scripts] 同步 CI 模板脚本..."
	sh scripts/ci/fetch-scripts.sh

.PHONY: update-fetch-scripts
update-fetch-scripts: ## 更新 fetch-scripts.sh 自身（按 CI 平台自动选源）
	mkdir -p scripts/ci
	@platform=default; \
	if [ "$${GITHUB_ACTIONS:-}" = "true" ]; then \
		platform=github; \
	elif [ "$${CNB:-}" = "true" ]; then \
		platform=cnb; \
	fi; \
	case "$$platform" in \
		github) url='https://raw.githubusercontent.com/dtapps/ci-templates/main/scripts/ci/fetch-scripts.sh' ;; \
		*) url='https://cnb.cool/dtapp/ci-templates/-/git/raw/main/scripts/ci/fetch-scripts.sh' ;; \
	esac; \
	echo "[Scripts] 更新 fetch-scripts.sh 自身 (platform=$$platform, url=$$url)"; \
	curl -fsSL "$$url" -o scripts/ci/fetch-scripts.sh
```

说明：

- `--with` 分组是可选的：模板里的 `fetch-scripts` 默认不带 `--with`；项目需要额外脚本时，在 `sh scripts/ci/fetch-scripts.sh` 后追加 `--with <分组>`（可重复，也可逗号分隔）。
- 每行命令前必须是 Tab 缩进，不能写成空格。
- 如果仓库里还没有 `scripts/ci/fetch-scripts.sh`，先执行 `make update-fetch-scripts` 拉取脚本自身，再使用 `make fetch-scripts`。
- 两个目标的关系：`make fetch-scripts` 同步清单里的脚本（缺失下载，已存在比 sha256，不同才更新）；`make update-fetch-scripts` 只更新 `fetch-scripts.sh` 自身，不碰其它脚本。

## 第二步：在 workflow 中使用 Action

放在 job 的 `actions/checkout` 之后、调用这些脚本的步骤之前：

```yaml
      # GitHub CI 模板脚本 Action 使用（github-ci-templates-action-use）1.0.0
      - name: 同步 CI 模板脚本
        uses: dtapps/ci-templates@v1.2.3
```

需要额外分组时，取消注释并按需填写（可选，逗号或空格分隔）：

```yaml
      - name: 同步 CI 模板脚本
        uses: dtapps/ci-templates@v1.2.3
        # with:
        #   with: <分组>
```

读取版本号时给步骤加 `id`：

```yaml
      - name: 同步 CI 模板脚本
        id: ci_templates
        uses: dtapps/ci-templates@v1.2.3
      - name: 使用模板版本
        run: echo "模板版本=${{ steps.ci_templates.outputs.version }}"
```

## 与 make 实现的对应关系

| make 目标              | 作用                                                           | 与 Action 的关系                                                                                               |
|------------------------|----------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------|
| `fetch-scripts`        | 调 `sh scripts/ci/fetch-scripts.sh` 拉清单里的脚本（需要网络） | workflow 里改成/增加 `uses: dtapps/ci-templates@<ref>` 步骤，分组与 `--with` 一致；Action 直接复制文件，不联网 |
| `update-fetch-scripts` | 重新下载 `scripts/ci/fetch-scripts.sh` 自身                    | Action 侧不需要；本地/CNB 继续用 make 时保留                                                                   |

两种方式可以并存：GitHub workflow 用 Action，本地或 CNB 流水线继续 `make fetch-scripts`。

## 参数

| 参数    | 默认值                    | 说明                                                                                        |
|---------|---------------------------|---------------------------------------------------------------------------------------------|
| `with`  | 空（仅基础清单）          | 可选。额外分组：`release` / `skill` / `fpk` / `wails3` / `goreleaser`，逗号或空格分隔可组合 |
| `root`  | `${{ github.workspace }}` | 落盘根目录；留空就是当前工作区                                                              |
| `cache` | `true`                    | 默认开启。内容一致时跳过不写盘；设为 `false` 则不做比对、始终覆盖                           |

`with` 分组（全部可选，基础清单始终复制；与 `scripts/ci/fetch-scripts.sh` 的清单一致）：

| 分组         | 额外复制的脚本                                                                                                                                                                      |
|--------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `release`    | `scripts/ci/delete-release.sh`、`describe-artifact.sh`、`render-ci-notice.sh`、`goreleaser-config.sh`、`generate-sha256sums.sh`、`generate-build-time.sh`、`generate-git-commit.sh` |
| `skill`      | `scripts/ci/sync-skill-version.sh`、`changed-skills.sh`、`publish-skillhub.sh`、`publish-clawhub.sh`、`publish-secure-skills.sh`                                                    |
| `fpk`        | `skills/goreleaser-packaging-spec-with-fpk/scripts/package-fpk.sh` → `scripts/goreleaser/package-fpk.sh`                                                                            |
| `wails3`     | `package-linux.go`、`package-darwin.go`、`package-windows.go`（`skills/goreleaser-packaging-spec-wails3/scripts/` → `scripts/goreleaser/`）                                         |
| `goreleaser` | 等价于 `fpk` + `wails3`                                                                                                                                                             |

未知分组会报错并以退出码 2 结束。

## 输出

| 输出      | 说明                                                               |
|-----------|--------------------------------------------------------------------|
| `version` | 模板版本，即 `uses` 里的 ref（例如 `v1.2.3`）；用 SHA 时是完整 SHA |

日志会打印 `模板版本：<ref>` 以及每个文件的结果（`✓ 新增：...` / `✓ 已更新：...` / `= 一致（跳过）：...`）。

## 版本号

- 复制出来的脚本版本 = 调用时 `uses` 写的 ref，**不是运行时拉最新**：`uses: dtapps/ci-templates@v1.2.3` 就固定是 v1.2.3。
- 只有写 `@main` 才会跟最新，生产不建议；推荐 Tag 或 commit SHA。
- 升级脚本：改 `@<ref>` 即可，不需要 `update-fetch-scripts`。

## 实现方式

- Action 是 composite action，直接从 `uses` 检出下来的 action 仓库（`GITHUB_ACTION_PATH`）把文件 `cp` 到工作区，**不联网、不涉及 npm 源**。
- 清单只维护在 `scripts/ci/fetch-scripts.sh` 一处；Action 运行时用 `--list` 读取清单，不重复维护文件列表。
- 默认开启内容比对（`cache: true`，可用 `with.cache: false` 关闭）：已存在的同名文件先比较内容（`cmp`，等价 sha256），一致就跳过不写盘，不同才覆盖，保证与当前 Action 版本一致。
- 落盘根目录用 `CI_SCRIPTS_ROOT` 指向工作区，避免写到 action 缓存目录。

## 迁移步骤

1. 检查目标仓库 `Makefile` 是否有 `fetch-scripts` 与 `update-fetch-scripts`；缺则先向用户提问，确认后按「Makefile（同步 相关）」补齐。
2. 确定 `with` 分组（可选）：与 `fetch-scripts` 里的 `--with` 保持一致；没有就不传。
3. 在相关 workflow job 的 `actions/checkout` 之后加入 Action 步骤，`uses` 固定到 Tag 或 SHA，片段头部保留模板标识注释。
4. 核对 workflow 的 `with` 与 Makefile 一致；保留 `update-fetch-scripts` 供本地/CNB 更新 `fetch-scripts.sh` 自身。

## 排障

### 报错「未知的 with 分组」

`with` 里写了不支持的分组名（或拼写错误）。只接受 `release` / `skill` / `fpk` / `wails3` / `goreleaser`，逗号或空格分隔；不传则只同步基础清单。

### 文件没落到预期位置

`root` 传了非空值会改落盘根目录；不传时落在 `github.workspace`。后续步骤的相对路径按工作区算。

### 版本一直是 main 的内容

检查 `uses:` 是不是写成了 `@main`；改成具体 Tag 或 commit SHA 即可固定。

### make fetch-scripts 报错 No rule to make target

Makefile 里还没有 `fetch-scripts` 目标，按本 SKILL 的 Makefile 片段补齐（注意 Tab 缩进）。

### make fetch-scripts 报错找不到 fetch-scripts.sh

仓库里还没有 `scripts/ci/fetch-scripts.sh`，先执行 `make update-fetch-scripts` 拉取脚本自身。

### 迁移后 workflow 里还在跑 `sh scripts/ci/fetch-scripts.sh`

Action 已经负责复制文件，不需要在 workflow 里再调用该下载脚本；两者可以并存，但不要重复在 workflow 里下载。
