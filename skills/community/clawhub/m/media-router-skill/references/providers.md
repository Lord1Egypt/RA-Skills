# 各平台接入参数对照

配置写在 `config/models.yaml`。本文件是**查表用**的：接某个平台时，照抄对应的 `provider` 段落。

> 不想手写 YAML 的话，运行 `media_router.py web` 打开网页配置界面：所有平台的中文说明、
> 默认接口地址、密钥获取入口、只读校验端点都已经内置在 `scripts/mrouter/catalog.py` 里，
> 页面直接调它们。本文件仍然适合需要精确控制参数（`params`、`options`、自定义 JSON 路径）的场景。

## provider 取值总表

| `provider` | 平台 / 协议 | 图片 | 视频 | 需要密钥 |
|---|---|---|---|---|
| `native` | 内置工具（ImageGen / VideoGen 等） | ✓ | ✓ | 否 |
| `openai` | OpenAI 及任何兼容 `/v1/images/*`、异步 `/videos/generations` 的网关 | ✓ | ✓ | 是 |
| `dashscope` | 阿里云百炼 · 通义万相 | ✓ | ✓ | 是 |
| `volcengine` | 火山方舟 · 即梦 / Seedance | ✓ | ✓ | 是 |
| `kling` | 可灵（快手） | ✓ | ✓ | 是（AK + SK） |
| `replicate` | Replicate | ✓ | ✓ | 是 |
| `fal` | fal.ai | ✓ | ✓ | 是 |
| `generic_http` | 任意 REST 接口，配置驱动 | ✓ | ✓ | 可配 |

别名（写哪个都行）：`openai_image`≡`openai`、`aliyun`/`bailian`≡`dashscope`、
`ark`/`doubao`≡`volcengine`、`keling`≡`kling`、`falai`≡`fal`、`generic`/`http`≡`generic_http`。

查看当前版本实际支持的列表：`python3 scripts/media_router.py providers`

---

## native — 内置工具通道

不调任何 HTTP。返回一条"请你去调 ImageGen / VideoGen"的指令（`status: delegate`，退出码 3），
由 agent 用它自己环境里的内置能力完成。

适合当兜底：priority 填一个**很大**的数（出厂 1000000，数值越小越优先），保证它总排在真模型后面、
没配 Key 时任务也不会彻底断掉。配置页面把它识别为「内置」条目，只允许隐藏，不允许编辑/删除 ——
手改 `models.yaml` 把 priority 改小没有意义，实际生成时调度器仍会把它排到最后。

```yaml
- id: builtin-imagen
  provider: native
  priority: 1000000   # 数值大 = 最后才轮到
  weight: 100
  enabled: true
  supports: [text2img, img2img]
```

不需要 `model` / `api_key_env` / `endpoint`。

---

## openai — OpenAI 及兼容网关

图像走 `/v1/images/generations`（文生图）与 `/v1/images/edits`（图生图，multipart 上传）。
只要网关兼容这两个端点，改 `endpoint` 就能复用 —— SiliconFlow、Together、各类自建网关都算。

视频走**异步任务**：`POST /videos/generations` 拿到任务 id，再轮询
`GET /async-result/{id}`，从 `video_result[].url` 取产物。智谱（CogVideoX）就是这套协议，
照抄它的网关同样适用。

| 字段 | 说明 |
|---|---|
| `api_key_env` | 密钥环境变量名 |
| `endpoint` | 图像默认 `https://api.openai.com/v1/images/generations`；图生图时自动把 `/generations` 换成 `/edits`。视频默认 `https://open.bigmodel.cn/api/paas/v4/videos/generations` |
| `params` | 透传字段。图像如 `size`、`quality`、`style`、`background`；视频如 `size`、`quality`、`with_audio`、`fps`、`duration`、`watermark`、`seed` |
| `options.task_base` | 只有视频用。查询地址默认从 `endpoint` 里切掉 `/videos/generations` 推出来；配了中转/网关又推不出来时，在这里显式写查询地址前缀 |

命令行 `--duration` / `--size` / `--param key=value` 对视频都生效，
优先级是 `--param` > 专用旗标 > `params`。`--param` 里适配器没显式处理的键也会
原样写进请求体（火山 Seedance 是按 `--key value` 拼进提示词），stderr 日志会列出透了哪些字段。
模型、接口地址、凭据和计费资源类字段是例外：它们会被直接拒绝，不能在生成时改换。

