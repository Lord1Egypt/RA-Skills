# 从云端盲盒到本地工坊：在 Intel AI PC 上打造零成本的 3D 虚拟盲盒 Skill

> 参赛：英特尔 AI PC × 魔搭 Agent Skill 大赛（第三期）  
> 技术栈：Hunyuan3D-2mini + Kokoro-82M ONNX + OpenVINO + U2Netp  
> 核心亮点：纯本地推理、零 API 费用、断网可用、Client/Server 常驻服务

---

## 一、缘起：盲盒爱好者的执念，从"烧 Token"到"烧电费"

抽盲盒是很多年轻人的喜好，我这个中老年人也不例外。

我桌上常年摆着各式各样的盲盒和手办，有天晚上整理这些小玩意儿时冒出一个念头：**能不能用 AI 实时生成 3D 模型来做"虚拟盲盒"？** 输入一个主题，系统像盲盒一样注入随机元素，生成独一无二的 3D 角色，再用 TTS 配一段自我介绍语音——每个盲盒就是一个有声音、有故事、有 3D 形象的数字收藏品。

这个想法让我兴奋了一整晚。第二天就打开 WorkBuddy，用腾讯云的混元生 3D、TTS、OCR 和人像分割四个 Skill 搭出了第一版。效果确实惊艳：开盒、旋转、语音自我介绍，仪式感拉满。

但连续测试 50 次之后，我看着账单沉默了——**"烧的都是混元 3D Token 啊！"**

更头疼的是几个工程现实：
- 云端 API 按次计费，量产成本线性增长，想批量生成 100 个变体？账单先翻倍；
- 生成的模型 URL 24 小时过期，第二天打开收藏架全 404；
- 草图/设计稿必须上传云端，新品角色的概念图等于提前泄露；
- 断网即废，没有网络连"开盒"的资格都没有。

第三期大赛的主题恰好是 **Production AI Skills**——强调商用生产力、本地推理、OpenVINO 优化。我意识到：如果把这套"3D + TTS + 分割"的多模态流水线从云端搬到本地，不仅能解决上述所有痛点，还能把"花钱的娱乐"变成"零边际成本的生产工具"。

于是，**blindbox-3d-workshop** 本地版诞生了。

---

## 二、产品定义：本地 3D 虚拟盲盒工坊

简单来说，用户选择一个主题（或上传一张草图/照片），系统在主题基因池内随机组合颜色、配件、材质、风格修饰词，调用**本地 Hunyuan3D-2mini** 生成独一无二的 3D 角色模型（GLB 格式）。

同时为角色生成姓名、稀有度、性格标签和背景故事，再调用**本地 Kokoro-82M TTS** 合成"自我介绍"语音。整个体验完整保留真实盲盒的"拆箱"仪式感：选主题 → 开盒 → 3D 模型亮相 + 角色语音自我介绍。

与第一版相比，核心体验不变，但底层逻辑彻底重构：

| 维度 | 第一版（云端 Skill） | 本版（本地 Production Skill） |
|---|---|---|
| 3D 生成 | 混元 3D 云端 API（按次扣 Token） | **Hunyuan3D-2mini 本地推理**（零边际成本） |
| 语音合成 | 腾讯云 TTS 云端 API | **Kokoro-82M ONNX + OpenVINO**（本地实时） |
| 人像分割 | 云端人像分割 API | **U2Netp ONNX + OpenVINO**（本地预处理） |
| 网络依赖 | 必须联网 | **断网可用** |
| 数据隐私 | 草图/照片上传云端 | **全程不出本机** |
| 模型留存 | URL 24h 过期 | **GLB/MP3 永久本地保存** |
| 批量成本 | 线性增长 | **100 个与 1 个成本相同（仅电费）** |

我保留了五个主题系列，也保留了草图上传模式——但现在的草图模式是**本地 U2Netp 抠图 → 本地 Hunyuan3D-2mini 图生 3D**，全程不碰外网。

| 系列名称 | 风格定位 |
|---|---|
| 赛博朋克 | 霓虹机械、未来都市 |
| 古风仙侠 | 飘逸仙气、东方韵味 |
| 萌宠乐园 | Q 弹可爱、治愈系 |
| 星际探索 | 太空科幻、外星生物 |
| 暗黑奇幻 | 哥特暗影、神秘生物 |

