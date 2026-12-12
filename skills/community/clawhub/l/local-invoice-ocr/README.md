# 本地发票台账助手 local-invoice-ocr

> 发票/收据（图片/PDF）→ 31 列标准台账 Excel，OCR + LLM + 规则引擎全程本地运行，财务数据不出机。

把一个文件夹的发票批量识别成财务台账：发票代码/号码、开票日期、买卖双方名称/税号/地址电话/开户行账号、
金额/税额/价税合计、校验码、票面备注、逐行货物明细（名称/型号/单位/数量/单价/金额/税率/税额）、
报销自动分类、疑似重复标记——一句话交给 Agent 就能跑。

- **本地 OCR**：RapidOCR（OpenVINO 推理引擎，PP-OCRv6）
- **本地 LLM**：Qwen3-1.7B INT4（openvino-genai，Intel GPU 优先 / CPU 兜底；一行配置可换 4B）
- **税务二维码通道**：印章盖住标题也能精确定票种——二维码里的票种代码/号码/日期/价税合计是权威信源
- **规则引擎**：标签锚定正则 + 会计恒等式，把一切有确定性解法的字段从 LLM 手里接管
- **零云端**：无 API 调用、无数据上传、断网可用、零推理成本

## 抽取架构：确定性优先

真实发票打靶迭代出的信源优先级：

```
税务二维码  >  标签锚定正则  >  会计恒等式  >  LLM
(票种/号码/    (代码/号码/校验码/     (价税合计=金额+税额,    (只管自由文本:
 日期/价税合计)  买卖双方四件套/        金额×税率≈税额)        名称/摘要/备注)
              合计行金额税额/备注区银行)
```

- 二维码 `01,31,,2413...,23700.57,20240604,...`：票种代码 31/32/01/04/10 精确区分全电专票/普票/纸质各类，红章压住标题也不怕
- 买卖双方按版式自适应：合并单行（电子发票）/ 上下分块距离归属（纸质专票）/ 左右双栏序数配对（全电票）
- 全电票"共 N 页"多页自动合并为一张票，行程单附页并入主票
- 领域守卫：个人购买方无税号、电子发票无发票代码、无税额不虚构拆分、货物行列错位丢弃

## 支持票种

电子发票（增值税专用发票 / 增值税普通发票，全电、多页）· 纸质增值税专用发票 / 普通发票（含旋转扫描件）·
出租车票 · 餐饮小票 · 火车票 · 机票行程单 等常见票据。

输入：jpg / jpeg / png / bmp / webp / tif / tiff / pdf（多页），文件夹递归扫描。

## 快速开始

作为 Agent Skill 安装（Qoder / WorkBuddy / TRAE Work / Claude Code 等）：
把本目录放进 Agent 的 skills 目录（如 `~/.qoder/skills/`、`~/.agents/skills/`），对 Agent 说：

> 把 D:\7月发票 整理成台账Excel，检查有没有重复发票

或手动调用：

```powershell
scripts\run.ps1 "D:\7月发票"                 # 全字段台账 → Excel
scripts\run.ps1 "D:\7月发票" --fast          # 快速模式: 无货物明细, 约快3倍
scripts\run.ps1 "发票.pdf" --json            # 单文件, JSON输出(供Agent解析)
scripts\run.ps1 --continue                   # 续传首次模型下载
scripts\run.ps1 --status | --shutdown        # 服务状态 / 释放内存
```

首次运行自动完成：venv 创建 → 依赖安装 → 模型下载（约 1.1GB，断点续传）。

