# AUTO 基准记录（2026-09-04）

这份记录用于复现当前开发机上的端侧性能。它不是参赛 Intel Core Ultra 设备的最终承诺值；现场展示前应在实际设备上重新执行同样命令并替换路演表格中的耗时。

## 环境

- OpenVINO Runtime：2025.4.1
- 可用插件：CPU、GPU
- 请求设备：`AUTO`
- 运行方式：常驻本地服务，命令行往返计时

## 结果

| 输入 | Runs | 冷启动 | 热调用 | 平均热调用 |
| --- | ---: | ---: | ---: | ---: |
| `examples/sample-sensitive.png` | 3 | 4239.88 ms | 592.74 / 605.51 / 572.54 ms | **590.26 ms** |
| `examples/sample-sensitive.pdf` | 3 | 3878.51 ms | 616.90 / 569.04 / 611.33 ms | **599.09 ms** |

## 复现命令

```powershell
powershell -ExecutionPolicy Bypass -File .\\scripts\\run.ps1 --devices --format json
powershell -ExecutionPolicy Bypass -File .\\scripts\\benchmark.ps1 -InputFile .\\examples\\sample-sensitive.png -Runs 3 -Device AUTO -Json
powershell -ExecutionPolicy Bypass -File .\\scripts\\benchmark.ps1 -InputFile .\\examples\\sample-sensitive.pdf -Runs 3 -Device AUTO -Json
```

## 解读

冷启动包含服务与 OCR 模型初始化；热调用复用常驻服务。`AUTO` 由 OpenVINO Runtime 选择本地插件，插件不可用时回退 CPU。性能会随处理器、页面尺寸、缓存状态和系统负载变化。