```yaml
# OpenAI 官方
- id: gpt-image
  provider: openai
  model: gpt-image-1
  priority: 1
  weight: 20
  supports: [text2img, img2img]
  api_key_env: OPENAI_API_KEY
  params:
    size: 1024x1024

# SiliconFlow（同一套协议，改 endpoint）
- id: siliconflow-kolors
  provider: openai
  model: Kwai-Kolors/Kolors
  priority: 2
  weight: 15
  supports: [text2img]
  api_key_env: SILICONFLOW_API_KEY
  endpoint: https://api.siliconflow.cn/v1/images/generations
  params:
    image_size: 1024x1024

# 智谱 CogVideoX（同一套 provider，走视频的异步协议）
- id: cogvideox-3
  provider: openai
  model: cogvideox-3
  priority: 3
  weight: 10
  supports: [text2video, img2video]
  api_key_env: ZHIPU_API_KEY
  endpoint: https://open.bigmodel.cn/api/paas/v4/videos/generations
  params:
    quality: speed        # quality 更清晰、speed 更便宜
```

**注意**：`gpt-image-1` 默认就返回 `b64_json` 且不接受 `response_format` 参数，
所以**不要**往 `params` 里加 `response_format`。`dall-e-3` 则需要显式写
`response_format: url`。脚本对两种返回形态都做了处理。

---

## dashscope — 阿里云百炼（通义万相）

异步任务：提交拿 `task_id`，再轮询 `/tasks/{id}`（前缀跟着你填的 `endpoint` 走，
见下面的 `options.task_base`）。正常等待状态会继续轮询；只读查询和下载默认有界重试，POST/PATCH 不自动重发。提交 5xx、超时或断连等无法确认受理时，停止后续生成并提示先查平台任务，避免重复计费。`--fail-fast` 还会禁用查询/下载重试与候选降级。

| 字段 | 说明 |
|---|---|
| `api_key_env` | 建议 `DASHSCOPE_API_KEY` |
| `endpoint` | 图片默认 `.../services/aigc/text2image/image-synthesis`；视频默认 `.../services/aigc/video-generation/video-synthesis` |
| `params` | 图片：`size`（如 `1024*1024`）、`style`、`prompt_extend`、`watermark`；视频：`size`、`resolution`、`prompt_extend`、`watermark`，外加单独处理的 `duration`（见下） |
| `options.task_base` | 任务**查询**地址的前缀，默认从 `endpoint` 自动推导（见下）；推不出来时才需要手填 |

如果 `endpoint` 指的是中转网关或自建代理，查询地址会**自动跟着走**：
脚本把提交地址里的 `/services/…` 切掉当作 base，再拼 `/tasks/{id}`。所以填
`https://你的网关/api/v1/services/aigc/video-generation/video-synthesis`，
轮询就会打到 `https://你的网关/api/v1/tasks/{id}` —— 不会偷偷直连官方域名。

万一你的网关地址里没有 `/services/` 这一段（推不出来），脚本会退回官方地址，并在日志里
提醒你显式指定：

```yaml
  options:
    task_base: https://你的网关/api/v1
```

时长优先级：`--param duration=N`（点名了字段）> `--duration N` > 模型条目里的 `params.duration`。
三处都不写就是"不指定"，请求里不带该字段，由平台用默认值（万相默认 5 秒）。

```yaml
- id: wanx-2.5
  provider: dashscope
  model: wanx2.5-t2i-turbo
  priority: 1
  weight: 30
  supports: [text2img]
  api_key_env: DASHSCOPE_API_KEY
  params:
    size: 1024*1024

- id: wanx-video
  provider: dashscope
  model: wanx2.1-t2v-turbo
  priority: 2
  weight: 40
  supports: [text2video, img2video]
  api_key_env: DASHSCOPE_API_KEY
  params:
    size: 1280*720
    duration: 5
```

注意万相的尺寸用 `*` 分隔（`1024*1024`），不是 `x`。

---

## volcengine — 火山方舟（即梦 / Seedance）

**图片走同步接口，视频走异步任务。**

