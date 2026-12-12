# Skills 中心上传清单

> 用途：上传到 https://www.modelscope.cn/skills 时逐项核对
> 生成时间：2026-08-14

---

## 一、必传文件清单

### 1. 项目根目录文件（8 个）

- [x] README.md — 首屏价值主张 + 八大段落
- [x] COMPETITION.md — 评分维度论证
- [x] SELF_CHECK.md — 自检清单
- [x] SKILL.md — Skill 使用说明
- [x] PACKAGE_STRUCTURE.md — 包结构说明
- [x] skill.yaml — Skill 元数据（含 AI PC 标签）
- [x] requirements.txt — 依赖清单
- [x] .env.example — 环境变量样例
- [x] .gitignore

### 2. 核心代码（必传）

- [x] scripts/ — 23 个核心模块
  - asr_pipeline.py / audio_preprocess.py / orchestrator.py
  - backend_selector.py / config.py / cli.py / server.py / entry.py
  - diarization_pipeline.py / structure_pipeline.py / summary_pipeline.py
  - exporter.py / task_store.py / audit_logger.py / tracing.py / metrics.py
  - path_guard.py / setup_models.py / self_check.py / validate_package.py
  - benchmark_backends.py / benchmark_quantization.py / benchmark_direct.py
- [x] tests/ — 16 个测试文件（123/123 通过）
- [x] templates/ — minutes.md.j2 + skill.yaml.j2

### 3. Demo 与证据物（评分关键）

- [x] demo/run_demo.py — 一键 Demo 入口
- [x] demo/samples/ — 真实人声样例 zh.mp3 + en.mp3
- [x] demo/expected_output/ — 参考纪要产物（JSON + MD）
- [x] demo/innovations/ — 四大创新点演示脚本
- [x] demo/web_ui.html — Web UI 界面
- [x] agent_integrations/ — 三工具集成配置 + 30 份调用日志

### 4. 文档与报告（必传）

- [x] docs/ — 技术深度文章 + 创新点对比 + 架构图
- [x] reports/ — Benchmark + 自检报告 + 创新点演示报告
- [x] references/ — 部署/模型库/Prompt 模板
- [x] community/ — 三渠道传播文章模板

---

## 二、⚠️ 必须排除清单（千万别传）

```
models/                         # 模型权重（用户运行 setup_models.py 下载）
__pycache__/                    # Python 缓存
.pytest_cache/                  # pytest 缓存
*.pyc                           # 字节码
data/task_store.db              # 运行时数据库
data/audit.jsonl                # 运行时审计日志
reports/*.png                   # 调试截图（pw_*.png / cdp_*.png 等非证据物）
reports/edit_*.png              # 调试截图
reports/edit_*.html             # 调试 HTML
reports/frame_*.html            # 调试 HTML
reports/*_state.json            # 调试状态
reports/api_requests.json       # 调试日志
reports/real_asr_results.json   # 调试结果
reports/test_results.xml        # 测试结果 XML（可选传）
reports/pytest_output.txt       # pytest 输出
reports/ms_auth_state.json      # 调试状态
reports/pw_*.png                # Playwright 调试截图
reports/pw_*.json               # Playwright 调试信息
scripts/cdp_*.py                # CDP 调试脚本（可选传）
scripts/chrome_*.py             # Chrome 调试脚本
scripts/extract_cookies.py      # Cookie 提取脚本
scripts/pw_*.py                 # Playwright 调试脚本
scripts/auto_fill.js            # 自动填充脚本
scripts/search_api*.py          # 调试脚本
scripts/launch_chrome_cdp.py    # Chrome 启动脚本
scripts/quick_submit.py         # 提交脚本
scripts/real_asr_demo.py        # 调试脚本
_check_auto.py                  # 调试脚本
_get_skills_page.py             # 调试脚本
_submit_article.py              # 提交脚本
.merkle-snapshot.json           # 索引快照
.codeartsdoer/                  # IDE 缓存
```

---

## 三、上传时填写的关键字段

| 字段 | 内容 |
|------|------|
| Skill 名称 | `local-meeting-minutes` |
| 一句话描述 | 基于 OpenVINO 异构加速的本地会议纪要智能提取 Skill |
| 自定义标签 | **「AI PC」**（必加，比赛硬性要求） |
| License | Apache-2.0 |
| Entry | `scripts/entry.py` |
| Author | `fengyigen0707` |
| Homepage | `https://www.modelscope.cn/skills/local-meeting-minutes` |
| 版本 | `1.0.0` |

---

## 四、配图建议（上传时附 1-3 张）

1. `docs/images/architecture.svg` 或生成的 `architecture.png` — 架构图
2. 运行 `python demo/run_demo.py` 截取终端输出（含"5/5 通过"+"100% 成功率"）
3. `reports/community_assets/benchmark_table.png` — 三后端 Benchmark 表格
4. `reports/community_assets/innovations_table.png` — 四大创新点对比
5. `reports/community_assets/expected_output.png` — 纪要产物示例

---

## 五、上传后验证清单

- [ ] Skill 主页可正常访问
- [ ] README 首屏渲染正常
- [ ] 一键 Demo 命令可见
- [ ] 「AI PC」标签已添加
- [ ] 截图已附上
- [ ] Skill 链接记录到 `community/channels.md`
- [ ] 把 Skill 链接填入研习社文章顶部
- [ ] 把 Skill 链接填入小红书文案

---

## 六、一键打包脚本

```bash
# 自动清理 + 打包成 zip
python scripts/package_skill.py
# 输出：dist/local-meeting-minutes-1.0.0.zip
```
