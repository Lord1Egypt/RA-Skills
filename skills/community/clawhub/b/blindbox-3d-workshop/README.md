# blindbox-3d-workshop · 本地 3D 虚拟盲盒工坊

> 英特尔 AI PC × 魔搭 Agent Skills 大赛参赛作品 ｜ 100% 本地推理 · 零云端 API · 零密钥 · 断网可用

一句话：**选一个主题 → 点开盒 → AI 在基因池里"抽卡"，实时生成独一无二的 3D 角色模型（GLB）+ 角色姓名/性格/背景故事 + 自我介绍语音 + Three.js 开箱展示页。**

本 Skill 是云端版"3D 虚拟盲盒工坊"（腾讯云混元3D API + 云端 TTS + 云端 OCR/分割）的**全本地化重构**：用同样的多模态组合叙事，把"烧 token 的快乐"换成了"烧电费的自由"。

## 技术栈：云端版 → 本地版映射

| 云端版（Skill） | 本地版（模型） | 引擎 | 角色 |
|---|---|---|---|
| hy-3d-generation（混元3D API） | **Hunyuan3D-2mini**（腾讯开源，0.6B，与云端 API 同源） | PyTorch + FlashVDM | 核心引擎：文生3D/图生3D → GLB |
| tencentcloud-tts（云端语音合成） | **Kokoro-82M v1.1-zh** | **OpenVINO Runtime**（iGPU 优先，CPU/NPU 回退） | 角色自我介绍配音 |
| tencentcloud-yt-segment-portrait | **U2Netp**（4.7MB） | **OpenVINO Runtime** | 草图模式主体抠图预处理 |
| 云端积分计费 / 24h URL 过期 / 密钥管理 | —— 不存在了 —— | GLB/WAV 直接落盘本地 | 差异化卖点 |

## 快速开始

```powershell
# 1. 部署模型（首次，约 6.4GB，断点续传；建议 -ModelsDir 指向 D 盘）
.\run.ps1 -Command setup -ModelsDir "D:\models"

# 2. 探活
.\run.ps1 -Command status

# 3. 开盒！（1~6 分钟，SSR/UR 含纹理管线更久）
.\run.ps1 -Command open -Theme cyberpunk

# 4. 草图模式：涂鸦变 3D
.\run.ps1 -Command open -Theme pet -Sketch "D:\paint\cat.png"

# 5. 收藏架
.\run.ps1 -Command collection
```

主题支持：`cyberpunk`（赛博朋克）/ `xianxia`（古风仙侠）/ `pet`（萌宠乐园）/ `space`（星际探索）/ `dark`（暗黑奇幻）/ `custom:<任意关键词>`。

## 架构（对齐 openvino-dev-samples/local-ai-skill-authoring 官方规范）

```
WorkBuddy / Qoder / TRAE Work（Agent 大脑）
   │  SKILL.md 契约（自然语言触发）
   ▼
run.ps1（宿主唯一入口：venv 引导 / 服务探活 / 后台拉起 / 指令转发）
   ▼
client.py ══命名管道 \\.\pipe\blindbox-3d-workshop（authkey）══► server.py（常驻，三模型懒加载）
                                                                    │
                                              ┌─────────────────────┼────────────────────┐
                                              ▼                     ▼                     ▼
                                        基因引擎+DNA          Hunyuan3D-2mini       Kokoro-82M + U2Netp
                                        （纯 Python）         （GLB 导出）          （OpenVINO 推理）
                                              └─────────────────────┴────────────────────┘
                                                                    ▼
                                     output/<时间戳>-<主题>-<姓名>/
                                       model.glb + intro.wav + showcase.html
```

- **Client/Server + Windows 命名管道**：官方推荐架构，纯 localhost；
- **懒加载**：不开盒不占内存；纹理管线（~4GB）仅在 SR 以上稀有度按需加载；
- **降级韧性**：模型未部署时 `-Preview` 模式依然完整可用（抽卡+DNA+展示页）；
- **宿主无关**：JSON 协议，WorkBuddy / Qoder / TRAE Work 均可稳定调用。

## 稀有度 → 推理参数映射（对应云端 3.0/3.1+PBR+面数策略）

| 稀有度 | 概率 | DiT 步数 | 八叉树 | 纹理 | 音色 |
|---|---|---|---|---|---|
| N | 42% | 15 | 128 | ✗ | zf_xiaobei |
| R | 30% | 25 | 192 | ✗ | zf_xiaoni |
| SR | 18% | 30 | 256 | ✓ | zf_xiaoxiao |
| SSR | 8% | 40 | 320 | ✓ | zf_xiaoyi |
| UR | 2% | 50 | 384 | ✓ | zf_yunjian |

稀有度不仅体现在概率上，更体现在模型质量上——SR 起叠加纹理生成，SSR 起 prompt 自动加细节修饰词，UR 是"传说级"完整管线。

## 项目结构

```
blindbox-3d-workshop/
├── SKILL.md               # Agent 技能契约（调用入口/工作流/字段说明）
├── run.ps1                # 宿主唯一调用入口（venv 引导/探活/转发）
├── client.py              # 命名管道客户端
├── server.py              # 常驻模型服务（状态机 + 流水线编排）
├── setup_models.py        # 三模型一键部署（断点续传/多源切换）
├── info.json              # Skill 元数据
├── forge/
│   ├── gene_engine.py     # 盲盒随机基因引擎（主题基因池+稀有度分层）
│   ├── dna.py             # 角色 DNA（姓名/性格/背景故事/自我介绍）
│   ├── hunyuan3d.py       # Hunyuan3D-2mini 封装（文/图生3D → GLB）
│   ├── tts.py             # Kokoro-82M × OpenVINO TTS
│   ├── chunk.py           # 音素分片（510 上限，中文友好切分）
│   ├── wav.py             # WAV 写入
│   ├── segment.py         # U2Netp × OpenVINO 主体分割
│   ├── collection.py      # 收藏架（JSON 持久化）
│   ├── report.py          # showcase HTML 渲染
│   └── vocab.json         # Kokoro 音素表
├── templates/
│   └── showcase.html      # Three.js 开箱展示页模板
├── tests/                 # pytest：基因引擎 + 服务契约（degraded 模式）
└── requirements.txt
```

## 测试

```powershell
python -m pytest tests/ -v
```

测试覆盖：基因池完整性、概率分布、种子可复现性、稀有度分层、DNA 生成、
服务契约（degraded 模式不崩溃、preview 全链路、JSON 可序列化）。

## 已知限制

- Hunyuan3D-2mini 在无独立显卡的 Intel AI PC 上走 CPU/iGPU，UR 级别（含纹理）可能需要 5~8 分钟；
- showcase.html 的 three.js 从 CDN 加载（GLB/WAV 均为本地文件），完全离线时仅 3D 查看器不可用，角色卡与语音正常；
- 文生 3D 对"概念复合"类 prompt（如"机械义体小狐狸"）偶发要素缺失——基因引擎的结构化 prompt 已显著缓解该问题。