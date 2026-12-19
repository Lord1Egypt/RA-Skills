"""确定性检测原子包：8 个单检 + detect.run。"""

from __future__ import annotations

from . import audio, black, cuts, freeze, motion, quality, runner, stability, transitions

ATOMS: dict[str, object] = {
    "cuts": cuts,
    "transitions": transitions,
    "stability": stability,
    "quality": quality,
    "black": black,
    "freeze": freeze,
    "audio": audio,
    "motion": motion,
    "run": runner,
}
