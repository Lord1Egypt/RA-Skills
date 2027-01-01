# 妙笔公开检查接口 / Miaob public check API

## 请求 / Request

`POST https://miaob.net/api/check` · `Content-Type: application/json` · UTF-8

仅限用户明确授权发送的原文。服务器会接收并处理该文本；不保证不留存。脚本只发下述四个业务字段，无身份、密钥或 Cookie，不访问付费接口。一次请求，20 秒网络超时，不跟随重定向、不重试。

Send only the exact text explicitly authorized by the user. The server receives and processes it; retention is not guaranteed either way. The client sends only the four payload fields below, with no identity, credentials or cookies. It makes one request with a 20-second network timeout, no redirects, retries or paid calls.

```json
{
  "text": "我们要再接再厉。",
  "lang": "zh",
  "strictness": "standard",
  "only": ["errors", "idioms", "phrases"]
}
```

| `--mode` | `only` | 用途 / Purpose |
| --- | --- | --- |
| `check` (default) | `["errors"]` | 规则校对候选 / rule-based proofreading candidates |
| `idioms` | `["idioms"]` | 成语 / idioms |
| `phrases` | `["phrases"]` | 名句和歇后语 / quotations and xiehouyu |
| `all` | `["errors", "idioms", "phrases"]` | 以上三项 / all three above |

- `strictness`: `basic` / `standard` (default) / `strict`。仅影响规则检查；只有 `only` 显式包含 `errors` 才请求规则检查。 / Controls rule checking. Include `errors` explicitly to request it.
- `text`: 1–20,000 个 UTF-16 码元。脚本拒绝纯空白、非法 UTF-8 和超长输入，保留首尾空格与原始换行。 / 1–20,000 UTF-16 code units. The script rejects whitespace-only, invalid UTF-8 and oversized input. It preserves leading and trailing spaces and original line endings.

## 响应 / Response

下表说明当前文本协议。实际字段及内容以线上接口响应为准，不自行补写空缺值。 / This describes the current text protocol. Use the actual live response as the source of truth; never invent missing values.

| 字段 / Field | 含义 / Meaning |
| --- | --- |
| `errors[]` | 规则候选 / Rule candidates: `type`, `original`, `message`, optional `suggestion`, `start`, `end`. |
| `idioms[]` | 成语 / Idiom: `idiom`, `start`, `end`; dictionary details may include `pinyin` (拼音), `explanation` (释义), `derivation` (出处), `example` (例句). |
| `phrases[]` | `text`, `start`, `end`；`type: "quote"` 可有出处 `from`，`type: "xiehouyu"` 可有答案 `answer`。 / Quotes may have a source; two-part sayings may have a punchline. |
| `stats` | 数量统计 / Counts: `total` (规则候选数 / rule candidates), `typo`, `grammar`, `punctuation`, `sensitive`, `idioms`, `phrases`. |
| `processedAt` | 服务端处理时间 / Server processing timestamp (ISO 8601). |
| `expressions`, `quota` | 此接口当前分别返回 `[]`、`null`，不代表调用了付费分析。 / Currently `[]` and `null`; this endpoint does not run paid analysis. |

`start` 从 0 开始，`end` 不含末端，均相对于**实际发送的完整原文**，单位是 UTF-16 码元，不是 UTF-8 字节或 Python 字符下标。例如 `😀再接再厉` 内的成语范围是 `[2, 6)`。先核对命中位置、原文和上下文，再决定是否建议修改；候选不等于已确认错误。未请求的类别也可能返回空数组。

`[start, end)` is zero-based and end-exclusive, measured in UTF-16 code units in the **exact submitted text**, not UTF-8 bytes or Python string indices. A supplementary character such as `😀` uses two units, so `再接再厉` in `😀再接再厉` spans `[2, 6)`. Verify each span and candidate in context; matches are not confirmed errors. Unrequested categories may also return empty arrays.

```python
# Python: extract a reported span without changing the source text.
encoded = text.encode("utf-16-le")
excerpt = encoded[2 * start:2 * end].decode("utf-16-le")
```

## 退出状态 / Exit status

- `0`：检查成功，标准输出为服务端原始 JSON；`--help` 只显示帮助。 / A successful check writes the original JSON response to stdout; `--help` prints help only.
- `2`：参数错误、未传 `--allow-network` 或输入无效，不联网。 / Invalid arguments, missing network permission or invalid input; no request is sent.
- `1`：网络、HTTP、JSON 或响应结构错误。查看标准错误，不把失败当成“零错误”。 / Network, HTTP, JSON or response schema failure. Read stderr; failure does not mean zero findings.