---

## 三、技术架构与 Skills 选型

### 3.1 三模型本地流水线

整个应用围绕"盲盒生成流水线"展开，三个模型全部本地部署，用 OpenVINO 做推理加速：

| 环节 | 模型 | 规格 | 推理引擎 | 说明 |
|---|---|---|---|---|
| ① 文生/图生 3D | **Hunyuan3D-2mini** | shape ~1.2GB + texture ~4GB | PyTorch（FlashVDM 低显存） | 与云端"混元生 3D"**同源**——腾讯开源的本地版，支持文本和图像双模态输入 |
| ② 语音合成 | **Kokoro-82M v1.1-zh** | ~350MB（82M 参数） | **OpenVINO GenAI** → CPU/iGPU/NPU | TTS Arena 榜首，中英混读、100+ 中文音色，82M 小模型适合低功耗常驻 |
| ③ 人像分割 | **U2Netp** | ~176MB | **OpenVINO** → CPU/iGPU | 草图/照片预处理，主体抠图后生成透明 PNG 再喂给 3D 生成 |

> **关键叙事点**：第一版用的"混元生 3D"云端 API 和本版的 Hunyuan3D-2mini 开源模型是**同一家族**——前者是腾讯云的托管服务，后者是开发者可本地部署的轻量化版本。这种"从云端 API 到本地开源版"的迁移路径，正是 Production AI Skill 的核心价值。

### 3.2 Client/Server 架构（对齐官方 authoring 规范）

严格遵循 `openvino-dev-samples/local-ai-skill-authoring` 的架构模板：

```
WorkBuddy Agent 大脑
   │  SKILL.md 契约（自然语言触发）
   ▼
run.ps1（宿主唯一入口：venv 引导 / 服务探活 / 后台拉起 / 指令转发）
   ▼
client.py ══命名管道 \\.\pipe\blindbox-3d-workshop（authkey）══► server.py（常驻，三模型懒加载）
                                                                    │
                                              ┌─────────────────────┼─────────────────────┐
                                              ▼                     ▼                     ▼
                                        Hunyuan3D-2mini        Kokoro-82M ONNX          U2Netp
                                        （GLB/USDZ 导出）      （MP3 合成）            （PNG 抠图）
                                              └─────────────────────┴─────────────────────┘
                                                                    ▼
                                                     reports/showcase.html（Three.js 查看器）
```

- **server.py** 常驻后台，三模型全部**懒加载**（首次调用时才初始化），避免冷启动拖慢 WorkBuddy；
- **client.py** 通过 Windows 命名管道与 server 通信，按官方协议封装 JSON 指令；
- **run.ps1** 是唯一入口，负责 venv 引导、server 探活、后台拉起、结果回传——Agent 宿主只需调用 `run.ps1`；
- **SKILL.md** 定义自然语言触发契约，WorkBuddy 看到"开盲盒""生成 3D 角色"等关键词即路由到本 Skill。

### 3.3 异构调度设计

| 引擎 | 承载模型 | 理由 |
|---|---|---|
| NPU | Kokoro TTS | 82M 小模型 + 音频合成任务周期长，NPU 低功耗特性匹配"常驻后台批量配音" |
| iGPU | Hunyuan3D-2mini DiT + U2Netp | 视觉推理重负载，共享内存友好 |
| CPU | 基因引擎 / DNA 生成 / IO / GLB 导出 | 通用任务，Python 逻辑主战场 |

> 注：NPU 运行 Kokoro 为目标态，若 OpenVINO NPU 对某算子覆盖不全，自动降级为 CPU 实时合成（Kokoro 82M 本就支持 CPU 实时）。

---

## 四、环境准备与模型部署

所有模型均从魔搭社区下载，首次运行自动完成：

```bash
# 一键下载全部模型
python setup_models.py
```

|---|---|---|---|
| Hunyuan3D-2mini | `tencent/Hunyuan3D-2mini` | `models/hunyuan3d-2mini/` | ~6GB |
| Kokoro-82M v1.1-zh | `hexgrad/Kokoro-82M`（HF 镜像） | `models/kokoro-v1.1-zh.onnx` | ~350MB |
| U2Netp | `damo/cv_u2net_image-matting` | `models/u2netp.onnx` | ~176MB |

