#!/usr/bin/env python3
"""摄像头位置标定助手：确定 settings.json → trajectory.camera_positions。

为什么需要标定
--------------
轨迹渲染需要知道每个摄像头在平面图上的位置(x/y，归一化 0~1)和朝向
(fov_direction)，否则推算出的平面位置偏差很大。本脚本提供三种用法：

* 默认模式    打开 tkinter 窗口逐个摄像头标定：先点击「摄像头位置」，
              再点击「朝向参考点」（两点连线方向即 fov_direction）；
              ESC 跳过当前摄像头（保留原值），R 重做当前摄像头；
              全部完成后询问是否写回 settings.json。
* --no-gui    不打开窗口：生成标注了网格与现有相机位置的标定参考图
              (scripts/calibration.png)，按网格读数后手动修改 settings.json。
* --check     只打印当前配置与底图状态，不改动任何文件。

示例
----
python scripts/calibrate_positions.py --check
python scripts/calibrate_positions.py --no-gui
python scripts/calibrate_positions.py              # 交互标定
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import sys
from typing import Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from trajectory.trajectory_renderer import RenderConfig, TrajectoryRenderer  # noqa: E402

SETTINGS_PATH = os.path.join(HERE, "settings.json")
CALIBRATION_IMAGE = os.path.join(HERE, "calibration.png")

DEFAULT_FOV_ANGLE = 90.0
DEFAULT_COVERAGE_RADIUS = 0.12
_DIRECTION_MAP = {
    "east": 0.0, "southeast": 45.0, "south": 90.0, "southwest": 135.0,
    "west": 180.0, "northwest": 225.0, "north": 270.0, "northeast": 315.0,
}


# ---------------------------------------------------------------------------
# 配置读写
# ---------------------------------------------------------------------------
def load_settings(path: str = SETTINGS_PATH) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_settings(settings: dict, path: str = SETTINGS_PATH) -> None:
    """写回 settings.json（写前自动备份为 .bak，防止意外覆盖）。"""
    backup = path + ".bak"
    if os.path.exists(path):
        shutil.copyfile(path, backup)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"已写回: {path}")
    print(f"原文件已备份: {backup}")


def resolve_floor_plan(settings: dict) -> str:
    floor = str((settings.get("trajectory") or {}).get("floor_plan_image", "") or "")
    if floor and not os.path.isabs(floor):
        floor = os.path.join(HERE, floor)
    return floor


def build_renderer(settings: dict) -> TrajectoryRenderer:
    traj = settings.get("trajectory") or {}
    size = traj.get("render_size", [1200, 900])
    try:
        size = (int(size[0]), int(size[1]))
    except (TypeError, ValueError, IndexError):
        size = (1200, 900)
    return TrajectoryRenderer(resolve_floor_plan(settings), RenderConfig(output_size=size))


def camera_ids(settings: dict) -> List[str]:
    ids = []
    for cam in settings.get("cameras", []) or []:
        if isinstance(cam, dict) and cam.get("id"):
            ids.append(str(cam["id"]))
    return ids


def _dir_to_angle(value) -> float:
    """fov_direction 支持方向名("east")或角度数字，统一转角度。"""
    if isinstance(value, str):
        return _DIRECTION_MAP.get(value.strip().lower(), 0.0)
    try:
        return float(value) % 360.0
    except (TypeError, ValueError):
        return 0.0


def current_positions(settings: dict, cams: List[str]) -> Dict[str, dict]:
    """读取现有 camera_positions；未标定的摄像头给均匀默认位置（仅作交互起点）。"""
    raw = (settings.get("trajectory") or {}).get("camera_positions") or {}
    positions: Dict[str, dict] = {}
    n = max(len(cams), 1)
    for i, cid in enumerate(cams):
        entry = raw.get(cid) if isinstance(raw, dict) else None
        if isinstance(entry, dict) and "x" in entry and "y" in entry:
            positions[cid] = {
                "x": float(entry.get("x", 0.5)),
                "y": float(entry.get("y", 0.5)),
                "fov_direction": _dir_to_angle(entry.get("fov_direction", 0)),
                "fov_angle": _safe_float(entry.get("fov_angle"), DEFAULT_FOV_ANGLE),
                "coverage_radius": _safe_float(entry.get("coverage_radius"), DEFAULT_COVERAGE_RADIUS),
                "calibrated": True,
            }
        else:
            positions[cid] = {
                "x": round((i + 1) / (n + 1), 3),
                "y": 0.5,
                "fov_direction": 0.0,
                "fov_angle": DEFAULT_FOV_ANGLE,
                "coverage_radius": DEFAULT_COVERAGE_RADIUS,
                "calibrated": False,
            }
    return positions


def _safe_float(value, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def apply_positions(settings: dict, done: Dict[str, dict]) -> dict:
    """把标定结果写入 settings（只更新 x/y/fov_direction，其余字段保留）。"""
    traj = settings.setdefault("trajectory", {})
    cp = traj.setdefault("camera_positions", {})
    for cid, pos in done.items():
        entry = dict(cp.get(cid) or {})
        entry["x"] = round(float(pos["x"]), 4)
        entry["y"] = round(float(pos["y"]), 4)
        entry["fov_direction"] = round(float(pos["fov_direction"]), 1)
        entry.setdefault("fov_angle", int(DEFAULT_FOV_ANGLE))
        entry.setdefault("coverage_radius", DEFAULT_COVERAGE_RADIUS)
        cp[cid] = entry
    return settings


# ---------------------------------------------------------------------------
# 状态打印 / 非交互模式
# ---------------------------------------------------------------------------
def print_status(settings: dict, cams: List[str], positions: Dict[str, dict]) -> None:
    floor = resolve_floor_plan(settings)
    floor_exists = bool(floor) and os.path.exists(floor)
    print("=== 摄像头位置标定状态 ===")
    if floor:
        state = "存在" if floor_exists else "不存在 → 渲染时将自动使用网格占位图"
        print(f"底图: {floor} [{state}]")
    else:
        print("底图: 未配置（trajectory.floor_plan_image 为空）")
    if not cams:
        print("摄像头: 未配置（settings.json → cameras）")
        return
    print("摄像头位置（归一化 0~1）:")
    for cid in cams:
        p = positions.get(cid) or {}
        if p.get("calibrated"):
            print(f"  {cid:<12} x={p['x']:.3f}  y={p['y']:.3f}  "
                  f"dir={p['fov_direction']:.0f}°  fov={p['fov_angle']:.0f}°  "
                  f"r={p['coverage_radius']:.2f}")
        else:
            print(f"  {cid:<12} 未标定（轨迹将按默认位置估算，建议运行本脚本标定）")
    if not floor_exists:
        print("\n提示: 没有平面图也可先用网格占位图标定；或把户型图放入 scripts/ 后重跑。")


def print_manual_guide(settings: dict, cams: List[str], positions: Dict[str, dict],
                       image_path: str) -> None:
    print(f"\n标定参考图已生成: {image_path}")
    print("图中已叠加 0.1 间隔的归一化坐标网格（x 向右、y 向下），打开图片即可按网格读数。")
    print("\n当前 camera_positions（在图上位置估算后，手动修改 settings.json）:")
    print_status(settings, cams, positions)
    print("\nsettings.json 中每项格式: {\"x\": 0.18, \"y\": 0.22, \"fov_direction\": 45, "
          "\"fov_angle\": 90, \"coverage_radius\": 0.12}")
    print("fov_direction 可写角度(0=右,90=下,180=左,270=上)或方向名(east/southeast/...)。")


# ---------------------------------------------------------------------------
# tkinter 交互标定
# ---------------------------------------------------------------------------
def run_gui(
    settings: dict,
    renderer: TrajectoryRenderer,
    cams: List[str],
    positions: Dict[str, dict],
    auto_yes: bool,
) -> Optional[Tuple[Dict[str, dict], bool]]:
    """打开 tkinter 标定窗口。

    Returns
    -------
    (done, write_back) : 已标定的 {cam_id: pos} 及是否写回；
    None 表示无法使用 GUI（调用方应回退 --no-gui 模式）。
    """
    try:
        import tkinter as tk
        from tkinter import messagebox
        from PIL import ImageTk
    except Exception as exc:
        print(f"无法加载 GUI 依赖（{exc}），回退到图形参考模式")
        return None

    if not cams:
        print("settings.json 未配置任何摄像头，无可标定对象")
        return None

    try:
        root = tk.Tk()
    except Exception as exc:
        print(f"无法打开图形窗口（{exc}），回退到图形参考模式")
        return None

    cfg = renderer.config
    base_w, base_h = cfg.output_size
    scale = min(960.0 / base_w, 680.0 / base_h, 1.0)
    disp_w, disp_h = int(base_w * scale), int(base_h * scale)

    class _App:
        def __init__(self):
            self.order = cams
            self.backup = {cid: dict(positions[cid]) for cid in cams}
            self.work = {cid: dict(positions[cid]) for cid in cams}
            self.done: Dict[str, dict] = {}
            self.idx = 0
            self.state = "position"   # position → direction
            self.finished = False
            self.write_back = False

            root.title("摄像头位置标定 — 点击设置位置，再点击设置朝向（ESC 跳过 / R 重做）")
            # 背景：底图 + 网格（不画相机，相机标记由 canvas 动态绘制）
            bg = renderer.render_calibration({}).resize((disp_w, disp_h))
            self.bg_photo = ImageTk.PhotoImage(bg)
            self.canvas = tk.Canvas(root, width=disp_w, height=disp_h, cursor="crosshair")
            self.canvas.pack()
            self.canvas.create_image(0, 0, anchor="nw", image=self.bg_photo)
            self.status = tk.Label(root, text="", font=("Microsoft YaHei", 11), pady=6)
            self.status.pack(fill="x")
            self.canvas.bind("<Button-1>", self._on_click)
            root.bind("<Escape>", self._on_skip)
            root.bind("<r>", self._on_redo)
            root.bind("<R>", self._on_redo)
            self._redraw()

        # ---------------- 坐标换算 ----------------
        def _px(self, nx: float, ny: float) -> Tuple[float, float]:
            draw_w = base_w - 2 * cfg.padding
            draw_h = base_h - 2 * cfg.padding
            x = cfg.padding + nx * draw_w
            y = cfg.padding + ny * draw_h
            return x * scale, y * scale

        def _norm(self, disp_x: float, disp_y: float) -> Tuple[float, float]:
            ox, oy = disp_x / scale, disp_y / scale
            draw_w = base_w - 2 * cfg.padding
            draw_h = base_h - 2 * cfg.padding
            nx = (ox - cfg.padding) / draw_w
            ny = (oy - cfg.padding) / draw_h
            return max(0.0, min(1.0, nx)), max(0.0, min(1.0, ny))

        # ---------------- 绘制 ----------------
        def _draw_camera(self, cid: str, pos: dict, color: str) -> None:
            x, y = self._px(pos["x"], pos["y"])
            aa = math.radians(pos.get("fov_direction", 0.0))
            ex = x + 24 * math.cos(aa)
            ey = y + 24 * math.sin(aa)
            self.canvas.create_line(x, y, ex, ey, fill=color, width=2, tags="marker")
            r = 6
            self.canvas.create_oval(x - r, y - r, x + r, y + r,
                                    fill=color, outline="white", width=1, tags="marker")
            self.canvas.create_text(x + 10, y - 12, text=cid, anchor="w",
                                    fill=color, font=("Microsoft YaHei", 10, "bold"),
                                    tags="marker")

        def _redraw(self) -> None:
            self.canvas.delete("marker")
            for cid in self.order:
                pos = self.work[cid]
                if cid in self.done:
                    color = "#2ECC71"           # 已完成（绿）
                elif not self.finished and cid == self.order[self.idx]:
                    color = "#E74C3C"           # 当前（红）
                elif self.backup[cid].get("calibrated"):
                    color = "#3498DB"           # 原有标定（蓝）
                else:
                    color = "#AAAAAA"           # 未标定（灰）
                self._draw_camera(cid, pos, color)
            if self.finished:
                self.status.config(text="标定完成")
                return
            cid = self.order[self.idx]
            step = "点击设置摄像头位置" if self.state == "position" else "点击设置朝向参考点"
            self.status.config(
                text=f"({self.idx + 1}/{len(self.order)})  {cid}  —  {step}"
                     f"    [ESC 跳过 / R 重做]"
            )

        # ---------------- 交互 ----------------
        def _on_click(self, event) -> None:
            if self.finished:
                return
            nx, ny = self._norm(event.x, event.y)
            cid = self.order[self.idx]
            if self.state == "position":
                self.work[cid]["x"] = round(nx, 4)
                self.work[cid]["y"] = round(ny, 4)
                self.state = "direction"
            else:
                dx = nx - self.work[cid]["x"]
                dy = ny - self.work[cid]["y"]
                if abs(dx) < 1e-6 and abs(dy) < 1e-6:
                    return  # 同一点：忽略，等待更明确的朝向
                self.work[cid]["fov_direction"] = round(math.degrees(math.atan2(dy, dx)) % 360.0, 1)
                self.done[cid] = dict(self.work[cid])
                self._next()
                return
            self._redraw()

        def _on_skip(self, event=None) -> None:
            if self.finished:
                return
            cid = self.order[self.idx]
            self.work[cid] = dict(self.backup[cid])  # 保留原值
            self._next()

        def _on_redo(self, event=None) -> None:
            if self.finished:
                return
            cid = self.order[self.idx]
            self.work[cid] = dict(self.backup[cid])
            self.state = "position"
            self._redraw()

        def _next(self) -> None:
            self.idx += 1
            self.state = "position"
            if self.idx >= len(self.order):
                self._finish()
            else:
                self._redraw()

        def _finish(self) -> None:
            self.finished = True
            self._redraw()
            if not self.done:
                messagebox.showinfo("标定", "未标定任何摄像头（全部跳过）。")
                root.destroy()
                return
            lines = [
                f"{cid}: x={p['x']:.3f}  y={p['y']:.3f}  dir={p['fov_direction']:.0f}°"
                for cid, p in self.done.items()
            ]
            if auto_yes:
                self.write_back = True
            else:
                self.write_back = messagebox.askyesno(
                    "写回配置",
                    "是否将标定结果写回 settings.json？\n\n" + "\n".join(lines),
                )
            root.destroy()

    app = _App()
    root.mainloop()
    if not app.done:
        return None
    return app.done, app.write_back


# ---------------------------------------------------------------------------
# 主入口
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(description="摄像头位置标定助手（multi-tracker）")
    parser.add_argument("--check", action="store_true", help="只打印当前配置与底图状态")
    parser.add_argument("--no-gui", action="store_true", help="不打开窗口，只生成标定参考图")
    parser.add_argument("--yes", action="store_true", help="标定完成后直接写回 settings.json")
    parser.add_argument("--settings", default=SETTINGS_PATH, help="settings.json 路径")
    parser.add_argument("--output", default=CALIBRATION_IMAGE,
                        help="标定参考图输出路径（默认 scripts/calibration.png）")
    args = parser.parse_args()

    if not os.path.exists(args.settings):
        print(f"找不到配置文件: {args.settings}")
        return 2

    try:
        settings = load_settings(args.settings)
    except json.JSONDecodeError as exc:
        print(f"settings.json 不是合法 JSON: 第 {exc.lineno} 行第 {exc.colno} 列 — {exc.msg}")
        return 2

    cams = camera_ids(settings)
    positions = current_positions(settings, cams)

    if args.check:
        print_status(settings, cams, positions)
        return 0

    renderer = build_renderer(settings)

    if args.no_gui:
        renderer.render_calibration(positions, args.output)
        print_manual_guide(settings, cams, positions, args.output)
        return 0

    result = run_gui(settings, renderer, cams, positions, args.yes)
    if result is None:
        # 无 GUI 或全部跳过：回退到图形参考模式
        renderer.render_calibration(positions, args.output)
        print_manual_guide(settings, cams, positions, args.output)
        return 0

    done, write_back = result
    # 生成标定后的参考图（合并既有 + 新标定值）
    display = {cid: dict(p) for cid, p in positions.items()}
    for cid, p in done.items():
        display[cid] = dict(p)
    renderer.render_calibration(display, args.output)
    print(f"\n标定完成，参考图: {args.output}")
    for cid, p in done.items():
        print(f"  {cid}: x={p['x']:.3f}  y={p['y']:.3f}  dir={p['fov_direction']:.0f}°")

    if write_back:
        fresh = load_settings(args.settings)  # 重新读取，避免覆盖期间的外部修改
        apply_positions(fresh, done)
        save_settings(fresh, args.settings)
    else:
        print("未写回 settings.json。确认参考图无误后，可重跑本脚本选择写回，或手动复制上述数值。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
