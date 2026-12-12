# 版本跳过示例

`skip_versions` 是逗号分隔的正则列表，版本命中任一则跳过公告：正常退出不报错，公告 Issue 与评论都不会创建，其余版本不受影响。

## 跳过 nightly

nightly 每天一个 tag，不发布公告，避免 Issue 列表被刷成日报：

```yaml
- name: 发布发版公告
  image: docker.cnb.cool/dtapp/plugins/release-announce:latest
  settings:
    version: ${INTERIOR_VERSION}
    body_file: announcement_body.md
    skip_versions: nightly
```

正则是子串匹配，不锚定首尾：`nightly` 即可命中 `v20261205000000-nightly.v1.2.0` 这类时间戳 nightly 版本。

## 组合多个跳过规则

逗号分隔多个正则，命中任意一条即跳过：

```yaml
    skip_versions: nightly,-beta\.
```

上面的配置会跳过 nightly 版本和所有 beta 预发布版本，正式版与 rc 版照常发布公告。

## 配合渠道判断

有版本门禁输出 `INTERIOR_CHANNEL` 时，也可以用步骤级 `if` 按渠道跳过，效果等价且不依赖正则：

```yaml
- name: 发布发版公告
  if: '[ "${INTERIOR_CHANNEL}" != "nightly" ]'
  image: docker.cnb.cool/dtapp/plugins/release-announce:latest
  settings:
    version: ${INTERIOR_VERSION}
    body_file: announcement_body.md
```

两种方式的取舍：

- `skip_versions`：配置自包含，不依赖上游输出；适合只有版本号可用的场景。
- `if` + 渠道变量：语义直白，适合流水线里已有 `release-version` 渠道输出的场景。

## 判定时机

- 跳过判定发生在公告 Issue 创建之前：命中版本不会产生任何 Issue 或评论。
- 跳过时正常退出（退出码 0），不会让流水线失败；日志会说明命中了哪条规则。