| 字段 | 说明 |
|---|---|
| `api_key_env` | 建议 `ARK_API_KEY`（方舟的 API Key） |
| `endpoint` | 图片默认 `https://ark.cn-beijing.volces.com/api/v3/images/generations`；视频默认 `.../contents/generations/tasks` |
| `params` | 图片：`size`、`response_format`、`watermark`、`guidance_scale`、`seed`；视频：`ratio`、`duration` |

```yaml
- id: jimeng-seedream
  provider: volcengine
  model: doubao-seedream-3-0-t2i-250415
  priority: 1
  weight: 50
  supports: [text2img]
  api_key_env: ARK_API_KEY
  params:
    size: 1024x1024
    response_format: url
    watermark: false

- id: seedance
  provider: volcengine
  model: doubao-seedance-1-0-pro-250528
  priority: 1
  weight: 60
  supports: [text2video, img2video]
  api_key_env: ARK_API_KEY
  params:
    ratio: "16:9"
    duration: 5
```

视频的 `ratio` / `duration` 会被自动拼进提示词（` --ratio 16:9 --dur 5`），
你也可以用 `--aspect-ratio` / `--duration` 在命令行覆盖。

`model` 填的是方舟上的**模型 ID 或推理接入点 ID（ep-xxx）**，按你控制台里的实际值填。

---

## kling — 可灵

用 AK/SK 签 HS256 JWT 鉴权（脚本内纯标准库实现，不需要 PyJWT）。
图片与视频都是异步任务。

**需要两个值**，三种给法任选：

1. 一个环境变量里用冒号分隔：`KLING_KEYS="你的AK:你的SK"`（推荐，配置最简单）
2. 分开两个环境变量 + `options.access_key_env` / `options.secret_key_env`
3. `options.access_key` / `options.secret_key` 直接内联（不推荐）

```yaml
- id: kling-v2
  provider: kling
  model: kling-v2-master
  priority: 3
  weight: 100
  supports: [text2video, img2video]
  api_key_env: KLING_KEYS
  params:
    mode: std            # std | pro
    cfg_scale: 0.5
```

图片走 `.../v1/images/generations`，视频走 `.../v1/videos/text2video` 或
`.../v1/videos/image2video`（给了 `--image` 就自动走 image2video）。

---

## replicate — Replicate

两种提交方式，脚本按你有没有给 `version` 自动选：

- 给了 `options.version` → `POST /v1/predictions`，body 带 `version`
- 没给 → `POST /v1/models/{model}/predictions`，`model` 写 `owner/name`

```yaml
# 方式一：按 owner/name（推荐，不用查 version hash）
- id: flux-schnell
  provider: replicate
  model: black-forest-labs/flux-schnell
  priority: 2
  weight: 20
  supports: [text2img]
  api_key_env: REPLICATE_API_TOKEN
  params:
    aspect_ratio: "1:1"

# 方式二：锁定某个 version hash
- id: flux-dev-pinned
  provider: replicate
  model: black-forest-labs/flux-dev
  priority: 1
  weight: 40
  supports: [text2img]
  api_key_env: REPLICATE_API_TOKEN
  options:
    version: "你的-version-hash"
```

想精确控制模型入参，用 `options.inputs` 或命令行 `--param key=value`，
它们会合并进 `input` 对象。

### 入参合并顺序（replicate / fal 通用）

`input` 对象（fal 是请求体顶层）由这几处按**低 → 高**优先级合并而成：

```
params  <  options.inputs  <  --param key=value  <  req.extra.inputs
```

也就是说，命令行点名了哪个字段，就一定用命令行的值。
身份类字段（模型/版本/地址/计费资源/凭据）不适用这条：它们只能由配置决定，命令行传入会被拒绝。

### `--duration` / `--count` 落到哪个字段

Replicate 各家模型的时长字段名并不统一（`duration`、`num_frames`、`video_length` 都有），
所以默认按最常见的 `duration` 注入，并允许用两个 `options` 覆盖：

| 字段 | 默认 | 适用 | 说明 |
|---|---|---|---|
| `options.duration_field` | `duration` | 仅视频 | `--duration N` 写进哪个入参字段；填 `none`/`false` 关闭（会留日志，不会静默忽略） |
| `options.count_field` | `num_outputs` | 仅图片 | `--count N` 写进哪个入参字段；仅在 `N > 1` 时注入 |