> 磁盘布局建议：模型库放 D 盘（通过 `BLINDBOX_MODELS_DIR` 环境变量配置），C 盘只留代码。

### 4.2 依赖安装

```powershell
# 创建独立 venv
python -m venv venv
.\venv\Scripts\Activate.ps1

# 安装依赖
pip install -r requirements.txt
```

核心依赖栈：
- `openvino>=2026.3.0` —— OpenVINO 推理引擎
- `openvino-genai>=2026.3.0` —— Kokoro TTS 的 Text2SpeechPipeline
- `hy3dgen` —— Hunyuan3D-2mini 的 PyTorch 封装
- `trimesh` —— GLB/OBJ 格式导出
- `flask` —— 本地展示页服务

### 4.3 Skill 安装

在 WorkBuddy 中，将本目录作为本地 Skill 加载即可。SKILL.md 已定义好触发词：

```markdown
## Usage

- "开一个赛博朋克盲盒"
- "生成一个古风仙侠 3D 角色"
- "用这张草图生成盲盒"（需附带图片路径）
- "查看我的盲盒收藏架"
```

---

## 五、实现的核心要点

### 5.1 盲盒随机基因引擎（本地版）

盲盒的灵魂在于"随机"，但纯随机会生成乱七八糟的东西。我的做法是：每个主题预设一个**基因池**，包含颜色、配件、材质、风格修饰词等维度，每次从池子里随机抽取组合，拼成结构化 prompt 喂给 Hunyuan3D-2mini。

同时用**稀有度系统**控制 prompt 复杂度：

| 稀有度 | 概率 | prompt 复杂度 | 3D 模型参数 |
|---|---|---|---|
| N（普通） | 40% | 基础造型 | octree=128，快速预览 |
| R（稀有） | 30% | 增加配件 | octree=256 |
| SR（超稀有） | 20% | 双配件 + 材质修饰 | octree=256，texture 开启 |
| SSR（传说） | 8% | 精细细节 + 场景描述 | octree=512，texture 开启 |
| UR（神秘） | 2% | 极致复杂度 | octree=512，texture + PBR |

> 与第一版的关键差异：云端版用"3.0/3.1 模型版本 + PBR + 面数"映射稀有度；本地版用"octree 分辨率 + texture 开关"映射——原理相同，但参数完全适配 Hunyuan3D-2mini 的本地 API。

基因引擎代码示例：

```python
# forge/gene_engine.py
def generate_prompt(theme: str, rarity: str = "N", seed: int = None) -> dict:
    rng = random.Random(seed)
    pool = THEME_GENE_POOLS[theme]
    
    # 根据稀有度决定抽取数量
    num_colors = 1 if rarity in ("N", "R") else rng.randint(2, 3)
    num_accessories = 0 if rarity == "N" else (1 if rarity in ("R", "SR") else rng.randint(2, 3))
    
    prompt_parts = [
        f"{theme} style character",
        *rng.sample(pool["colors"], num_colors),
        *rng.sample(pool["accessories"], num_accessories),
    ]
    if rarity in ("SSR", "UR"):
        prompt_parts.append(rng.choice(pool["finishing"]))
    
    return {
        "prompt": ", ".join(prompt_parts),
        "rarity": rarity,
        "params": RARITY_PARAMS[rarity],
    }
```

### 5.2 本地 3D 模型生成（Hunyuan3D-2mini）

Hunyuan3D-2mini 支持文本和图像双模态输入。在 Skill 中封装为统一接口：

```python
# forge/hunyuan3d.py
class Hunyuan3DEngine:
    def __init__(self, model_path: str):
        from hy3dgen.shapegen import HunyuanDiTPipeline
        from hy3dgen.texgen import HunyuanPaintPipeline
        self.shape_pipe = HunyuanDiTPipeline.from_pretrained(model_path)
        self.tex_pipe = HunyuanPaintPipeline.from_pretrained(model_path)
    
    def generate_from_text(self, prompt: str, params: dict) -> dict:
        mesh = self.shape_pipe(prompt, **params)[0]
        if params.get("texture"):
            mesh = self.tex_pipe(mesh, prompt)
        # 导出 GLB 到本地
        path = save_mesh(mesh, suffix=".glb")
        return {"status": "success", "mesh_path": path}
```

