# 发布与重试

从目标提交和构建矩阵独立列出用户下载文件，核对标签、前后端版本、资产名、说明及历史链接。按产品映射后端与变体，勿假定 onnx 一定对应 CPU。

PowerShell 中 $skill 指向技能目录，$stage 只放资产和全部校验清单。目录外的 expected.json 是 UTF-8 文件名数组，含所有变体、001 至末卷及合并脚本，不含校验清单。省略 `--expected` 时无法发现资产与摘要同时缺项。

```powershell
python "$skill/scripts/verify_release.py" "$stage" SHA256SUMS-cpu.txt SHA256SUMS-cuda.txt --expected expected.json
python "$skill/scripts/verify_package.py" "$stage/app-v1.0.0-cpu-win-x64.zip" "app/Start App.bat" app/runtime/python.exe app/frontend/dist/index.html
```

- 核实发布源，摘要不能排除文件和清单同时被替换。审阅后在独立目录运行合并脚本，确认目标文件名。第二步只查可信完整 ZIP，内部路径区分大小写，先核资源预算。CRC 通过不能证明可安全解压。
- CI 沿用原构建提交的规则。重试核对仓库、工作流、事件、标签指向和提交，确认构建矩阵成功，勿混用其他运行的产物。先验后传，回读远端摘要，已正式发布的资产不得改动。
- 先退出测试进程，核实绝对路径并排除链接和重解析点。只清理自建临时目录，保留原包、旧构建、模型、环境与用户输出。
