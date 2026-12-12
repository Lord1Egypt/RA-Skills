# parse 模式示例

`mode: parse`：归一化版本号、识别预发布渠道、推导 nightly。`version` 为空时按 `default_nightly` 生成时间戳或 nightly。

## 解析并校验正式版

```yaml
- uses: actions/checkout@v4
  with:
    fetch-depth: 0

- name: 解析版本号
  id: resolve
  uses: dtapps/release-version-action@main
  with:
    mode: parse
    version: '1.2.3'
    fetch_tags: false

- name: 校验版本号与 Tag
  id: validate
  uses: dtapps/release-version-action@main
  with:
    mode: validate
    version: ${{ steps.resolve.outputs.tag }}
    fetch_tags: true
```

输入 `1.2.3` 自动补前缀，`tag` 输出 `v1.2.3`；校验步骤必须使用解析输出的 `tag`。

## 空版本自动生成时间戳

```yaml
- name: 解析版本号
  id: resolve
  uses: dtapps/release-version-action@main
  with:
    mode: parse
    version: ${{ inputs.version }}
    fetch_tags: false
```

本地时间为 `2026-04-07 14:49:38` 时，`tag` 为 `v20260407144938`。设置 `default_nightly: true` 可改为推导 nightly。

## 显式 nightly

```yaml
- name: 解析 nightly
  id: resolve
  uses: dtapps/release-version-action@main
  with:
    mode: parse
    version: nightly
    fetch_tags: true
    nightly_fallback: error

- name: 校验 nightly
  id: validate
  uses: dtapps/release-version-action@main
  with:
    mode: validate
    version: ${{ steps.resolve.outputs.tag }}
    fetch_tags: true
    allow_existing_nightly: true
```

仓库最近正式版是 `v1.2.9` 时，`tag` 输出 `v1.2.10-nightly.YYYYMMDD`。`allow_existing_nightly: true` 仅用于同日重跑并覆盖同名 nightly Tag 的场景。

## 固定 nightly 基版本和日期

```yaml
- name: 解析固定 nightly
  id: resolve
  uses: dtapps/release-version-action@main
  with:
    mode: parse
    version: nightly
    nightly_base_version: '1.2.9'
    nightly_date: '20261128'
    fetch_tags: false
```

输出 `v1.2.10-nightly.20261128`，`nightly_base` 为 `1.2.10`。设置 `nightly_base_version` 后不再读取 Git Tag。
