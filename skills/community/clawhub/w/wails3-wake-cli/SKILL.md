---

name: wails3-wake-cli

slug: wails3-wake-cli

displayName: Wails3 Wake CLI

version: '1.0.1'

summary: 面向 Wails v3 项目，读写 wails.yaml 与 Go 源文件变量的命令行工具说明：get / set / format / check / govar 用法、官方 schema 校验与 modeline、.yamlfmt 配置、key 路径语法、构建打包、安装卸载与排障。

license: MIT

description: "面向 Wails v3 项目，说明 wails3-wake-cli 如何按 key 读取与动态写入 wails.yaml（保留注释与顺序）、用内置官方 schema 离线校验、新建与格式化时补 schema modeline、用 govar 读写 .go 源文件里顶层 var / const 的字面量、key 路径语法、本地构建与 goreleaser 打包、脚本安装卸载，以及常见报错的排查。"

display_name: "Wails3 Wake CLI"

display_name_en: "Wails3 Wake CLI"

description_zh: "Wails v3 的 wails.yaml 与 Go 源文件变量命令行工具说明：get/set 保留注释与顺序，check 用内置官方 schema 离线校验并在新建/格式化时补 modeline，govar 按变量名读写 .go 顶层 var / const，含 goreleaser 打包、install.sh 安装与常见报错排查。"

description_en: "Docs for the Wails v3 wails.yaml and Go source variable CLI: get/set preserve comments and ordering, check validates offline against the embedded official schema and adds the modeline on create/format, govar reads and writes top-level .go variable literals; covers packaging, install scripts and troubleshooting."

allowed-tools: Read, Grep, Glob, Bash, Edit, Write

---

# wails3-wake-cli

`wails3-wake-cli` 是 Wails v3 `wails.yaml` 的命令行读写工具：`get` 按 key 读取、`set` 原地写入，读写都基于 YAML 节点树，保留注释、顺序与缩进；另有独立的 `govar` 命令组读写 `.go` 源文件里顶层 `var` / `const` 的字面量。本仓库即该工具的源码（模块 `cnb.cool/dtapp/wails3-wake`）。

## 命令与参数

```bash
wails3-wake-cli get                                     # 整份文件，注释与顺序原样
wails3-wake-cli get build.output                        # 单个值
wails3-wake-cli get 'targets["linux/arm64"].run.args'   # 方括号 key

wails3-wake-cli set build.output bin                    # key value（仅限单组）
wails3-wake-cli set build.output=bin                    # key=value
wails3-wake-cli set build.output=bin app.version=1.2.3  # 一次多组
wails3-wake-cli set app.version=1 --string              # 强制按字符串写入
wails3-wake-cli set 'build.ldflags=-X main.Version=1' --append        # 追加到数组字段
wails3-wake-cli set 'build.ldflags=-X main.Version=1' --append --unique # 追加并去重
wails3-wake-cli set build.output=bin --create           # 文件不存在时在当前目录新建（自动补 modeline）
wails3-wake-cli set build.output=bin --check            # 写盘前按官方 schema 校验

wails3-wake-cli format                                  # 规范化缩进与空行，不改任何值（缺 modeline 时补上）
wails3-wake-cli check                                   # 按官方 schema 离线校验
wails3-wake-cli check -c path/to/wails.yaml

wails3-wake-cli govar get internal/buildinfo/buildinfo.go Version        # 读 Go 变量
wails3-wake-cli govar set internal/buildinfo/buildinfo.go Version=v1.2.3 # 写 Go 变量
wails3-wake-cli govar set internal/buildinfo/buildinfo.go Version v1.2.3 # key value 简写
wails3-wake-cli var get internal/buildinfo/buildinfo.go CnbToken          # 别名 var

wails3-wake-cli upgrade --check                         # 只看是否有新版
wails3-wake-cli upgrade                                 # 下载、校验、替换自身
wails3-wake-cli upgrade --force                         # 已是最新也重装
```

