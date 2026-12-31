# 天正多类对象语义补充通道（tch_semantic）

> 本文档由 SKILL.md 0.76.0 瘦身外移；SKILL.md 保留入口指针。

`cad_tch` 只做判定（是否天正图、是否需要 T3）。当判定为天正对象图但桥接器读不到语义时，可用本补充通道直接解天正对象语义，无需先转 T3：

```bash
python3 scripts/run_cad.py tch_semantic 图.dwg 输出目录
# 产出 wall.json / opening.json / dimension.json / multi.json（对应 *-semantic-v1 契约）
```

- 输出字段含 `schema`/`parsed_by`/`semantic_coverage`/`review_required`/`reason_codes`/`items`/`failures`；`items` 默认只写前 200 条样本，全量计数看 stdout 的 `TOTAL/DECODED/FAILED`。另出 `review_summary.json`（分层/置信度）；`tch_review_pack`、`tch_overlay`、`tch_golden` 分别做拒收审计、复核覆盖层与回归校验。
- SkillHub 开箱：macOS 后端随包，首次运行自动校验执行位；公共 Python 依赖缺失时自动补齐。下载到图即可跑，详见 `docs/first-run-tiansheng.md`。
- 四个后端：墙（起终点/左右宽/厚度/**高度**/长度/角度/材质/洞口数）、洞口（位置/宽/高/厚/类型/门型号，含组合门窗子件）、尺寸标注（位置/方向/偏移/各段长度/弧半径/替代文字/比例）、多类对象 `multi`（柱/文字/多行文字/房间/标高/坐标/箭头/矩形/老虎窗/风管/楼梯/管道/幕墙，按 `by_type` 分类型统计，字段为各解码器真实回填值）。真图实测（2026-12-14）：A8 墙 100%/洞口 96.59%/尺寸 99.52%/多类 100%；A4 墙 99.94%/洞口 99.96%/尺寸 99.37%/多类 99.94%；车库 t8 墙 98.76%/洞口 100%/尺寸 98.85%/多类 99.88%；单图约 1–2 秒。文字对齐码/坐标朝向位/楼梯剖切显示位、墙 flags 高位显示位等纯显示属性已按「保留原值、不拒收几何」处理；房间明文 T20 布局（首字节5，520bit 步长轮廓）、组合门窗子件头变体（37/39 位）、墙头 raw=512/516 变体已兼容。
- **边界**：`review_required=true` 表示结果需人工复核（尚未与天正原生 T3 导出逐项真值对照）；零长度退化墙、点数不足 3 的退化房间、带形洞口仍按「宁缺毋错」拒收并给出 `reason_codes`；加密图、显示缓存为空的天正空壳图仍不支持；仅提供本机 macOS x86_64/arm64 后端，其他平台会明确失败而非静默出错。
