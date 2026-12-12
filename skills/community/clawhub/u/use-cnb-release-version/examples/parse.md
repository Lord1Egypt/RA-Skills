# parse 模式示例

解析版本号：归一化、识别预发布渠道、输出打包版本；`version` 为空时按 `default_nightly` 生成时间戳版本号或推导 nightly。普通版本解析不需要 Git 仓库。

## 解析正式版 / 预发布版本

```yaml
- name: 解析版本号
  image: docker.cnb.cool/dtapp/plugins/release-version:latest
  settings:
    mode: parse
    version: v1.2.3
    fetch_tags: false
  exports:
    tag: INTERIOR_VERSION
    prerelease: INTERIOR_PRERELEASE
    version_base: INTERIOR_VERSION_BASE
    version_pkg: INTERIOR_VERSION_PKG
```

输出 `tag` 为 `v1.2.3`；`version` 输入 `1.2.3`（不带 `v`）时输出 `tag` 同样为 `v1.2.3`。

## 空版本自动生成时间戳版本号

```yaml
- name: 解析版本号
  image: docker.cnb.cool/dtapp/plugins/release-version:latest
  settings:
    mode: parse
    version: ${version}
    fetch_tags: false
  exports:
    tag: INTERIOR_VERSION
```

`version` 为空时（`default_nightly: false` 默认）按本地时区生成 `vYYYYMMDDHHmmss`，例如 `v20260407144938`。

## 推导 nightly

```yaml
- name: 解析 nightly
  image: docker.cnb.cool/dtapp/plugins/release-version:latest
  settings:
    mode: parse
    version: nightly
    fetch_tags: true
    nightly_fallback: error
  exports:
    tag: NIGHTLY_TAG
    nightly_base: NIGHTLY_BASE
```

- 基版本取数值最大的严格正式版 Tag，补丁号加一后拼接日期；仓库最近正式版为 `v1.2.9` 时输出 `v1.2.10-nightly.20261127`。
- `nightly_base_version: 1.2.9` 可显式固定基版本，设置后不再读取 Git Tag。
- `nightly_fallback: error` 表示没有严格正式版 Tag 时拒绝推导，避免生成错误版本。

## 输出

| 输出           | 说明                                                          |
|----------------|---------------------------------------------------------------|
| `tag`          | 归一化后的 Git Tag / Release 版本号                           |
| `version`      | 去掉 `v` / `V` 前缀的版本号                                   |
| `prerelease`   | `true` / `false`                                              |
| `version_type` | `正式版` / `预发布`                                           |
| `channel`      | `stable` / `rc` / `beta` / `alpha` / `nightly`                |
| `version_base` | 三段数字打包基版本                                            |
| `version_pkg`  | 将 `-` 替换为 `~` 的打包版本                                  |
| `pre_note`     | 人类可读的版本摘要，与日志中的摘要一致                        |
| `commit`       | 上游 `commit` 输入；只接受 40 位小写十六进制 SHA，否则为 `""` |
| `head_commit` / `commit_full` / `commit_short` | 尽力输出：工作区可读取 Git HEAD 时才有        |
| `nightly_base` | 仅自动推导 nightly 时输出，表示加一后的基版本                 |

## 注意事项

- `default_nightly` 只影响空版本；版本号非空时原样解析。
- 后续校验请使用 `parse` 输出的具体 Tag，不要把裸 `nightly` 传给 validate。
