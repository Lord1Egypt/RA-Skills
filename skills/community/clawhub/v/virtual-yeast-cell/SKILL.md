---
slug: "virtual-yeast-cell"
name: "virtual-yeast-cell"
version: "1.0.0"
displayName: "virtual-yeast-cell"
summary: "工作流程缺乏自动化。流程自动化改造，virtual yeast cell场景提升任务处理质量。"
license: "MIT"
edition: "pro"
description: |-
  虚拟酵母（Virtual Yeast Cell）是一个面向 AI for Science 的可解释虚拟细胞项目，目标是预测酿酒酵母 Saccharomyces cerevisiae 在不同菌株、化合物、温度、时间等扰动条件下的蛋白质组响应，并进一步将预测结果映射到蛋白互作网络、KEGG 通路、GO 功能与细胞器层面，为菌株改造、药物机制分析和后续湿实验验证提供数字化先验。项目采用“机理分解 ... Use when 需要科研工具领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。
tags:
  - 科研工具
  - automation
tools:
  - read
  - exec
homepage: "https://skillhub.cn/skill/"
suggested_price: "19.9 CNY/per_call"
pricing_tier: "L2-进阶级"
pricing_model: "per_call"
---

# virtual-yeast-cell

## 适用场景

虚拟酵母（Virtual Yeast Cell）是一个面向 AI for Science 的可解释虚拟细胞项目，目标是预测酿酒酵母 Saccharomyces cerevisiae 在不同菌株、化合物、温度、时间等扰动条件下的蛋白质组响应，并进一步将预测结果映射到蛋白互作网络、KEGG 通路、GO 功能与细胞器层面，为菌株改造、药物机制分析和后续湿实验验证提供数字化先验。项目采用“机理分解 ... Use when 需要科研工具领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。

# Virtual Yeast Cell · 网页版（Y-01 Web）

L2b 虚拟酵母模型（Control-Anchored Low-Rank Model V5 · 5,243 蛋白）的本地 Web 应用。
输入「菌株 × 化合物 × 时间 × 温度」，输出 5,243 个蛋白的丰度预测、机制分解因子、
top 受影响蛋白与 KEGG 通路富集，浏览器内交互可视化。

## 快速启动

```bash
cd virtual-yeast-web

# 方式一：零依赖模式（纯 Python 3.9+ 标准库，静态查询表 4032 组合）
python server.py                 # 默认 http://localhost:7860/

# 方式二：实时推理模式（支持任意连续时间/温度，~3-8ms/次）
pip install torch numpy
python server.py

# 端口被占用时
PORT=8000 python server.py       # Windows: set PORT=8000 && python server.py
```

或直接运行启动脚本（起服务并自动打开浏览器）：
`./start.sh`（Linux/macOS）/ `start.bat`（Windows）

## Web API

| 接口 | 方法 | 说明 |
|---|---|---|
| `/` | GET | 前端页面（单文件应用） |
| `/api/health` | GET | 健康检查，报告当前引擎（realtime / static-grid） |
| `/api/summary` | GET | 项目概览（蛋白数 / 通路数 / 成绩） |
| `/api/strains` | GET | 菌株列表（6 株，CRD 为未见测试株） |
| `/api/compounds` | GET | 化合物列表（56 种，含中文名/分类/机制） |
| `/api/predict` | GET/POST | 预测：`{strain, compound, time_point, temperature}` |

预测示例：

```bash
curl "http://localhost:7860/api/predict?strain=CRD&compound=rapamycin&time=60&temp=30"
# 或
curl -X POST http://localhost:7860/api/predict \
  -H "Content-Type: application/json" \
  -d '{"strain":"CRD","compound":"rapamycin","time_point":60,"temperature":30}'
```

返回：`prediction`（5,243 蛋白分布统计）、`factors`（μ_drug / φ_strain / residual 机制分解）、
`top_affected`（变化最大的 20 个蛋白）、`pathway_enrichment`（KEGG 通路富集 top8）、
`_meta`（来源与耗时）。DMSO / water 为溶剂对照，按约定返回空 top_affected 与 μ_drug=0。

## Python 直接调用模型

```python
import sys, json
sys.path.insert(0, '.')          # skill 根目录
import server

server._load_vocab()
server._load_model_async()       # 需已安装 torch+numpy
while not server._model_loaded:   # 等待异步加载（约 3-6s）
    import time; time.sleep(0.5)

result, err = server._rt_predict('CRD', 'rapamycin', 60, 30)
print(result['factors'], result['top_affected'][:3])
```

无 torch 时改用静态层：`server._grid_predict('CRD', 'rapamycin', 60, 30)`。

## 三级推理回退（自动降级）

1. **实时模型**：`models/l2b_seed42.pt`（15.4MB，seed 42），任意连续时间/温度
2. **静态网格**：`predictions/grid/`（6 菌株 × 56 化合物 × 6 时间 × 2 温度 = 4032 组合，就近匹配档位）
3. **汇总兜底**：`predictions/all_predictions.json`（代表条件 60min/30°C）

前端在模型加载期间自动回退静态层，后端缺失时前端可直接读 `/predictions/` 静态文件。

## 文件结构

```
├── SKILL.md                # 本说明
├── server.py               # HTTP 服务（标准库，三级回退）
├── index.html              # Web 前端（单文件，含 STRING 蛋白网络可视化）
├── data/                   # 前端静态数据
├── models/                 # L2b 模型权重 + 词表（菌株/化合物/通路注释）
├── src/model_v5.py         # 模型定义（ControlAnchoredLowRankModelV5）
├── predictions/            # 4032 组合预计算网格 + 汇总
├── requirements.txt        # 依赖说明（零依赖 / 可选 torch）
├── start.sh / start.bat    # 一键启动脚本
```

## 背景数字

- 模型：L2b = Control-Anchored 低秩分解（control rank 192 / delta rank 256 / FiLM 64），3.84M 参数
- 验证：V2 LOSO OOF 0.6771 · V3 化合物分组 0.6171 · 测试集六模块总分 0.5999（基线 0.2862）
- 覆盖：5,243 蛋白 · 6 菌株（含未见株 CRD）· 56 化合物 · 173,144 蛋白互作边

---

## 输入格式

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| content | string | 是 | virtual-yeast-cell处理的内容输入 |
| format | string | 否 | 输入格式, 可选值: json/text/markdown |
| options | object | 否 | 高级配置参数, 如输出风格、批量大小等 |

## 输出格式

```json
{
  "success": true,
  "data": {
    "result": "virtual-yeast-cell处理结果",
    "metadata": {
      "skill": "virtual-yeast-cell",
      "version": "1.0.0",
      "pricing_tier": "L2-进阶级"
    }
  },
  "error": null
}
```

## 依赖说明

### 运行环境
- **Agent平台**: 支持SKILL.md的任意AI Agent（Claude Code / Cursor / Codex / Gemini CLI等）
- **操作系统**: Windows / macOS / Linux

### 依赖项
| 依赖项 | 类型 | 是否必需 | 获取方式 |
|:-------|:-----|:---------|:---------|
| LLM API | API | 必需 | 由Agent平台内置LLM提供 |
| 数据源 | 数据 | 必需 | 来自modelscope来源: https://modelscope.cn/skills/Drpeng/virtual-yeast-cell |
