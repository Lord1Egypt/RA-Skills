# 错误编号与 FAQ（模型选型与部署）

排查先报编号再查本表；编号段位：ME-E1xx 选型、ME-E2xx 网络检索、ME-E3xx 部署、ME-E4xx 接入运行。

## 错误码表

| 编号 | 含义 | 处置 |
| --- | --- | --- |
| ME-E101 | 无匹配模型（总账内存不足或需要图像能力） | 放宽场景、降上下文档位（--ctx 8k）、或换内存；总账口径见 select_model 输出 |
| ME-E102 | 推荐结果与预期不符 | 先看"硬件判定"行（甜点/吃紧/超载），别信目录通用描述；用 --json 看分数分解 |
| ME-E201 | 网络请求失败（已自动重试仍不通） | 国内网络加 `--mirror` 走 hf-mirror.com；或稍后重试 |
| ME-E202 | 模型仓库查询失败 | 检查模型 ID 与 tag；registry 只认 Ollama 标签格式 |
| ME-E301 | 内存总账不足（系统/常驻/上下文/缓冲吃满） | 降上下文或关常驻应用（--no-desktop） |
| ME-E302 | 结构性超载（实占超可用 75%） | 换更小模型——配置调优救不了超载，这是硬约束 |
| ME-E303 | 部署命令被代理劫持（GET 通 POST 卡死） | `curl --noproxy '*'` 做 POST 对照；设 NO_PROXY=localhost,127.0.0.1,::1；只豁免本地地址 |
| ME-E304 | Ollama 服务未启动/别名 404 | 先 `ollama list` 看别名在不在；重启后按部署文档恢复命令 |
| ME-E401 | 生成返回空正文（思维链吞掉 max_tokens） | 上 think_proxy（注入 reasoning_effort:none），接入后用不带 think 参数的标准调用验证正文非空 |
| ME-E402 | 首字节超时（实为全量缓冲） | 检查转发是否真流式（chunked 逐块）；长文本首字节应 <2s |
| ME-E403 | 超长历史导致发热假死 | 三层配套：OLLAMA_CONTEXT_LENGTH=8192 + 代理 --max-prompt-tokens 6000 + maxInputTokens:6000 |

## 国内网络适配（本 skill 重点补充）

| 资源 | 国内可用途径 |
| --- | --- |
| Hugging Face 检索 | `model_scout.py --mirror`（走 hf-mirror.com） |
| Hugging Face 权重下载 | `HF_ENDPOINT=https://hf-mirror.com huggingface-cli download ...` |
| 国内模型社区 | ModelScope（魔搭）同名模型直接搜中文名 |
| Ollama 拉取 | 网络不通时设置 `OLLAMA_HOST` 用内网 registry，或手动下 GGUF 用 ollama create 挂本地文件 |
| 校验 | 下载后先 size_probe 实测体积再部署，不靠估算 |

## FAQ 快查

**Q：选型推荐和我想用的不一致？**
先看硬件判定行。总账口径（实占=权重×1.7，超 75% 排除）比"内存 70% 归模型"的粗算保守——保守是为了不发热。想要更激进用 `--no-desktop`。

**Q：生成永远转圈？**
GET 正常 POST 卡死=代理劫持（ME-E303）。先做最小 POST 对照，再查环境，最后才怀疑模型。

**Q：配置生成后跑不稳？**
部署文档末尾"验证三步"走一遍：服务探活 → 最小 POST → 标准调用。三步都过才算通。

**Q：模型更新了要不要追？**
upgrade_watch 定期查；升级前重跑 select_model 确认硬件仍适配——新版本可能更大。

## 反模式速查

| 不要做 | 为什么 | 改成 |
| --- | --- | --- |
| 信目录描述里的内存要求 | 通用描述不含你的总账 | 看硬件判定行 |
| 跑不动就反复调参 | 结构性超载调不好 | 换小模型（ME-E302） |
| GET 通就以为服务正常 | POST 才是生成路径 | 最小 POST 对照 |
| 下载不校验体积 | 量化档不明会爆内存 | size_probe 实测 |