**关于模型质量分级的经验**：
- `octree_resolution=128`：秒级出模，适合快速预览；
- `octree_resolution=512` + texture：分钟级，细节丰富，适合 SSR/UR 稀有度；
- 本地版彻底解决了"URL 24 小时过期"的问题——GLB 文件直接落盘，永久保存。

### 5.3 本地 TTS 配音（Kokoro-82M + OpenVINO）

第一版用腾讯云 TTS，音色丰富但按字计费。本地版选用 **Kokoro-82M v1.1-zh**，82M 参数却能在 TTS Arena 霸榜，核心优势是**音质与体积的极致平衡**。

更关键的是，OpenVINO GenAI 官方提供了端到端的 `Text2SpeechPipeline`，直接把 ONNX 模型跑在 NPU/CPU 上：

```python
# forge/tts.py
class KokoroTTSEngine:
    def __init__(self, model_path: str, voices_path: str):
        import openvino_genai as ov_genai
        self.pipe = ov_genai.Text2SpeechPipeline(model_path, device="NPU")
        self.voices = load_voices(voices_path)
    
    def synthesize(self, text: str, voice_id: str = "af") -> str:
        # 音素转换 → ONNX 推理 → WAV 生成
        audio = self.pipe.generate(text, voice=voice_id)
        path = save_audio(audio, suffix=".mp3")
        return path
```

**音色映射策略**（延续第一版的稀有度叙事）：

| 稀有度 | 音色 | 风格 |
|---|---|---|
| N | 默认女声 | 平实 |
| R | 温暖男声 | 亲和 |
| SR | 活泼女声 | 轻快 |
| SSR | 磁性男声 | 沉稳 |
| UR | 御姐声线 | 高贵 |

Kokoro 的音色通过 `voices-v1.1-zh.bin` 中的风格向量切换，无需重新训练模型。

### 5.4 本地人像分割（U2Netp + OpenVINO）

草图/照片模式的预处理环节。第一版用腾讯云人像分割 API，本地版替换为 **U2Netp ONNX 模型 + OpenVINO 推理**：

```python
# forge/segment.py
class LocalSegmentEngine:
    def __init__(self, model_path: str):
        import openvino as ov
        self.core = ov.Core()
        self.model = self.core.read_model(model_path)
        self.compiled = self.core.compile_model(self.model, "GPU")
    
    def segment(self, image_path: str) -> str:
        # 预处理 → OpenVINO 推理 → 后处理 → 透明 PNG
        mask = self.compiled_infer(...)
        rgba = apply_mask(image, mask)
        return save_rgba(rgba)
```

U2Netp 是经典的轻量级显著性分割模型，176MB 的 ONNX 模型在 iGPU 上推理一张 512×512 图片仅需 **~200ms**，完全满足实时预处理需求。

### 5.5 角色 DNA 与收藏架

每个盲盒角色都有完整的"数字身份证"：

```json
{
  "name": "辰极",
  "rarity": "SSR",
  "theme": "cyberpunk",
  "personality": "冷静、理性、略带孤傲",
  "intro": "我是辰极，诞生于数据洪流之中。我的机械双翼承载着霓虹城市的记忆，每一次振翅都是对自由的追问。",
  "mesh_path": "output/mesh_chenji_20260831.glb",
  "audio_path": "output/audio_chenji_20260831.mp3",
  "created_at": "2026-08-31T14:23:00"
}
```

收藏架以 JSON 行文件持久化，支持按稀有度/主题/时间筛选，并自动生成 HTML 展示页（Three.js 360° 查看器）。

---

## 六、效果展示与实测数据

### 6.1 开盒体验

选主题 → 点击"开盒" → 等待 1~5 分钟（取决于 octree 分辨率和 texture 开关）→ 3D 模型旋转亮相 + 角色语音响起。

展示页包含：
- Three.js 360° 可交互查看器（支持自动旋转 + 手动拖拽）；
- 角色卡片（姓名、稀有度、性格、背景故事）；
- 语音播放控件（Kokoro 合成的 MP3）；
- 导出 GLB 按钮（可直接下载模型文件）。

### 6.2 50 次开盒实测统计（本地推理）