**两个旗标都按 kind 收紧**：`--duration` 只注入视频请求、`--count` 只注入图片请求。
因为 `num_outputs` / `num_images` 本质是出图参数，塞进视频请求只会换来 422 ——
kind 不匹配时宁可不发，并留一行日志说明（不是静默忽略）。确有多产物需求时用
`--param <字段名>=N` 点名。

字段名对不上（比如 `wan-*` 用 `num_frames`）时，直接点名最稳：

```bash
--param num_frames=81        # 比 --duration 更具体，优先级更高
```

```yaml
# 字段名固定的模型可以一次性写进条目
- id: wan-i2v
  provider: replicate
  model: wan-video/wan-2.2-i2v-fast
  options:
    duration_field: num_frames
```

---

## fal — fal.ai

队列接口：提交 → 轮询 `status_url` → 取 `response_url`。鉴权头是 `Key <token>`（不是 Bearer）。

```yaml
- id: fal-flux
  provider: fal
  model: fal-ai/flux/schnell
  priority: 2
  weight: 30
  supports: [text2img]
  api_key_env: FAL_KEY
  params:
    image_size: square_hd
```

图生视频时把输入图放 `--image`，脚本会填到 `image_url` 字段。

入参合并顺序、`--duration` / `--count` 的字段映射与 replicate **完全一致**
（见上一节的"入参合并顺序"）。差别只在计数字段的默认名：fal 是 `num_images`
（replicate 是 `num_outputs`）。字段名不一致时同样用 `options.duration_field` /
`options.count_field` 覆盖，或用 `--param` 点名。

---

## generic_http — 任意 REST 接口（不用写代码）

最灵活的一个。只要能描述清"怎么提交"和"怎么查结果"，就能接上。

### 顶层开关

| 字段 | 默认 | 说明 |
|---|---|---|
| `options.auth.type` | `bearer` | `bearer` / `key` / `token` / `header` / `query` / `none` |
| `options.auth.header` | `X-API-Key` | `type: header` 时的头名 |
| `options.auth.query` | `key` | `type: query` 时的参数名 |
| `options.auth.type: none` | — | 公开接口，不需要密钥（此时 `api_key_env` 可省略） |
| `options.sync` | `false` | `true` = 提交响应里直接就是结果，跳过轮询 |
| `options.keyless` | `false` | 强制声明不需要密钥 |
| `options.allowed_params` | `[]` | 允许 `--param` 覆盖的运行参数名（只支持标量）；不声明就一律拒绝 |
| `options.model_fields` | `[]` | 模板里固定写死、但承载模型语义的字段路径，如 `input.engine` |

### `options.submit`

| 字段 | 说明 |
|---|---|
| `url` | 提交地址，只能用固定文本或 `{{model}}` 占位符；`{{prompt}}` 等运行变量会被拒绝 |
| `method` | 默认 `POST`；这是生成提交，即使指定 PUT/GET 也不会因错误自动重放 |
| `headers` | 额外请求头 |
| `params` | 额外查询参数 |
| `body` | 请求体模板（嵌套结构里的占位符也会被替换） |
| `task_id_path` | 从提交响应里取任务 id 的点号路径，如 `data.task_id` |

### `options.poll`

| 字段 | 说明 |
|---|---|
| `url` | 查询地址，通常含 `{{task_id}}` |
| `method` | 默认 `GET` |
| `interval` | 轮询间隔秒数，默认取全局 `defaults.poll_interval_seconds` |
| `headers` / `params` | 额外请求头 / 查询参数 |
| `status_path` | 状态字段的点号路径，如 `data.status` |
| `success` | 视为成功的状态值（小写比较），默认 `[succeeded, success, done, completed]` |
| `failure` | 视为失败的状态值（小写比较），默认 `[failed, error, canceled]` |
| `result_path` | 产物数组/对象的点号路径，如 `data.images` |
| `result_url_field` | 当产物是对象数组时，取哪个字段当下载地址，默认按 `url` → `video_url` → `image_url` → `file_url` → `download_url` 依次尝试 |

> 如果**不写** `status_path`，脚本会认为"只要 `result_path` 能取到东西就算完成" ——
> 适合那些提交后直接返回结果的简单接口。

### 可用占位符

`{{prompt}}`、`{{negative_prompt}}`、`{{model}}`、`{{size}}`、`{{aspect_ratio}}`、
`{{duration}}`、`{{count}}`、`{{image}}`、`{{image_url}}`、`{{image1}}`~`{{image3}}`、`{{task_id}}`（仅 poll 段）