- 全局参数只有 `-c, --config`（指定 `wails.yaml` 路径）与 `--version`；`govar` 的文件是位置参数，**不吃 `-c`**。
- `set` 的 `--string` / `--append` / `--unique` / `--create` / `--check` 是命令级参数；`upgrade` 的 `--check` / `--force` 同理。
- `upgrade` 的别名是 `self-upgrade`，`govar` 的别名是 `var`。

## key 路径语法

| 写法                              | 含义                                        |
|-----------------------------------|---------------------------------------------|
| `a.b.c`                           | 逐级取映射                                  |
| `targets["linux/arm64"]`          | 方括号内是完整映射 key，可含 `/`、`.`、空格 |
| `targets["linux/arm64"].run.args` | `]` 之后可用 `.` 或 `[` 继续下钻            |
| `packages["deb"].name`            | 同上                                        |

方括号内支持 `"` 与 `'`，可用 `\"`、`\\` 转义。key 含 `.`、`/`、空格或大写时优先用方括号，避免被当成路径分隔。

## 行为语义

- 配置查找：不带 `-c` 时从当前目录逐级向上找 `wails.yaml`，遇到含 `go.mod` 的目录停止；`get` 找不到文件即报错，`set` 需显式 `--create` 才新建。
- `get` 单 key 输出该值的 YAML 表示并带结尾换行，可直接 `$(...)` 取用；不带 key 输出整份文件（按 `.yamlfmt` 格式化后）。
- `set` 的值默认交给 YAML 解析：`true`、`3`、`[a, b]`、`{a: b}` 会写成对应类型；要原样保留文本（如 `1.0`、前导 0、含冒号的值）加 `--string`。
- `--append` 把值累加到数组字段而不是覆盖：值是标量就追加一个元素，值是数组就并入其元素；目标 key 不存在时新建数组。`--unique` 只能配合 `--append`，跳过已存在的相同元素（按解码后的值比较，忽略引号风格）。**累加前会按内置 schema 校验 key**：字段必须是数组（如 `build.ldflags`、`run.args`、`targets["linux/arm64"].ldflags`），拼错 key 或非数组字段直接报错、不写盘；`--create` 新建文件时同样生效。`--string` 与 `--append` 可组合，把形如 `1.0` 的文本原样追加为字符串元素。
- 嵌套路径的中间映射不存在时自动创建；覆盖已有值时继承原节点的注释。
- 保存是原子的：先写同目录临时文件再 `rename`，并沿用原文件权限。
- 格式化能力来自 `github.com/google/yamlfmt` 的 basic formatter（`internal/yamlformat`）：从目标文件所在目录向上找 `.yamlfmt`（`.yamlfmt` / `yamlfmt.yml` / `yamlfmt.yaml` / `.yamlfmt.yaml` / `.yamlfmt.yml`），找不到时用内置默认：

  ```yaml
  formatter:
    type: basic
    indent: 2
    max_line_length: 120
    force_quote_style: single
    retain_line_breaks: true
    retain_line_breaks_single: true
  ```

  找到配置文件时按 key 覆盖默认值；`type` 只支持 `basic`，其他值直接报错。basic formatter 的选项（`indent`、`array_indent`、`indentless_arrays`、`max_line_length`、`force_quote_style`、`force_array_style`、`retain_line_breaks*`、`include_document_start`、`eof_newline`、`pad_line_comments` 等）都可写进 `.yamlfmt`。
- `set` 保存时会用同一份配置格式化，但它基于节点整份重编码，原有空行不会保留；`format` 直接格式化原始字节，空行、多文档、锚点与注释都保留，只规范化缩进/引号/行宽，重复执行结果不变。
- `set --create` 新建文件、`format` 处理缺少 modeline 的文件时，会在首行补 `# yaml-language-server: $schema=https://v3.wails.io/schemas/wails.v3.json`；已有任意 `yaml-language-server` modeline 时不做改动。

## schema 校验（check）