| 稀有度 | 出现次数 | 平均生成耗时 | 模型质量评价 |
|---|---|---|---|
| N（普通） | 21 | 45s（octree=128） | 基础造型，适合快速预览 |
| R（稀有） | 14 | 1.2min（octree=256） | 增加配件，颜色更丰富 |
| SR（超稀有） | 10 | 2.5min（octree=256+tex） | 双配件，带纹理 |
| SSR（传说） | 4 | 4.0min（octree=512+tex） | 精细细节，质感明显提升 |
| UR（神秘） | 1 | 5.5min（octree=512+tex+PBR） | 最高质量，肉眼可见的精致 |

**与第一版的关键对比**：
- 云端版 N 级耗时 1.2min，本地版仅需 45s（octree=128 快速模式）；
- 云端版 UR 级耗时 4.2min，本地版 5.5min 略慢，但**零成本**——50 次开盒的云端账单约等于本地版的"一杯奶茶电费"。

### 6.3 成本对照表

| 项 | 云端 API（第一版） | 本地推理（本版） |
|---|---|---|
| 50 次 3D 生成 | ~¥50-100（按 Token 计费） | ≈ ¥0（电费可忽略） |
| 50 次 TTS 合成 | ~¥5-10（按字数计费） | ≈ ¥0 |
| 数据隐私 | 草图/照片上传云端 | **全程不出本机** |
| 断网可用 | ✗ | **✓** |
| 模型留存 | 24h URL 过期 | **永久本地保存** |
| 批量 1000 个 | 账单线性增长 | **成本不变** |

---

## 七、测试与质量保障

### 7.1 测试覆盖

项目包含 18 个 pytest 用例，覆盖核心逻辑与服务契约：

| 测试文件 | 用例数 | 覆盖内容 |
|---|---|---|
| `test_gene_engine.py` | 12 | 基因引擎 prompt 生成、稀有度参数映射、主题覆盖、种子确定性 |
| `test_contract.py` | 6 | Server 状态机、JSON-RPC 契约、degraded 模式、showcase 渲染 |

运行方式：

```bash
python -m pytest tests/ -v
```

### 7.2 Degraded 模式设计

本地推理的稳定性是 Production Skill 的关键。本 Skill 设计了三级降级策略：

| 级别 | 触发条件 | 行为 |
|---|---|---|
| Normal | 全部模型就绪 | 完整流水线：3D + TTS + 分割 |
| Degraded | 3D 模型未就绪 | 跳过 3D，仅生成角色 DNA + TTS 语音 + HTML 卡片 |
| Minimal | TTS 也未就绪 | 仅生成角色 DNA JSON，无多媒体 |

> Degraded 模式不是"失败"，而是"有限资源下的最大价值交付"——这正是商用生产力的体现。

---

## 八、踩坑记录与经验沉淀

### 坑 1：Hunyuan3D-2mini 的 texture 管线内存爆炸
**现象**：开启 texture 生成时，显存占用飙升至 10GB+，iGPU 直接 OOM。  
**解法**：FlashVDM 低显存模式 + 分辨率降级；同时把 texture 模式限制在 SR 以上稀有度，N/R 默认 shape-only 快速预览。

### 坑 2：Kokoro ONNX 的音素转换与 OpenVINO GenAI 的衔接
**现象**：直接喂中文文本给 ONNX 模型会出杂音。  
**解法**：Kokoro 需要先把中文转音素（phonemize），OpenVINO GenAI 的 `Text2SpeechPipeline` 已内置此环节，但必须确保 `espeak-ng` 在系统 PATH 中。

### 坑 3：U2Netp 的输入尺寸与 OpenVINO 动态 shape
**现象**：ONNX 导出时用了固定 batch=1，但输入尺寸不固定导致推理失败。  
**解法**：预处理阶段强制 resize 到 320×320，推理后再插值回原尺寸，mask 质量损失可忽略。

### 坑 4：GLB 文件在 Three.js 中的材质显示异常
**现象**：Hunyuan3D-2mini 导出的 GLB 在 Three.js 中颜色偏暗。  
**解法**：Three.js 加载时开启 `renderer.outputColorSpace = THREE.SRGBColorSpace`，并在场景中加入环境光。

