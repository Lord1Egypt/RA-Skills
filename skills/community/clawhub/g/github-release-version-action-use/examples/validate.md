# validate 模式示例

`mode: validate`：校验具体版本号与 Git Tag，检查重复 Tag 和正式版新旧关系。必须接收 `parse` 输出的具体 Tag，不能直接传裸 `nightly`。

## 校验正式版

```yaml
- name: 校验版本号与 Tag
  id: validate
  uses: dtapps/release-version-action@main
  with:
    mode: validate
    version: ${{ steps.resolve.outputs.tag }}
    fetch_tags: true
```

- 同名正式版、`rc`、`beta`、`alpha` Tag 已存在时失败。
- 正式版按 major / minor / patch 数值比较，比最近正式版旧时失败。
- 预发布版本跳过新旧比较。

## 校验 nightly（同日重跑）

```yaml
- name: 校验 nightly
  id: validate
  uses: dtapps/release-version-action@main
  with:
    mode: validate
    version: ${{ steps.resolve.outputs.tag }}
    fetch_tags: true
    allow_existing_nightly: true
```

`allow_existing_nightly: true` 只允许同名 nightly Tag 已存在的场景通过；其他渠道重复 Tag 一律失败。

## 离线校验

```yaml
- name: 离线校验
  id: validate
  uses: dtapps/release-version-action@main
  with:
    mode: validate
    version: v1.2.4
    fetch_tags: false
```

不拉取远端 Tag，只比较本地 Tag。本地 Tag 不完整时校验结果可能不完整，生产流程建议保持 `fetch_tags: true`。

## 校验通过后的输出

```yaml
- name: 使用校验结果
  run: |
    echo "tag: ${{ steps.validate.outputs.tag }}"
    echo "tag_exists: ${{ steps.validate.outputs.tag_exists }}"
    echo "latest_stable: ${{ steps.validate.outputs.latest_stable }}"
```

输出包括 `validated`、`tag`、`prerelease`、`tag_exists`、`latest_stable`、`tag_commit`、`head_commit`。
