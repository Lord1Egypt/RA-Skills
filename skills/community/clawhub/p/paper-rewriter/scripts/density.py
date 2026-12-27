# -*- coding: utf-8 -*-
"""density — 密度信号阈值表（v5.31.0 自 hxt_core 拆出，重构二期·纯数据单一真源）。

DENSITY_THRESHOLDS 唯一定义点：hxt_core（scan 判定）与 calibrate.py（校准证据）
共同 import 本表——不存在第二处字面量。表结构：
  key: (stats 密度键, 触发下限, 最低命中数, 规模门槛 stats 键, 规模门槛值,
        计数键, 说明)
调整阈值流程见 references/calibration.md（改表 → calibrate 人稿必须仍不触发）。
"""

DENSITY_THRESHOLDS = {
    # key: (stats 密度键, 触发下限, 最低命中数, 规模门槛 stats 键, 规模门槛值, 说明)
    "en_dash":      ("em_dash_density", 5.0, 3, "words_en", 400, "em_dash_count",
                     "em-dash/千词 ≥5 且全文 ≥3 处（≥400 词启用；正常学术 <1）"),
    "en_paraopen":  ("para_open_ratio", 0.40, 3, None, None, "para_open_hits",
                     "框架化副词开头段落占比 ≥40% 且 ≥3 段（≥5 段启用）"),
    "zh_dash":      ("zh_dash_density", 4.0, 3, "zh_chars", 400, "zh_dash_count",
                     "「——」/千字 ≥4 且全文 ≥3 处（≥400 字启用；正常学术 <1）"),
    "zh_paraopen":  ("zh_para_open_ratio", 0.40, 3, None, None, "zh_para_open_hits",
                     "公式词开头段落占比 ≥40% 且 ≥3 段（≥5 段启用）"),
    "zh_aifreq":    ("zh_aifreq_density", 10.0, 3, "zh_chars", 400, "zh_aifreq_count",
                     "AI 高频软词/千字 ≥10 且 ≥3 处（≥400 字启用；单次出现属正当行文，堆叠才是信号）"),
    # v5.48.0 节奏均一（多样性信号，2026 检测研究方向）：uniform_signal 是
    # 0/1 型旗值（cv≤0.30 或中位带集中度≥0.65，≥8 句才计算），非密度——
    # 阈值 1.0 语义为「旗已立」。规模门槛在 scan() 内实现（zh≥400 字/en≥300 词），
    # calibrate 的语料文件均超门槛，故 --sweep/--coverage 口径与运行时一致。
    "uniformity":   ("uniform_signal", 1.0, 1, None, None, "uniform_signal",
                     "句长节奏均一旗（burstiness_cv≤0.30 或中位带集中度≥0.65；≥8 句才计算）"
                     "——运行时另有规模门槛 zh≥400 字/en≥300 词；人稿 cv≥0.36/带≤0.611（校准语料实测）"),
}