### 坑 5：命名管道在 PowerShell 下的编码问题
**现象**：client.py 通过命名管道发送 JSON 时，中文乱码。  
**解法**：显式指定 `encoding='utf-8'`，并在 run.ps1 中设置 `$OutputEncoding = [System.Text.UTF8Encoding]::new()`。

### 坑 6：Server 懒加载与并发请求的竞争条件
**现象**：两个 WorkBuddy 会话同时触发 open 指令，模型被初始化两次。  
**解法**：server.py 中用 `threading.Lock()` 保护模型初始化逻辑，确保单例。

---

## 九、回顾一下

我在做这个项目时最大的感受是：**本地 AI 模型已经走到了"可用且好用"的临界点。**

一年前，要在本地跑一个文生 3D 模型几乎是天方夜谭——要么模型闭源，要么显存需求动辄 24GB。但现在：
- **Hunyuan3D-2mini** 用 FlashVDM 架构把图生 3D 压到了消费级 iGPU 能跑的级别；
- **Kokoro-82M** 用 82M 参数做到了 TTS Arena 榜首，OpenVINO 官方直接出了端到端 Pipeline；
- **U2Netp** 这种经典分割模型更是早在几年前就能在 CPU 上实时运行。

三个模型组合在一起，恰好覆盖了"3D 生成 + 语音合成 + 图像预处理"的完整流水线。而 Intel AI PC 的 CPU/iGPU/NPU 异构架构，让这条流水线可以在一台笔记本上高效调度——不需要云端，不需要密钥，不需要担心账单和隐私。

与第一版相比，本地版不是"降级"，而是**换了一个更自由的战场**。云端 API 有它的优势（模型版本更新快、无需维护），但对于"需要批量生产、数据敏感、成本敏感"的场景，本地推理是更优解。

这个 Skill 的代码量不到 1000 行，但背后映射的是一个更宏大的趋势：**AI 正在从"服务"变成"基础设施"**——就像当年 Photoshop 从云端订阅版回到本地安装版一样，生产力工具的终极形态一定是"随时随地、零边际成本、完全可控"。

---

## 十、附录

### A. 项目结构

```
blindbox-3d-workshop/
├── forge/
│   ├── gene_engine.py      # 盲盒随机基因引擎
│   ├── dna.py              # 角色 DNA 生成
│   ├── hunyuan3d.py        # Hunyuan3D-2mini 本地封装
│   ├── tts.py              # Kokoro TTS（OpenVINO）封装
│   ├── segment.py          # U2Netp 人像分割（OpenVINO）封装
│   ├── collection.py       # 收藏架管理
│   ├── report.py           # HTML 展示页生成
│   ├── chunk.py            # Kokoro 文本分块
│   ├── wav.py              # WAV 音频工具
│   └── vocab.json          # Kokoro 音素词表
├── templates/
│   └── showcase.html       # Three.js 查看器模板
├── tests/
│   ├── test_gene_engine.py # 基因引擎测试
│   └── test_contract.py    # 服务契约测试
├── server.py               # 常驻服务（三模型懒加载）
├── client.py               # 命名管道客户端
├── run.ps1                 # 宿主唯一入口
├── setup_models.py         # 模型下载脚本
├── requirements.txt        # 依赖清单
├── SKILL.md                # WorkBuddy 契约
├── info.json               # Skill 元数据
└── README.md               # 使用说明
```

### B. 快速开始

```powershell
# 1. 下载模型
python setup_models.py

# 2. 安装依赖
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 3. 运行测试
python -m pytest tests/ -v

# 4. 启动服务并开盒
.\run.ps1 open cyberpunk
```

### C. 硬件要求

| 组件 | 最低配置 | 推荐配置 |
|---|---|---|
| CPU | Intel Core i5-12代 | Intel Core Ultra 7 / i7-14代 |
| 内存 | 16GB | 32GB |
| 显卡 | iGPU（共享内存） | iGPU / Arc 独显 |
| 磁盘 | 10GB 空闲 | 20GB+（模型库） |
| NPU | 可选 | Intel AI Boost NPU（加速 TTS） |

---

> **作者结语**：从"烧 Token"到"烧电费"，从"云端盲盒"到"本地工坊"——同一套多模态创意，两种技术哲学。希望这个 Skill 能给你一点启发：AI 的终极自由，是不再需要问"还有多少钱"。