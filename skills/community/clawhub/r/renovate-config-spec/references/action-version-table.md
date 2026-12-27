# Action `with:` 版本输入与 Renovate 数据源对照表

维护范围：`skills/renovate-config-spec/`。新增 `dtapps/ci-templates/actions/<name>` 或引入新的 setup Action 时，**先查官方名单**；不在其中就登记到下方「需 `custom.regex`」。删除 Action 时同步删行，保持表格与实际 workflow 一致。

**落地 workflow 时**：凡 `uses` 命中下方「需 `custom.regex`」表且带对应 `with:` 版本输入（排除 `datasource` 为「无」的行），必须主动在版本行上方按表补 `# renovate:` 注释，不要等用户提出；同时启用 `custom.regex`、`customManagers` 与 `packageRules`（见 `manager-recipes.md`）。例外：若该 Action 已指定 `go-version-file`（从 Go 模块文件读取 CLI 版本），则不补 `# renovate:` 注释——版本由 `gomod` manager 更新 go.mod 自动带动。

**版本为 `latest` 或省略时先提问**：若命中本表或上方官方名单的 `with:` 版本输入（`version` / `wake-cli-version` / `sqlc-version` 等）写的是 `latest` 或没有写，**且未指定 `go-version-file`**，必须主动提问用户是否要改成当前最新版本号，等用户确认后再改，不要擅自修改。理由：`latest` 是动态值，Renovate 不会自动升级，且构建不可重现。

## 官方已支持（无需 `custom.regex`）

完整名单见 Renovate 官方文档：https://docs.renovatebot.com/modules/manager/github-actions/#updating-with-values-in-github-actions

命中的 Action 固定具体版本即可自动更新；写 `latest` 等动态值不会被升级（如 `golangci-lint-action`、`goreleaser-action` 的 `version: latest`）。

## 需 `custom.regex`

`with:` 版本输入不在官方白名单，按各 Action 的实际安装来源写 `# renovate:` 注释，不要凭工具名猜：

| `uses`                               | `with` 输入                 | `datasource`      | `depName` / `packageName`                              | 备注                                                                                                                                                                                                                   |
|--------------------------------------|-----------------------------|-------------------|--------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `dtapps/ci-templates/actions/wails3` | `version`                   | `github-tags`     | `wails3` / `wailsapp/wails`                            | 配 `allowedVersions: "^3.0.0"`                                                                                                                                                                                         |
| `dtapps/ci-templates/actions/wails3` | `wake-cli-version`          | `go`              | `wails3-wake-cli` / `cnb.cool/dtapp/wails3-wake`       | 仅 `wake-cli-install-mode: go-install` 时适用，版本写 Go module 版本（如 `v1.0.3`）；也支持 `go-version-file` 从 go.mod 读取该模块版本                                                                                 |
| `dtapps/ci-templates/actions/wails3` | `wake-cli-version`          | 无                | —                                                      | 默认 `wake-cli-install-mode: binary` 从 `cnb.cool` release 下载，Renovate 无现成 datasource；可用 `go-version-file` 从 go.mod 取版本（需 release 与 Go module 版本一致），或改用 `go-install` / 自建 `http` datasource |
| `dtapps/ci-templates/actions/wails`  | `version`                   | `github-tags`     | `wails` / `wailsapp/wails`                             | 配 `allowedVersions: "^2.0.0"`                                                                                                                                                                                         |
| `dtapps/ci-templates/actions/ent`    | `version`                   | `go`              | `ent` / `entgo.io/ent`                                 | 追 Go proxy 模块版本                                                                                                                                                                                                   |
| `dtapps/ci-templates/actions/fyne`   | `version`                   | `go`              | `fyne` / `fyne.io/tools`                               | 追 Go proxy 模块版本                                                                                                                                                                                                   |
| `dtapps/ci-templates/actions/gio`    | `version`                   | `go`              | `gogio` / `gioui.org`                                  | 同上                                                                                                                                                                                                                   |
| `dtapps/ci-templates/actions/mygo`   | `version`                   | `go`              | `mygo` / `github.com/egoist/mygo`                      | 同上                                                                                                                                                                                                                   |
| `dtapps/ci-templates/actions/nsgo`   | `version`                   | `github-releases` | `nsgo` / `nsgo-dev/nsgo`                               | 只有 nightly 预发布时需 `ignoreUnstable: false`                                                                                                                                                                        |
| `dtapps/ci-templates/actions/viva`   | `version`                   | `github-releases` | `viva` / `vivaui/viva`                                 | —                                                                                                                                                                                                                      |
| `sqlc-dev/setup-sqlc`                | `sqlc-version`              | `github-releases` | `sqlc` / `sqlc-dev/sqlc`                               | —                                                                                                                                                                                                                      |
| `go-task/setup-task`                 | `version`                   | `github-releases` | `task` / `go-task/task`                                | —                                                                                                                                                                                                                      |
| `nsis-dev/setup-nsis`                | `version`                   | `custom.nsis`     | `nsis` / —                                             | 版本源为 SourceForge `best_release.json`，`customDatasources` 配方见 `manager-recipes.md`                                                                                                                              |
| `codecov/codecov-action`             | `version`                   | `github-tags`     | `codecov-cli` / `codecov/codecov-cli`                  | Codecov CLI 版本；tag 带 `v` 前缀（如 `v11.4.0`）；默认 `latest`                                                                                                                                                       |
| `coverallsapp/github-action`         | `coverage-reporter-version` | `github-tags`     | `coverage-reporter` / `coverallsapp/coverage-reporter` | 版本号必须带 `v` 前缀（如 `v0.6.22`）；macOS 上该输入被忽略（Homebrew 固定装 latest）；默认 `latest`                                                                                                                   |

注释写法（`customManagers` 正则与 `packageRules` 配方见 `manager-recipes.md`「自定义 Action 的 with 版本（custom.regex）」）：

```yaml
- uses: dtapps/ci-templates/actions/wails3@<ref>
  with:
    # renovate: datasource=github-tags depName=wails3 packageName=wailsapp/wails versioning=semver
    version: 'v3.1.0'
```

## 无 `with:` 版本输入

无需 `custom.regex`，只更新 `uses: ...@<tag>`：

| `uses`                              | 说明       |
|-------------------------------------|------------|
| `dtapps/ci-templates/actions/cache` | 无版本输入 |

## 注意事项

- `go` datasource 追的是 Go proxy 模块版本（与 `go install` 的 `@version` 一致），不是 CLI `--version` 的输出；两者可能不同。
- `nsgo` / `viva` 的 `version` 输入允许不带 `v` 前缀（脚本会自动补 `v`），注释里写 `v` 前缀可让 `github-releases` 返回的 tag 直接匹配。
- 没有可查询版本列表的工具不要硬配无效 datasource，手工维护或另行提供版本清单。
- `ent` / `fyne` / `gio` / `mygo` / `nsgo` / `viva` / `wails` / `wails3` 均支持 `go-version-file` 入参，用 `go list -m` 从指定文件读取 CLI 所属模块版本；CLI 与项目依赖同模块时（典型是 `ent`、`gio`、`wails`、`wails3`）可直接与 go.mod 同步，读不到时打印 `::warning::` 并回退 `version` 输入（`fyne` 的 CLI 在 `fyne.io/tools`，与应用的 `fyne.io/fyne/v2` 不同模块；`nsgo` 通常不在项目依赖中）。