如果某个值是纯占位符（如 `size: "{{duration}}"`），会保留原始类型（数字/布尔）而不是转成字符串。

命令行 `--param key=value` 只用于「运行参数」（尺寸、seed、水印等）。**默认不放行任何额外键**：
要在自定义接口上传平台特有参数，必须先在可信配置里列出字段名：

```yaml
options:
  allowed_params: [seed, watermark, custom_flag]
```

- 名单之外的键直接报配置错误，不静默丢弃；
- 名单只接受标量（字符串 / 数字 / 布尔 / null），不能整块替换嵌套对象；
- `model`、`model_name`、`version`、`resource_id`、`endpoint`、`engine`、`deployment`、
  `project`、`region`、`sku`、`api_base`/`base_url`、`callback_url`、凭据类字段永远不能进名单；
- 模板里含 `{{model}}` 的字段（含前后缀、数组、深层嵌套）整条祖先路径都不能被 `--param` 覆盖；
- `options.submit.params`（查询串）里的选模/计费字段同样会与实际请求核对，改不动也混不过去；
- 如果某个固定字面量其实是模型选择器（比如 `input.engine: fixed-alias`），用
  `options.model_fields: [input.engine]` 声明它；声明路径必须是模板里真实存在、且只依赖
  `{{model}}` 或不含占位符的字符串。

只用 `{{model}}` 的模板不用声明 `model_fields`，程序会自动识别。

### 完整示例

```yaml
- id: my-custom-image-api
  provider: generic_http
  model: your-model-name
  priority: 3
  weight: 10
  supports: [text2img]
  api_key_env: MY_API_KEY
  options:
    auth:
      type: header
      header: X-API-Key
    sync: false
    allowed_params: [seed, watermark]     # --param 只能改这些运行参数
    submit:
      url: https://api.example.com/v1/images
      method: POST
      body:
        model: "{{model}}"
        prompt: "{{prompt}}"
        width: 1024
        height: 1024
      task_id_path: data.task_id
    poll:
      url: https://api.example.com/v1/tasks/{{task_id}}
      method: GET
      interval: 3
      status_path: data.status
      success: [succeeded]
      failure: [failed, canceled]
      result_path: data.images
      result_url_field: url
```

调试时可用 `resolve` 确认模型被选中，再 `generate`。失败先看 `submission_uncertain`、`phase` 和已有 `files/urls/tasks`，不能一律改 YAML 后重跑：任务可能已受理，或已完成部分产物。只有明确无产物的拒绝/失败才保留默认降级；先核对任务和账单，用恢复 URL 单独下载。

自定义嵌套模板只负责渲染，不据此推断平台的尺寸字段含义。未知嵌套尺寸或互相冲突的精确尺寸标为未核验，不复制原始模板到公开规格证据。

---

## 排查清单

| 现象 | 原因与处理 |
|---|---|
| `status: error`，`fallback_trail[].kind: config` | 缺 API Key。核对 `api_key_env` 的名字与实际环境变量是否一致 |
| `will_attempt` 里只有 `builtin-*` | 所有第三方模型都缺 Key，被跳过了 |
| `HTTP 401` / `403` | Key 无效、过期，或鉴权方式写错（可灵/ fal 的格式和其他家不一样）。**用中转站/自建网关时最常见的原因是把 `endpoint` 留成了官方默认地址** —— 那等于拿中转站发的 Key 去敲官网，必然 401 |
| `HTTP 404` | `endpoint` 或 `model` 名写错。方舟的 `model` 必须是控制台里的模型 ID 或 `ep-xxx` |
| `HTTP 429` | 平台限流，不能据此断言余额不足。生成提交不自动重发；普通只读查询和下载默认有界重试，strict 不重试 |
| `未拿到 task_id` | 可能是路径配置或响应结构问题，但提交可能已受理；先核对平台任务，不要立即重生成 |
| `任务成功但没解析出产物 URL` | 先用返回的任务 ID 核对并取回产物，再检查 `result_path` / `result_url_field`；不要重新提交生成 |
| 轮询超时 | 当前任务状态未确认，不自动换候选。先核对现有任务；后续新任务可按需调整 `defaults.max_poll_seconds` |
| 某模型总被跳过 | 它进了熔断冷却。`health` 看状态，`health --reset` 清空 |