# 部署指南

本 Skill 支持 CLI 单次执行模式和 Client/Server 常驻服务模式。所有推理在本地完成，音视频不出机。

---

## 1. 环境要求

### 1.1 硬件

| 组件 | 最低要求 | 推荐 |
|------|---------|------|
| CPU | x86_64, 4 核 | x86_64, 8 核+ |
| 内存 | 8 GB | 16 GB+ |
| GPU | 可选 | Intel Arc / NVIDIA |
| NPU | 可选 | Intel Core Ultra (Meteor Lake+) |
| 磁盘 | 20 GB（模型+依赖） | 50 GB+ |

### 1.2 软件

| 组件 | 版本 |
|------|------|
| Python | ≥ 3.10 |
| OpenVINO | ≥ 2024.0 |
| ffmpeg | 系统 PATH 或通过 imageio-ffmpeg |
| CUDA（可选） | ≥ 11.8（NVIDIA GPU） |

---

## 2. 安装步骤

### 2.1 安装依赖

```bash
cd local-meeting-minutes
pip install -r requirements.txt
```

### 2.2 下载并量化模型

```bash
# 参考 references/model-zoo.md 中的下载脚本
bash download_models.sh
```

### 2.3 配置

创建 `.env` 文件：

```bash
# 服务配置
SERVICE_PORT=8765
MAX_DURATION_MINUTES=240
CHUNK_SECONDS=30
CHUNK_OVERLAP_SECONDS=0.2
TARGET_SAMPLE_RATE=16000
CONCURRENCY_LIMIT=2

# 模型路径
ASR_MODEL_PATH=./models/whisper-large-v3-ov
DIARIZATION_MODEL_PATH=./models/pyannote-embed-ov
NLP_MODEL_PATH=./models/qwen2.5-7b-ov

# 硬件后端（auto/npu/gpu/cpu）
PREFERRED_BACKEND=auto

# 输出目录
OUTPUT_DIR=./output

# 路径白名单（逗号分隔）
PATH_WHITELIST=/home/user/documents,/data/meetings

# 鉴权 Token（可选）
AUTH_TOKEN=

# 审计日志
AUDIT_LOG_DIR=./logs
AUDIT_RETENTION_DAYS=30
```

---

## 3. CLI 模式

```bash
# 基本用法
python scripts/cli.py /path/to/meeting.wav

# 指定输出格式和风格
python scripts/cli.py /path/to/meeting.wav --format markdown --style concise

# 禁用说话人分离
python scripts/cli.py /path/to/meeting.wav --no-diarization

# 提供说话人姓名提示
python scripts/cli.py /path/to/meeting.wav --speaker-hints '{"S1":"张三","S2":"李四"}'

# 指定后端
python scripts/cli.py /path/to/meeting.wav --backend npu
```

---

## 4. Server 模式

### 4.1 启动服务

```bash
python scripts/server.py
# 或
uvicorn scripts.server:app --host 0.0.0.0 --port 8765
```

### 4.2 API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/v1/minutes` | 提交会议音频，异步处理 |
| GET | `/v1/minutes/{task_id}` | 查询任务状态与结果 |
| GET | `/v1/health` | 健康检查 |
| GET | `/metrics` | Prometheus 指标 |

### 4.3 调用示例

```bash
# 提交任务
curl -X POST http://localhost:8765/v1/minutes \
  -H "Content-Type: application/json" \
  -d '{
    "file_path": "/path/to/meeting.wav",
    "output_format": "markdown",
    "style": "concise",
    "enable_diarization": true,
    "speaker_hints": {"S1": "张三", "S2": "李四"}
  }'

# 响应：{"status": "accepted", "task_id": "abc123", "trace_id": "..."}

# 查询结果
curl http://localhost:8765/v1/minutes/abc123
```

---

## 5. Agent 工具集成

### 5.1 Qoder / WorkBuddy / TRAE Work

在 Agent 工具的 Skill 配置中添加本 Skill 的 HTTP API 地址：

```json
{
  "skill_name": "local-meeting-minutes",
  "endpoint": "http://localhost:8765",
  "auth_token": "",
  "capabilities": ["会议纪要", "音频转文字", "说话人分离"]
}
```

Agent 工具通过 `POST /v1/minutes` 提交音频文件路径，轮询 `GET /v1/minutes/{task_id}` 获取结果。

### 5.2 调用流程

```
用户: "帮我提取这个会议的纪要"
Agent: 调用 local-meeting-minutes Skill
  → POST /v1/minutes {file_path: "..."}
  → 轮询 GET /v1/minutes/{task_id}
  → 获取 Markdown 纪要
  → 返回给用户
```

---

## 6. 监控

### 6.1 Prometheus 指标

访问 `http://localhost:8765/metrics` 获取 Prometheus 格式指标：

- `meeting_minutes_tasks_total` — 处理任务总数
- `meeting_minutes_stage_duration_ms` — 各阶段耗时分布
- `meeting_minutes_active_tasks` — 当前活跃任务数
- `meeting_minutes_model_loaded` — 模型加载状态
- `meeting_minutes_backend_type` — 当前推理后端类型

### 6.2 审计日志

审计日志位于 `./logs/audit.jsonl`，JSON Lines 格式，保留 30 天。每条记录含：

```json
{
  "timestamp": "2026-08-12T10:00:00Z",
  "trace_id": "abc123",
  "caller": "agent-tool",
  "file_hash": "sha256:...",
  "stage": "asr",
  "duration_ms": 5000,
  "status": "success",
  "backend": "npu",
  "message": "ASR completed, 120 segments"
}
```

---

## 7. 性能调优

| 参数 | 说明 | 默认 |
|------|------|------|
| `CONCURRENCY_LIMIT` | 并发任务数 | 2 |
| `CHUNK_SECONDS` | 分片时长 | 30 |
| `ASR_CONFIDENCE_THRESHOLD` | 置信度阈值 | 0.6 |
| `PREFERRED_BACKEND` | 推理后端 | auto |

NPU 推理可比 CPU 快 3-5 倍，建议在支持 NPU 的设备上设置 `PREFERRED_BACKEND=npu`。