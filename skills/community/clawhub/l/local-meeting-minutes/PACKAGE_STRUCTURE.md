# 交付包目录结构索引

> 本文件描述 local-meeting-minutes Skill 的完整交付包结构。
> 标注说明：[基础] = 基础 Skill 已有（不修改）| [增量] = 冠军方案新增 | [运行时] = 运行时生成（.gitignore 排除）

---

## 根目录

```
local-meeting-minutes/
├── SKILL.md                          [基础] Skill 主文档（含 frontmatter + 工作流说明）
├── skill.yaml                        [基础] 魔搭 manifest
├── requirements.txt                  [基础+增量] 依赖声明（增量追加 psutil, httpx）
├── .env.example                      [基础] 配置模板
├── .gitignore                        [增量] 排除本机专有文件
├── README.md                         [增量] 参赛首屏文档（八大段落）
├── COMPETITION.md                    [增量] 逐评分维度论证
├── SELF_CHECK.md                     [增量] 评分自检清单
├── PACKAGE_STRUCTURE.md              [增量] 本文件，目录结构索引
│
├── scripts/                          [基础] 核心业务逻辑（17 模块，123 测试通过，不修改）
│   ├── config.py                     [基础] 配置外置模块
│   ├── tracing.py                    [基础] 链路追踪模块
│   ├── audit_logger.py               [基础] 审计日志模块
│   ├── task_store.py                 [基础] 任务状态存储模块
│   ├── metrics.py                    [基础] 监控指标模块
│   ├── backend_selector.py           [基础] 异构推理后端选择器
│   ├── path_guard.py                 [基础] 路径守卫
│   ├── audio_preprocess.py           [基础] 音频预处理流水线
│   ├── asr_pipeline.py               [基础] 语音转写 ASR 流水线
│   ├── diarization_pipeline.py       [基础] 说话人分离流水线
│   ├── structure_pipeline.py         [基础] 内容结构化流水线
│   ├── summary_pipeline.py           [基础] 摘要生成流水线
│   ├── exporter.py                   [基础] 纪要导出器
│   ├── orchestrator.py               [基础] 任务编排层
│   ├── server.py                     [基础] FastAPI 服务层
│   ├── cli.py                        [基础] CLI 入口
│   ├── entry.py                      [基础] Skill 入口函数
│   ├── setup_models.py               [增量] 模型一键下载与量化脚本
│   ├── benchmark_backends.py         [增量] 三后端实测 Benchmark
│   ├── benchmark_quantization.py     [增量] 量化对比 Benchmark
│   ├── self_check.py                 [增量] 证据物校验脚本
│   └── validate_package.py           [增量] 一键 5 类校验脚本
│
├── tests/                            [基础] 测试用例（123 个，不修改）
│   ├── conftest.py                   [基础] pytest 配置
│   ├── test_config.py                [基础] config 模块测试
│   ├── test_tracing.py               [基础] tracing 模块测试
│   ├── test_path_guard.py            [基础] path_guard 模块测试
│   ├── test_backend_selector.py      [基础] backend_selector 模块测试
│   ├── test_audio_preprocess.py      [基础] audio_preprocess 模块测试
│   ├── test_asr_pipeline.py          [基础] asr_pipeline 模块测试
│   ├── test_diarization_pipeline.py  [基础] diarization_pipeline 模块测试
│   ├── test_structure_pipeline.py    [基础] structure_pipeline 模块测试
│   ├── test_summary_pipeline.py      [基础] summary_pipeline 模块测试
│   ├── test_exporter.py              [基础] exporter 模块测试
│   ├── test_task_store.py            [基础] task_store 模块测试
│   ├── test_audit_logger.py          [基础] audit_logger 模块测试
│   ├── test_orchestrator.py          [基础] orchestrator 集成测试
│   └── test_e2e.py                   [基础] 端到端测试
│
├── references/                       [基础] 参考文档
│   ├── model-zoo.md                  [基础] 模型清单与量化档位说明
│   ├── prompt-templates.md           [基础] Prompt 模板
│   └── deployment.md                 [基础] 部署指南
│
├── templates/                        [基础] 模板文件
│   ├── minutes.md.j2                 [基础] Markdown 纪要模板
│   └── skill.yaml.j2                 [基础] 魔搭 manifest 模板
│
├── demo/                             [增量] 端到端 Demo
│   ├── samples/                      [增量] 样例音频
│   │   ├── single_zh.wav             [增量] 单人中文样例
│   │   ├── single_zh.LICENSE.txt     [增量] 授权声明
│   │   ├── dual_zh_en.wav            [增量] 双人中英混合样例
│   │   └── dual_zh_en.LICENSE.txt    [增量] 授权声明
│   ├── expected_output/              [增量] 预置参考产物
│   │   ├── single_zh.md              [增量] 参考纪要（Markdown）
│   │   ├── single_zh.json            [增量] 参考纪要（JSON）
│   │   ├── dual_zh_en.md             [增量] 参考纪要（Markdown）
│   │   └── dual_zh_en.json           [增量] 参考纪要（JSON）
│   ├── innovations/                  [增量] 创新点演示脚本
│   │   ├── hallucination_demo.py     [增量] 幻觉控制回溯可视化
│   │   ├── resume_demo.py            [增量] 断点续算演示
│   │   ├── fallback_demo.py          [增量] 三级降级链演示
│   │   └── privacy_audit.py          [增量] 隐私不出机网络审计
│   ├── compare_output.py             [增量] 产物对比模块
│   ├── web_ui.html                   [增量] 轻量 Web UI
│   └── run_demo.py                   [增量] 一键编排脚本
│
├── agent_integrations/               [增量] AI Agent 工具集成验证
│   ├── qoder/                        [增量] Qoder 集成
│   │   ├── config.json               [增量] 配置文件
│   │   ├── verify.sh                 [增量] 端到端验证脚本
│   │   └── call_log/                 [运行时] 脱敏调用日志
│   ├── workbuddy/                    [增量] WorkBuddy 集成
│   │   ├── config.json               [增量] 配置文件
│   │   ├── verify.sh                 [增量] 端到端验证脚本
│   │   └── call_log/                 [运行时] 脱敏调用日志
│   ├── trae_work/                    [增量] TRAE Work 集成
│   │   ├── config.json               [增量] 配置文件
│   │   ├── verify.sh                 [增量] 端到端验证脚本
│   │   └── call_log/                 [运行时] 脱敏调用日志
│   ├── run_all.py                    [增量] 汇总验证脚本
│   └── summary_report.md             [运行时] 汇总报告
│
├── docs/                             [增量] 参赛文档
│   ├── images/                       [增量] 架构与流程图
│   │   ├── architecture.svg          [增量] 系统架构图
│   │   ├── end_to_end_flow.svg       [增量] 端到端处理流程图
│   │   └── backend_selection.svg     [增量] 异构加速选择流程图
│   ├── technical-deep-dive.md        [增量] 技术深度文章
│   └── innovations.md                [增量] 四大创新点对比论证
│
├── community/                        [增量] 社区传播素材
│   ├── wechat_article.md             [增量] 公众号长文模板
│   ├── zhihu_juejin_article.md       [增量] 知乎/掘金技术文模板
│   ├── twitter_weibo_short.md        [增量] Twitter/微博短文模板
│   ├── images_manifest.md            [增量] 配图素材清单
│   └── channels.md                   [增量] 传播渠道清单
│
├── reports/                          [增量+运行时] 报告产物
│   ├── innovations/                  [增量+运行时] 创新点演示产物
│   │   ├── hallucination.html        [运行时] 幻觉控制可视化
│   │   ├── hallucination.md          [运行时] 幻觉控制日志
│   │   ├── resume.md                 [运行时] 断点续算日志
│   │   ├── fallback.md               [运行时] 三级降级链日志
│   │   └── privacy_audit.md          [运行时] 隐私审计报告
│   ├── benchmark_backends.md         [运行时] 三后端 Benchmark 报告
│   ├── benchmark_quantization.md     [运行时] 量化对比报告
│   ├── self_check_report.md          [运行时] 自检校验报告
│   └── validation_report.md          [运行时] 一键校验报告（.gitignore 排除）
│
└── data/                             [运行时] 运行时数据（.gitignore 排除）
    ├── task_store.db                 [运行时] SQLite 持久化
    └── audit.jsonl                   [运行时] 审计日志
```