`check` 内置 Wails v3 官方 JSON Schema（`internal/wailschema/wails.v3.json`，来自 `https://v3.wails.io/schemas/wails.v3.json`，由 Wails v3.1.0 的 `scripts/generate-manifest-json-schema.go` 生成），**完全离线**，不要求安装或启用 Wake，也不需要 `WAILS_EXP_USE_WAKE=1`。

```bash
wails3-wake-cli check                                   # 校验向上找到的 wails.yaml
wails3-wake-cli check -c path/to/wails.yaml
wails3-wake-cli set build.output=bin --check            # 写前校验，失败不写盘
```

- 通过时打印 `<path> 校验通过`，退出码 0；失败逐条列出 JSON 指针位置，退出码 1。
- 检查范围：键名（schema 为 `additionalProperties: false`，`build.outpt` 会报 `additional properties 'outpt' not allowed`）、字段类型、必填项（`version` 必须为整数 3，`project` 要求 `name`/`product_name`/`identifier`）。
- 只支持单份文档：含多份 `---` 的 `wails.yaml` 直接报 `包含 N 份文档，schema 校验只支持单份`。
- 只认 Wake 清单：Wails v2 风格的顶层 `info:` 会被拒（`missing property 'project'`、`additional properties 'info' not allowed`）。这类旧文件仍可用 `get` / `set` / `format`，但 `--append` 的 key 校验基于 Wake schema，旧的 `info:` 结构下字段无法识别。
- `set --append` 的 key 检查走同一份内置 schema 的字段查询（`wailschema.IsArrayField`），按 `properties` 与 `additionalProperties` 逐级下钻，不依赖文件当前内容，也不要求加 `--check`。
- 实现要点：官方 schema 的 `pattern` 用了 ECMAScript 负向先行断言（`^(?!default$)...`），Go 标准库 `regexp` 不支持，因此通过 jsonschema v6 的 `UseRegexpEngine` 换成 `regexp2` 的 ECMAScript 模式；内置 schema 固定为 v3.1.0 版本，官方字段变动后需替换 `internal/wailschema/wails.v3.json`。

## Go 源文件变量（govar）

`govar` 与 `get`/`set` 完全独立，不读 `wails.yaml`，也不受 `-c` 影响；文件、变量名都用位置参数。

```bash
wails3-wake-cli govar get internal/buildinfo/buildinfo.go Version
wails3-wake-cli govar set internal/buildinfo/buildinfo.go Version=v1.2.3
wails3-wake-cli govar set internal/buildinfo/buildinfo.go Version=v1.2.3 CnbToken=abc123
```

- 只认**顶层** `var` / `var ( ... )` 与 `const` / `const ( ... )` 声明，含 `var a, b = 1, 2` 多值、`var Version string = "dev"` 带类型、`var Raw = `dev` ` 反引号原始字符串；函数内局部变量不认。
- 初始值必须是字面量（字符串、整数、浮点）；`= os.Getenv(...)` 这类表达式直接报错。
- 值按原字面量类型写回：字符串自动加引号（原写法是反引号则保持反引号），整数/浮点要求能解析；`--string` 不适用。
- 只替换字面量本身，注释、缩进、其他声明原样保留；`Save` 走临时文件 + `rename`，沿用原权限，写回前重新解析校验 Go 语法。
- `get` 输出裸值（字符串去引号、数字为原文）带结尾换行，可直接 `$(...)`。
- 一次多组赋值只写一次盘；任一变量失败则整个文件不改动。

## 已知限制

- 序列元素不可寻址：`run.args.0`、`run.args[0]` 都不支持，要改列表只能整体重写 `run.args`。
- `get <key>` 经 viper 取值，浮点标量会丢原始写法（`ratio: 1.0` 输出 `1`）；需要原样文本时用不带 key 的 `get`。
- `set` 基于节点重编码，不保留空行；多文档 YAML 用 `set` 只会保留第一份，多文档只应使用 `format` 或 `get`。
- `govar` 只处理单个文件里的字面量；跨文件同名变量、`true`/`false` 布尔字面量、`iota` 这类非字面量初始值都不支持。
- `check` 只接受 Wake（YAML 构建）清单与单份文档；Wails v2 风格的 `info:` 顶层与多文档都会直接报错，内置 schema 固定为 Wails v3.1.0。
- `upgrade` 只存在于带 `upgradable` 构建标签的产物中，见下节。

