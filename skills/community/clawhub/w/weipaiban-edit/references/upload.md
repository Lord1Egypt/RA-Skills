# 图片上传

只在用户图片或点名生图的成品需要入库时阅读。素材库里的图不要上传，见 [assets.md](assets.md)。

脚本：`$SKILL_DIR/scripts/upload_images.py`。`SKILL_DIR` 与鉴权见本技能 SKILL.md。

用户点名了生图技能时，只读取那个技能并按其流程出图，再上传。未点名时不查找、不调用其它生图技能。

## 命令

```bash
python3 "$SKILL_DIR/scripts/upload_images.py" \
  --file "{taskDir}/images/{name}.png" \
  --out "{taskDir}/upload-result.json"
```

- `--file`、`--url`、`--dir` 都可重复，至少提供一项。
- 本地文件必须存在。`--dir` 默认只扫一层；用户明确要求递归时才加 `--recursive`。目录只收 `.png` `.jpg` `.jpeg` `.webp` `.gif` `.svg`。
- `--url` 只接受 `http://` 或 `https://`，拒绝 `data:`。
- `--dry-run` 只列出计划，不发请求。
- 脚本串行请求，超时 30 秒。429 自动重试一次。401、402、403 停止后续条目。
- 服务端按文件内容 SHA1 去重。相同图片再次上传返回已有记录，重试安全。

不要手写上传请求。临时链不能写进 `changes.json`，也不能当作 `--url` 交给这个脚本。上传成功后，若 `src` 在 `svg-cdn.creatby.com`，再按 [oss-process.md](oss-process.md) 得到最终地址。

## 结果

退出码：`0` 全部成功；`1` 部分失败；`2` 参数错误或缺少密钥。

成功条目含 `source`、`mode`、`status`（`uploaded`）、`src`、`id`、`width`、`height`。补丁只用其中的 `src`。

## 失败时暂停

有失败就停，等用户选择后再继续：

- 「重试」：对 `status=failed` 的条目再跑脚本。
- 「重试 N」：只重试第 N 项。
- 「继续」：已成功的保留，失败的那张不写入补丁，作品里仍是原图。

不要因此改去重新生图，除非用户改口。

## 接口

| 用途 | 方法与路径 | 请求 |
| --- | --- | --- |
| 本地文件 | `POST /api/v1/assets/upload` | `multipart/form-data`，字段名 `file` |
| 远程 URL | `POST /api/v1/assets/fetch` | JSON `{"url":"https://..."}` |

成功响应必须有 `data.src`。新图片为 HTTP 201，重复内容为 HTTP 200。响应含 `error`，或缺少 `data.src`，都视为失败。

| 状态码 | 含义 | 处理 |
| --- | --- | --- |
| 400 | 请求非法 | 检查文件或 URL 是否为可识别图片 |
| 401 | 密钥缺失、无效或过期 | 请用户到 <https://weipaiban.cn/settings/api-keys> 更新 `WEIPAIBAN_API_KEY` |
| 402 | 素材容量已满 | 清理素材或升级套餐 |
| 403 | 未订阅且不是 developer | 与其它 `/api/v1` 相同 |
| 413 | 文件过大 | 压缩或缩小后重试 |
| 415 | 不支持的媒体类型 | 换成 png、jpg、jpeg、webp、gif 或 svg |
| 429 | 限流 | 等待后重试 |
| 502 | 上游抓取失败 | 换可访问的 URL，或先下载再走 `--file` |
