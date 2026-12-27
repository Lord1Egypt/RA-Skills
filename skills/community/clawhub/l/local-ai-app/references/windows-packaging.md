# Windows 便携包

| 现有分发方式 | 优先检查 |
| --- | --- |
| conda-pack 或嵌入式 Python | 解释器、DLL 搜索路径、重定位、用户站点包污染、是否能从新目录启动 |
| PyInstaller | spec 的数据、动态导入、包元数据、原生库、静态页面、冻结后资源根目录 |

依赖重且动态加载多时可先试可重定位环境。追求独立启动文件时，先用 onedir 验证，再测单文件解压开销。保留已可靠工作的方案。

1. 在带空格的新目录解压可信归档，记录初始标记。仅为测试子进程设置不存在的 PYTHONHOME 和 PYTHONPATH，将 PATH 缩到 Windows 和 System32，监控启动日志、端口与退出。用真实批处理或 exe 启动。保留系统必要环境变量。
2. conda-unpack 早于应用解释器运行。批处理在 setlocal 后先清除上述两个 Python 变量、设置 PYTHONNOUSERSITE=1，补齐随包 DLL 路径，重定位成功后才写完成标记。主程序用 python.exe -E -s，重启确认不会重复初始化。
3. 具备独立解释器时，在与启动器相同的 DLL 环境运行下例。变量分别为解压根和技能绝对目录。按项目依赖调整模块。脚本会执行导入，只用于可信环境和有文件的模块，检查解释器与模块的真实路径。冻结 exe 直接走业务测试。

```powershell
& "$root/runtime/python.exe" -I -B "$skill/scripts/check_environment.py" "$root/runtime" chardet fastapi torch
```

4. 将安装清单、锁文件、打包裁剪规则与实际导入对照。字幕工具还需用 GBK、CP1252 样本核对解码结果，含歧义输入的可操作提示。媒体工具从包内绝对路径运行 ffmpeg 和 ffprobe，记录版本、来源、摘要与许可文件，用真实输出做探测和解码。
5. 若开发正常而冻结失败，对比包内的模型配置、推理后端标记和 DLL 加载路径，禁用开发环境的后端覆盖。确认无全局 Python、Node 或 FFmpeg 依赖。空格路径不能替代非 ASCII 路径或干净机器测试。