## 构建与打包

```bash
make goreleaser-snapshot              # 快照构建到 dist/（无需 tag）
make goreleaser-release               # 按 tag 构建（CI 传 GORELEASER_CURRENT_TAG）
make goreleaser-check                 # 校验 .goreleaser.yaml
```

- 入口是 `cmd/wails3-wake-cli`，二进制名 `wails3-wake-cli`；归档名来自 Makefile 注入的 `GORELEASER_RAW_VERSION`，Linux 为 `.tar.gz`，darwin/windows 为 `.zip`，另出 `SHA256SUMS`。
- `.goreleaser.yaml` 的三个 build 固定带 `tags: [upgradable]`；升级实现（`internal/upgrade/upgrade.go`）只在带该标签时编译，不带标签时由 `internal/upgrade/disabled.go` 提供同名 API 并直接返回禁用错误，所以 `go install` / 本地 `go build` 得到的二进制即使被注入 token 也不会发请求。
- token 由 ldflags 注入 `internal/buildinfo.CnbToken`：`CNB_TOKEN=xxx make goreleaser-release`。
- 测试与静态检查要带标签，否则 `internal/upgrade` 的用例整个被跳过：`go test -tags upgradable ./...`、`golangci-lint run --build-tags upgradable ./...`。`make check-go` 的 `LINT_TAGS` 已包含 `upgradable`。

## 安装与卸载

- 远程安装：`curl -fsSL https://cnb.cool/dtapp/wails3-wake/-/git/raw/main/scripts/install.sh | sudo sh`，可加 `--version` / `--dir` / `--base-url`，或设 `WAILS3_WAKE_VERSION`、`WAILS3_WAKE_INSTALL_DIR`、`WAILS3_WAKE_BASE_URL`。
- Windows：`irm .../scripts/install.ps1 | iex`，装到 `%LOCALAPPDATA%\Programs\wails3-wake-cli` 并写入用户 PATH。
- 卸载：`scripts/uninstall.sh` / `scripts/uninstall.ps1`，同样支持 `--dir` 与环境变量。
- 源码安装：`go install cnb.cool/dtapp/wails3-wake/cmd/wails3-wake-cli@latest`，但没有 `upgrade` 能力。

## 常见报错

| 报错                                                | 含义与处理                                              |
|-----------------------------------------------------|---------------------------------------------------------|
| `upgrade 不可用：该构建未启用 upgradable 构建标签`  | 该二进制不是官方 Release 产物，换 install.sh 安装包     |
| `upgrade 不可用：当前构建未注入 CnbToken`           | 构建时没传 `CNB_TOKEN`，或用了非发布构建                |
| `CnbToken 无效或无权限`                             | token 错误或无权访问该仓库                              |
| `仓库暂无 Release`                                  | 仓库还没有发布过 Release                                |
| `key ... 输出为空`                                  | 该 key 不存在                                           |
| `... 里没找到顶层变量或常量 X`                      | `govar` 的变量名写错，或该变量不在顶层 `var`/`const` 里 |
| `X 的初始值不是字面量…`                             | 初始值是表达式/函数调用，`govar` 不会改，需手工处理     |
| `X 是整数变量，… 不是合法整数`                      | `govar set` 的值类型与变量原有类型不匹配                |
| `additional properties 'x' not allowed`             | 键名拼错或不是 Wake 字段，用 `check` 定位具体路径       |
| `missing property 'project'` / `'info' not allowed` | 该文件是 Wails v2 风格清单，`check` 只支持 Wake 清单    |
| `包含 N 份文档，schema 校验只支持单份`              | 删掉多余的 `---` 文档，`check` 只校验单份配置           |
