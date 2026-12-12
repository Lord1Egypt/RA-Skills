# VERIFICATION-selftest · cad-file-reader 0.62.2

本文件记录 0.62.2 发布候选在 2026-12-10 的本地回归结果。发布包不包含真实图纸、项目路径、图号或客户信息。

## 已验证

- pytest：`364 passed, 2 skipped, 1 xfailed, 61 subtests passed`，EXIT 0。
- 统一自检 `scripts/self_test.py`：8 步中 7 步通过、1 步跳过、0 失败；退出码 0，`verified_state=PARTIAL`。
- `doctor`：本机 DXF/DWG/PDF 矢量/PDF OCR/测量/qto 联动可用，状态 `ok`。
- schema、样例 DXF、坏文件不变量、环境探测矩阵、ODA 缓存闸门均通过。
- `cad_scan` 样例：`text_total=2`、`layers=3`、契约错误 0。
- SkillHub 轻量包：197 个条目，保留 13 个下游直接调用的 `.sh` 入口，不含平台拒收的 `.cmd`。
- manifest `scripts` 逐项与包内实物核对；包内文档中的 `.sh` 命令统一改写为 `run_cad.py` 入口。

## 未验证

- `real_dwg_regression`：未提供真实图纸 manifest，按设计跳过；因此不能宣称“真实大图已回归”。
- 本次未上传 SkillHub、未部署生产服务、未修改 canonical 技能目录。

## 复跑命令

```bash
python3 -m pytest -q scripts/tests
python3 scripts/self_test.py --out-dir /tmp/cad-selftest
python3 tools/build_skillhub_pack.py --zip-out /tmp/cad-file-reader-0.62.2.zip
```
