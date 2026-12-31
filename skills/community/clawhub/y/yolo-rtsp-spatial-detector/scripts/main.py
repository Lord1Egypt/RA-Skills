"""主流程 / CLI：接入 RTSP -> 逐帧推理 -> 按场景判定空间关系 -> 触发截图推下游。

用法示例
--------
  # 用 settings.json 里的 rtsp_url 跑
  python main.py

  # 临时覆盖 RTSP 地址
  python main.py --rtsp "rtsp://user:pass@192.168.1.64:554/stream"

  # 用本地摄像头(索引0)或视频文件调试
  python main.py --source 0
  python main.py --source demo.mp4

  # 跳帧（每 3 帧处理 1 帧，提升实时性）
  python main.py --frame-skip 2

  # 显示预览窗口
  python main.py --show

  # 打印当前模型的能力表（能认出哪些类），便于配置 scenario
  python main.py --list-classes

  # 临时把所有 on_top 场景的表面区域比例调成 0.5
  python main.py --surface-ratio 0.5

可调参数都写在 settings.json 里；命令行参数会覆盖对应的 settings 项。
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from collections import defaultdict

import cv2
import numpy as np

from spatial_detector import DetectConfig, YoloDetector, draw_boxes, draw_relation
from downstream import (
    TriggerEvent,
    FileSink,
    HttpSink,
    CallableSink,
    CompositeSink,
)
from model_catalog import build_model_profile
from scenario import build_scenarios
from hud import HudState, draw_hud
from vision_review import VisionReviewer, ReviewConfig
from preview import MjpegServer
from source_hints import mask_source, describe_source_problem

# RTSP 读超时兜底：摄像头断电/拔线时 FFMPEG 会长时间阻塞在 read()，进程表现为
# 「假死」。默认强制 TCP 并加 5 秒 I/O 超时（微秒，现代 FFMPEG 的 timeout 选项，
# stimeout 已废弃）；用户若已自行设置 OPENCV_FFMPEG_CAPTURE_OPTIONS 则不覆盖。
os.environ.setdefault(
    "OPENCV_FFMPEG_CAPTURE_OPTIONS",
    "rtsp_transport;tcp|timeout;5000000",
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("main")

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SETTINGS = os.path.join(HERE, "settings.json")

# RTSP 断流重连的最大退避间隔（秒）
RECONNECT_MAX_DELAY = 30.0


def load_settings(path: str) -> dict:
    """读取 settings.json。

    文件不存在返回空 dict（由命令行/默认值兜底）；JSON 语法或编码错误时给出
    可读提示（含行号与常见原因）并以退出码 2 结束，避免裸异常栈让用户无从下手。
    """
    if not path or not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as exc:
        logger.error("settings.json 解析失败: %s", path)
        logger.error("  语法错误: %s（第 %d 行第 %d 列）", exc.msg, exc.lineno, exc.colno)
        lines = exc.doc.splitlines() if exc.doc else []
        if 0 < exc.lineno <= len(lines):
            snippet = lines[exc.lineno - 1].strip()
            if len(snippet) > 100:
                snippet = snippet[:100] + "..."
            logger.error("  该行内容: %s", snippet)
        logger.error("  常见原因：多余逗号、缺少引号/括号，或混入了 // 或 # 注释（JSON 不支持注释）。")
        logger.error("  修复方法：把文件内容粘贴到任意 JSON 校验工具定位；或对照技能自带示例恢复格式。")
        raise SystemExit(2)
    except UnicodeDecodeError as exc:
        logger.error("settings.json 编码错误: %s（必须是 UTF-8 编码，常见于被记事本按 ANSI 保存）", path)
        logger.error("  %s", exc)
        raise SystemExit(2)
    except OSError as exc:
        logger.error("settings.json 读取失败: %s（%s）", path, exc)
        raise SystemExit(2)


def resolve_model_path(model_path: str) -> str:
    """解析模型路径：相对路径优先锚定到本文件（settings.json）所在目录。

    权重文件不随 Skill 分发，规约落点为 scripts/ 目录（setup_model.py、
    ultralytics 内置机制与 ONNX 导出产物都以此为落盘位置），
    同时兼容用户手动放在工作目录：
    1) 空值或绝对路径 -> 原样返回；
    2) scripts/ 目录下存在 -> 用该路径（规约位置）；
    3) 当前工作目录存在 -> 用工作目录路径（兼容手动放置）；
    4) 都不存在 -> 返回 scripts/ 下的规约路径（缺失提示与自动获取落点以它为准）。
    """
    if not model_path or os.path.isabs(model_path):
        return model_path
    here_path = os.path.join(HERE, model_path)
    if os.path.exists(here_path):
        return here_path
    if os.path.exists(model_path):
        return model_path
    return here_path


def build_detector(settings: dict, cfg: DetectConfig, profile):
    """按 backend 配置构建检测器（ultralytics / ONNX+onnxruntime）。

    backend 取值："auto"（默认，按 model_path 后缀识别）| "ultralytics" | "onnx"。
    .onnx 权重永远走 ONNX 后端（torch 无法加载它）；.pt 默认走 ultralytics。
    ONNX 后端不依赖 torch/ultralytics，部署机只需 opencv-python + numpy
    + onnxruntime（合计 ~70MB 下载）。
    """
    backend = str(settings.get("backend", "auto")).lower()
    is_onnx_file = str(cfg.model_path).lower().endswith(".onnx")
    if backend == "onnx":
        if not is_onnx_file:
            logger.warning("backend=onnx 但 model_path 不是 .onnx: %s", cfg.model_path)
        from onnx_detector import OnnxDetector

        return OnnxDetector(cfg, profile=profile)
    if backend == "auto" and is_onnx_file:
        from onnx_detector import OnnxDetector

        return OnnxDetector(cfg, profile=profile)
    from spatial_detector import YoloDetector

    return YoloDetector(cfg, profile=profile)


def open_capture(source, buffer_size: int = 2):
    """打开视频源。RTSP 建议把 CAP_PROP_BUFFERSIZE 调小，避免帧堆积导致高延迟。"""
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        raise RuntimeError(f"无法打开视频源: {source}")
    if isinstance(source, str) and source.lower().startswith("rtsp"):
        cap.set(cv2.CAP_PROP_BUFFERSIZE, buffer_size)
    return cap


def run(settings: dict, show: bool = False, mjpeg_port: int = 0) -> None:
    source = settings.get("rtsp_url", "")
    frame_skip = int(settings.get("frame_skip", 0))
    save_cooldown = float(settings.get("save_cooldown", 10.0))
    buffer_size = int(settings.get("buffer_size", 2))
    output_dir = settings.get("output_dir", os.path.join(HERE, "captures"))
    default_surface_ratio = settings.get("surface_ratio")  # settings 顶层也可给默认
    alert_hold = float(settings.get("alert_hold", 3.0))  # 触发后告警在 HUD 上保留的秒数

    profile = build_model_profile(settings)
    scenarios = build_scenarios(settings, profile, default_surface_ratio=default_surface_ratio)
    if not scenarios:
        logger.error("没有任何可用的 scenario，请检查 settings.json 的 scenarios 配置。")
        return

    logger.info("模型能力表: %s（共 %d 类）", profile.name, len(profile.class_names))
    for sc in scenarios:
        logger.info(
            "已加载场景 [%s]: %s -> %s (%s)",
            sc.name, sc.subject_label(profile), sc.surface_label(profile), sc.relationship,
        )

    model_path = resolve_model_path(settings.get("model_path", "yolo26n.pt"))
    if not os.path.exists(model_path):
        if str(model_path).lower().endswith(".onnx"):
            logger.warning(
                "ONNX 模型不存在(%s)：运行 python scripts/setup_model.py --onnx 可从校验过的 .pt 本地导出并校验语义指纹",
                model_path,
            )
        else:
            logger.info(
                "模型权重不存在(%s)：将被 ultralytics 内置机制自动获取；离线环境请先运行 python scripts/setup_model.py",
                model_path,
            )
    cfg = DetectConfig(
        model_path=model_path,
        conf_threshold=float(settings.get("conf_threshold", 0.30)),
        iou_threshold=float(settings.get("iou_threshold", 0.45)),
        device=settings.get("device", ""),
        input_size=int(settings.get("input_size", 640)),
    )
    detector = build_detector(settings, cfg, profile)

    # 预热：用一张空帧跑一次，避免首帧推理拖慢实时流
    try:
        detector.detect(np.zeros((480, 640, 3), dtype=np.uint8))
    except Exception as exc:
        logger.warning("模型预热跳过: %s", exc)

    # 组装下游 Sink：文件落盘（带标注）始终开启；若配置了 HTTP 地址则追加推送
    composite = CompositeSink()
    composite.add(FileSink(output_dir, save_annotated=True, draw_fn=draw_relation))
    http_url = settings.get("downstream_http_url", "")
    if http_url:
        composite.add(HttpSink(http_url))

    # 截图队列：粗检触发即落盘到 pending/，等 Agent 读取做精判
    reviewer = VisionReviewer(output_dir, ReviewConfig.from_settings(settings))

    # 可选的 MJPEG 直播（浏览器 / VLC 都能看带标注的画面）
    mjpeg = None
    if mjpeg_port:
        mjpeg = MjpegServer(port=mjpeg_port)
        logger.info("MJPEG 预览地址（带 HUD 的检测画面）: %s", mjpeg.start())

    try:
        cap = open_capture(source, buffer_size)
    except RuntimeError as exc:
        logger.error("无法打开视频源: %s（%s）", mask_source(source), exc)
        for line in describe_source_problem(source).splitlines():
            logger.error("  %s", line)
        return
    fail_streak = 0
    last_save: "dict[str, float]" = defaultdict(float)
    frame_idx = 0
    reconnect_delay = 1.0

    hud = HudState(scenario_count=len(scenarios))
    fps_t0, fps_count = time.time(), 0
    last_alert_at = 0.0
    total_triggers = 0

    try:
        while True:
            if cap is not None:
                ok, frame = cap.read()
            else:
                ok, frame = False, None
            if not ok:
                # 断流：退避重连；首次失败给出原因归因（网络探测 + 排查建议）
                fail_streak += 1
                hud.streaming = False
                if cap is not None:
                    cap.release()
                if fail_streak == 1:
                    logger.warning("视频流读取失败，将自动重连: %s", mask_source(source))
                    for line in describe_source_problem(source).splitlines():
                        logger.warning("  %s", line)
                elif fail_streak % 10 == 0:
                    logger.warning(
                        "视频流仍未恢复（已重试 %d 次，当前间隔 %.0f 秒），继续重连中...",
                        fail_streak, reconnect_delay,
                    )
                time.sleep(reconnect_delay)
                reconnect_delay = min(reconnect_delay * 1.5, RECONNECT_MAX_DELAY)
                try:
                    cap = open_capture(source, buffer_size)
                except RuntimeError as exc:
                    logger.debug("重连失败: %s", exc)
                    cap = None
                continue

            fail_streak = 0
            reconnect_delay = 1.0
            hud.streaming = True
            frame_idx += 1
            fps_count += 1
            if frame_skip and frame_idx % (frame_skip + 1) != 0:
                continue

            now = time.time()
            if now - fps_t0 >= 0.5:
                hud.fps = fps_count / (now - fps_t0)
                fps_t0, fps_count = now, 0

            boxes = detector.detect(frame)
            relations = detector.detect_relations(boxes, scenarios)
            triggered = [r for r in relations if r.on]

            # 每个场景取置信度最高的触发主体，并按该场景冷却去抖
            best_per_scenario: "dict[str, SpatialRelation]" = {}
            for r in triggered:
                cur = best_per_scenario.get(r.scenario)
                if cur is None or r.subject.conf > cur.subject.conf:
                    best_per_scenario[r.scenario] = r

            for sc_name, rel in best_per_scenario.items():
                cd = _cooldown_for(sc_name, scenarios, save_cooldown)
                if now - last_save[sc_name] >= cd:
                    last_save[sc_name] = now
                    total_triggers += 1
                    event = TriggerEvent(relation=rel, frame=frame.copy())
                    composite.emit(event)
                    logger.info(
                        "触发[%s]: %s 在 %s 上 (conf=%.2f)",
                        sc_name, rel.subject.label, rel.surface.label, rel.subject.conf,
                    )

                    # 带标注的帧（红框主体 / 蓝框承载面）存入 pending/ 供 Agent 精判
                    try:
                        ann = draw_boxes(draw_relation(frame.copy(), rel), boxes)
                    except Exception:
                        ann = frame.copy()
                    reviewer.submit(
                        ann,
                        {
                            "scenario": sc_name,
                            "relationship": rel.relationship,
                            "subject": rel.subject.label,
                            "subject_conf": round(rel.subject.conf, 3),
                            "surface": rel.surface.label,
                            "suspicious": True,
                        },
                    )
                    hud.last_capture = os.path.basename(event.image_path or "")

            # 命中后告警在 HUD 上保留 alert_hold 秒，避免一闪而过看不清
            if triggered:
                last_alert_at = now
                top = max(best_per_scenario.values(), key=lambda r: r.subject.conf)
                hud.alert = True
                hud.scenario = top.scenario
                hud.subject = top.subject.label
                hud.surface = top.surface.label
                hud.conf = top.subject.conf
            hud.alert = (time.time() - last_alert_at) < alert_hold
            hud.total_triggers = total_triggers
            hud.llm_status = reviewer.poll_status()

            if show or mjpeg:
                vis = draw_boxes(frame, boxes)
                for r in triggered:
                    vis = draw_relation(vis, r)
                vis = draw_hud(vis, hud)  # 左上角状态提示
                if mjpeg:
                    mjpeg.update(vis)
                if show:
                    try:
                        cv2.imshow("spatial_detector", vis)
                        if cv2.waitKey(1) & 0xFF == ord("q"):
                            logger.info("用户中断")
                            break
                    except cv2.error as exc:
                        # 无桌面会话（服务/远程上下文）时 imshow 会抛错：降级只走 MJPEG
                        logger.warning("无法打开预览窗口，已自动改用 MJPEG 输出: %s", exc)
                        show = False
    finally:
        cap.release()
        if mjpeg:
            mjpeg.stop()
        if show:
            cv2.destroyAllWindows()


def _cooldown_for(scenario_name: str, scenarios, global_cd: float) -> float:
    for sc in scenarios:
        if sc.name == scenario_name:
            return sc.cooldown if sc.cooldown > 0 else global_cd
    return global_cd


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="RTSP 通用空间关系检测（基于模型能力表 + 场景规则）")
    p.add_argument("--settings", default=DEFAULT_SETTINGS, help="settings.json 路径")
    p.add_argument("--source", default=None, help="覆盖视频源: rtsp://... | 摄像头索引 | 视频文件")
    p.add_argument("--rtsp", default=None, help="覆盖 RTSP 地址")
    p.add_argument("--frame-skip", type=int, default=None, help="每 N 帧处理 1 帧 (0=不跳)")
    p.add_argument("--model", default=None, help="覆盖模型路径，如 yolo26n.pt 或 yolo26n.onnx")
    p.add_argument("--backend", default=None, choices=["auto", "ultralytics", "onnx"],
                   help="推理后端：auto(按模型后缀) | ultralytics(需 torch) | onnx(onnxruntime, 零 torch)")
    p.add_argument("--surface-ratio", type=float, default=None, help="on_top 场景表面区域占比默认值 0~1")
    p.add_argument("--conf", type=float, default=None, help="置信度阈值")
    p.add_argument("--cooldown", type=float, default=None, help="两次截图/送检最小间隔(秒)，留空则用 settings.json 的 save_cooldown(默认10秒)")
    p.add_argument("--list-classes", action="store_true", help="打印当前模型能力表后退出")
    p.add_argument("--show", action="store_true", help="显示 OpenCV 预览窗口（左上角带 HUD）")
    p.add_argument("--mjpeg-port", type=int, default=None,
                   help="MJPEG 直播端口(0/不传=关闭)；浏览器或 VLC 访问本机回环地址 127.0.0.1:PORT")
    p.add_argument("--alert-hold", type=float, default=None, help="触发后告警在 HUD 上保留的秒数")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    settings = load_settings(args.settings)

    # 仅打印能力表
    if args.list_classes:
        profile = build_model_profile(settings)
        print(f"模型能力表: {profile.name}（共 {len(profile.class_names)} 类）")
        for i, name in enumerate(profile.class_names):
            print(f"  {i:>2}  {name}")
        return 0

    # 命令行覆盖 settings
    if args.source is not None:
        settings["rtsp_url"] = args.source
    if args.rtsp is not None:
        settings["rtsp_url"] = args.rtsp
    if args.frame_skip is not None:
        settings["frame_skip"] = args.frame_skip
    if args.model is not None:
        settings["model_path"] = args.model
    if args.backend is not None:
        settings["backend"] = args.backend
    if args.surface_ratio is not None:
        settings["surface_ratio"] = args.surface_ratio
    if args.conf is not None:
        settings["conf_threshold"] = args.conf
    if args.cooldown is not None:
        settings["save_cooldown"] = args.cooldown
    if args.alert_hold is not None:
        settings["alert_hold"] = args.alert_hold

    if not settings.get("rtsp_url"):
        logger.error("未配置视频源：请在 settings.json 设置 rtsp_url，或用 --source/--rtsp 指定。")
        return 2

    logger.info("视频源: %s | 模型: %s", mask_source(settings.get("rtsp_url")), settings.get("model_path", "yolo26n.pt"))
    try:
        run(settings, show=args.show, mjpeg_port=args.mjpeg_port or 0)
    except KeyboardInterrupt:
        logger.info("已停止")
    return 0


if __name__ == "__main__":
    sys.exit(main())
