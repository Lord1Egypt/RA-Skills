# SkillHub 下载后如何直接体验天正能力

结论：在 macOS 上，下载 `cad-file-reader 0.65.0` 后不需要再手工下载天正解析程序；随包已带 x86_64/arm64 共 8 个原生后端。首次运行只做两件自动动作：校验/修复后端可执行位、检查 Python 公共依赖；缺公共依赖时自动补齐，不上传图纸。

## 最短上手

```bash
python3 scripts/run_cad.py tch_bootstrap --quiet
python3 scripts/run_cad.py tch_semantic 图.dwg 输出目录
```

`输出目录` 内会得到：

- `wall.json` / `opening.json` / `dimension.json` / `multi.json`
- `review_summary.json`：分层状态、覆盖置信度、拒收汇总
- stdout：`TOTAL/DECODED/FAILED/覆盖%`，`multi` 另按对象类型统计

## 需要下载哪些程序

| 项目 | macOS SkillHub 包 | 自动行为 |
|---|---|---|
| Python 3.10+ | 用户机器需已有 | 未找到时明确失败 |
| 天正四通道后端 | 随包携带 8 个 | 首运行自动校验并修复可执行位 |
| ezdxf/ezdwg/fontTools 等公共依赖 | 完整包随包；轻量包可能缺 | `run_cad.py` 自动调用 `ensure_runtime.sh` 补齐，仅取公共依赖 |
| 天正软件/T3 导出 | 不需要 | 本通道直接解 DWG 内私有对象 |
| ODA/LibreDWG | 天正通道不需要 | 仅传统 DWG 转换路径需要 |

## 复核与回归

```bash
python3 scripts/run_cad.py tch_review_pack 输出目录 输出目录/review_pack
python3 scripts/run_cad.py tch_overlay 输出目录 输出目录/review_overlay.geojson
python3 scripts/run_cad.py tch_golden build --name 样本名 --run-dir 输出目录 --source 图.dwg --out golden.json
python3 scripts/run_cad.py tch_golden verify --golden golden.json --run-dir 输出目录 --require-version
python3 scripts/run_cad.py tch_bench 图.dwg bench_out --repeat 3
```

## 受控下载与平台边界

- `scripts/bin/remote.json` 是可选后端下载清单；为空时不联网下载后端。只有维护者填入官方 URL + SHA256 才会触发自动下载并校验。
- 当前原生后端仅 macOS x86_64/arm64。Win/Linux 缺对应 MiniDWG/MiniI18n 静态库，会明确失败，不静默降级。
- 加密壳 DWG、显示缓存为空的天正空壳图：文件本身无数据，任何自动下载都无法恢复。