**换机 / 离线 / 内网部署**：模型在 `~\.openvino\models\`（多 skill 共享）。无外网机器直接拷贝
`Qwen3-1.7B-int4-ov` 模型文件夹过去，校验通过即跳过下载。

## 输出

Excel 台账 31 列：发票代码 / 发票号码 / 发票日期 / 查验结果 / 序号 / 购买方名称·纳税号·地址电话·开户行帐号 /
销售方名称·纳税号·地址电话·开户行帐号 / 税前金额 / 税额 / 税后金额 / 查验次数 / 校验码 / 备注 /
货物名称·型号·单位·数量·单价·金额·税额·税率 / 报销类别 / 票据类型 / 文件名 / 页。

- 一票多货物占多行，表头字段只填首行（合计不重复累加），末行自动合计
- 同一「发票代码+号码」出现多次 → 备注列标记"疑似重复"
- 「查验结果」恒为"未查验"：本 skill 不联网查验，该列仅为台账格式兼容
- `--json`：`{ok, count, total_amount, duplicates, excel, records[], failures[]}`，records 含全部字段与 items 数组

## 生产力工具实测

已在 **Qoder** 与 **TRAE** 两个生产力 Agent 工具中完整跑通：自然语言指令 → Agent 自动路由到本 skill →
批量识别真实发票 → 生成台账 Excel，两个工具产出的数据**完全一致**（合计 ¥134,493.21，交叉验证）。

| Qoder | TRAE |
|---|---|
| ![Qoder 自动调用 skill](assets/qoder-skill-invoke.png) | ![TRAE 识别 skill](assets/trae-skill-list.png) |
| ![Qoder 识别结果](assets/qoder-result.png) | ![TRAE 识别结果](assets/trae-result.png) |
| ![Qoder 生成台账](assets/qoder-excel.png) | ![TRAE 生成台账](assets/trae-excel.png) |

## 性能（i7-12700F，纯 CPU，Qwen3-1.7B INT4）

| 指标 | 实测 |
|---|---|
| LLM 加载（INT4 + mmap） | 2~4s |
| 单张·快速模式 | 15~25s |
| 单张·全字段台账（含逐行明细） | ~60s |
| 常驻内存峰值 | ~3.0GB（空闲 300s 自动退出） |
| 云端成本 / 数据出域 | 0 / 0 字节 |

Intel iGPU/NPU 的 AI PC 上自动走 GPU 加速（`FULL_DEVICE_NAME` 过滤 Intel GPU，非 Intel 显卡自动回退 CPU）。

## 架构

```
Agent (Qoder/TRAE/...)
   └─ run.ps1                 固定入口
        ├─ install-env.ps1    uv 建 venv + 装依赖 (镜像回退, sha256 缓存)
        └─ client.py          短生命周期 CLI (进度走 stderr 流式)
             │  Named Pipe \\.\pipe\local-invoice-ocr
             └─ server.py     模型常驻服务 (pythonw 无窗口, 心跳防看门狗误杀)
                  ├─ RapidOCR (OpenVINO)       图片/PDF → 文字 + 税务二维码
                  └─ Qwen3-1.7B INT4 (GenAI)   自由文本字段抽取
```

遵循 [local-ai-skill-authoring](https://github.com/openvino-dev-samples/local-ai-skill-authoring) 官方规范：
`.partial` 原子模型下载、`--continue` 续传协议、退出码 0/1/2/3、脚本哈希热更新、UTF-8 输出。
想换 4B 模型：`info.json` 里 `Qwen3-1.7B-int4-ov` 改成 `Qwen3-4B-int4-ov` 即可。

## 测试

```powershell
tests\test.ps1   # 生成合成测试票据(带"测试样例"水印) → 端到端 → 校验 Excel
```

## 边界

- 不校验发票真伪、不做税务四要素查验；金额建议人工复核后使用
- 不联网、不上传；无法补全 OCR 与二维码都读不到的信息
- 不处理 Word/Excel 格式票据；手写票据效果无保证

## 致谢与许可

Apache-2.0。基于以下优秀开源项目构建：
[RapidOCR](https://github.com/RapidAI/RapidOCR) (Apache-2.0) ·
[OpenVINO™ / openvino-genai](https://github.com/openvinotoolkit/openvino.genai) (Apache-2.0) ·
[OpenCV](https://opencv.org/) (Apache-2.0) ·
[local-ai-skill-authoring](https://github.com/openvino-dev-samples/local-ai-skill-authoring) 规范