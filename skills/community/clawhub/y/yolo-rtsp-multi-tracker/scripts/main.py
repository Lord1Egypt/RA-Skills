"""主流程 / CLI：支持两种模式。

模式 1 — spatial（空间关系检测，原版功能）
  python main.py --mode spatial --rtsp "rtsp://..."

模式 2 — tracking（多摄像头人员追踪）
  python main.py --mode tracking

通用用法
--------
  python main.py                          # 用 settings.json 里的配置跑
  python main.py --source 0               # 本地摄像头调试
  python main.py --source demo.mp4        # 视频文件调试
  python main.py --show                   # 显示预览窗口
  python main.py --list-classes           # 打印模型能力表
  python main.py --frame-skip 2           # 跳帧

可调参数写在 settings.json 里；命令行参数会覆盖对应的 settings 项。
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from collections import defaultdict
from typing import Dict

import cv2
import numpy as np

from detection.spatial_detector import DetectConfig, YoloDetector, draw_boxes, draw_relation
from detection.downstream import (
    TriggerEvent,
    FileSink,
    HttpSink,
    CallableSink,
    CompositeSink,
)
from core.model_catalog import build_model_profile, COCO_PROFILE
from detection.scenario import build_scenarios
from detection.hud import HudState, draw_hud
from detection.vision_review import VisionReviewer, ReviewConfig
from detection.preview import MjpegServer

# Tracking mode imports
from tracking.tracking_models import CameraConfig, CameraTrack, Topology, TopologyLink
from tracking.reid_extractor import ReIDExtractor, crop_person
from tracking.cross_camera import CrossCameraAssociator, AssociationConfig
from tracking.multi_camera import MultiCameraManager
from core.source_hints import mask_source, describe_source_problem
from core.config_check import validate_settings
from trajectory.trajectory_annotator import TrajectoryAnnotator, CameraPose
from trajectory.trajectory_renderer import TrajectoryRenderer, RenderConfig
from trajectory.vlm_annotate_prompt import VLMAnnotator, annotate_and_render
from trajectory.vlm_client import build_vlm_call_fn
from core.event_store import EventStore, TrackingEvent
from agent.api_server import APIServer, TrackerContext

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
# 停滞看门狗阈值：连接看似正常但超过该秒数没有新帧，视为卡死 → 请求重建连接
STALL_THRESHOLD_SEC = 10.0
# 健康心跳日志间隔（秒）：无论有没有新帧都保底输出摄像头状态
HEALTH_LOG_INTERVAL_SEC = 30.0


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

    权重文件不随 Skill 分发，规约落点为 scripts/ 目录（setup_model.py 与
    ultralytics 内置机制都以此为落盘位置），也兼容用户手动放在工作目录：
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
        logger.info(
            "模型权重不存在(%s)：将被 ultralytics 内置机制自动获取；离线环境请先运行 python scripts/setup_model.py",
            model_path,
        )
    cfg = DetectConfig(
        model_path=model_path,
        conf_threshold=float(settings.get("conf_threshold", 0.30)),
        iou_threshold=float(settings.get("iou_threshold", 0.45)),
        device=settings.get("device", ""),
    )
    detector = YoloDetector(cfg, profile=profile)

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


# ============================================================================
# Tracking 模式：多摄像头人员追踪
# ============================================================================
def _parse_topology(settings: dict) -> Topology:
    """从 settings.json 解析摄像头配置和拓扑关系。"""
    cameras = {}
    for c in settings.get("cameras", []):
        cam = CameraConfig(
            id=c["id"],
            name=c.get("name", c["id"]),
            source=c["source"],
            description=c.get("description", ""),
        )
        cameras[cam.id] = cam

    links = []
    for l in settings.get("topology", {}).get("links", []):
        link = TopologyLink(
            from_cam=l["from"],
            to_cam=l["to"],
            transit_sec=tuple(l.get("transit_sec", [0, 30])),
            overlap=l.get("overlap", False),
            bidirectional=l.get("bidirectional", True),
        )
        links.append(link)

    return Topology(cameras=cameras, links=links)


def _format_camera_health(cam_mgr) -> str:
    """把各摄像头状态拼成一行健康心跳文本（供日志输出）。"""
    parts = []
    for cam_id, st in cam_mgr.status().items():
        if st.get("connected") and st.get("state") == "connected":
            age = st.get("last_frame_age", -1)
            if age >= 0:
                parts.append(f"{cam_id}: 正常（最后帧 {age:.1f}s 前）")
            else:
                parts.append(f"{cam_id}: 已连接（等待首帧）")
        else:
            detail = f"{cam_id}: {st.get('state', '?')}（已重连 {st.get('reconnects', 0)} 次）"
            if st.get("last_error"):
                detail += f" | 最后错误: {st['last_error']}"
            parts.append(detail)
    return " | ".join(parts) if parts else "无摄像头"


def run_tracking(settings: dict, show: bool = False, mjpeg_port: int = 0) -> None:
    """多摄像头人员追踪主循环。

    流程：多路并行读帧 -> YOLO track() -> OSNet 特征提取 -> 跨摄关联 -> 轨迹输出。
    """
    # 解析配置
    topology = _parse_topology(settings)
    if not topology.cameras:
        logger.error("未配置摄像头，请在 settings.json 的 cameras 数组中配置。")
        return

    tracking_cfg = settings.get("tracking", {})
    track_classes_names = tracking_cfg.get("track_classes", ["person"])
    # 把类名转为 class id（基于 COCO 能力表）
    profile = build_model_profile(settings)
    track_class_ids = set()
    for name in track_classes_names:
        try:
            from core.model_catalog import resolve_class
            track_class_ids.update(resolve_class(name, profile))
        except Exception:
            logger.warning("无法解析跟踪类别: %s", name)
    if not track_class_ids:
        logger.error("没有有效的跟踪类别。")
        return

    logger.info("跟踪类别: %s (ids=%s)", track_classes_names, track_class_ids)
    logger.info("摄像头数: %d | 拓扑链接数: %d", len(topology.cameras), len(topology.links))
    for cam in topology.cameras.values():
        logger.info("  [%s] %s -> %s", cam.id, cam.name, mask_source(cam.source))

    # 初始化组件
    model_path = resolve_model_path(settings.get("model_path", "yolo26n.pt"))
    if not os.path.exists(model_path):
        logger.info(
            "模型权重不存在(%s)：将被 ultralytics 内置机制自动获取；离线环境请先运行 python scripts/setup_model.py",
            model_path,
        )
    det_cfg = DetectConfig(
        model_path=model_path,
        conf_threshold=float(settings.get("conf_threshold", 0.25)),
        iou_threshold=float(settings.get("iou_threshold", 0.45)),
        device=settings.get("device", ""),
        tracker=tracking_cfg.get("tracker", "botsort.yaml"),
    )
    detector = YoloDetector(det_cfg, profile=profile)

    reid = ReIDExtractor(
        model_name="osnet_x1_0",
        device=settings.get("device", ""),
    )

    assoc_cfg = AssociationConfig(
        reid_threshold=float(tracking_cfg.get("reid_threshold", 0.45)),
        gallery_max_age_sec=float(tracking_cfg.get("gallery_max_age_sec", 120)),
    )
    associator = CrossCameraAssociator(topology, assoc_cfg)

    cam_mgr = MultiCameraManager(
        cameras=list(topology.cameras.values()),
        buffer_size=int(settings.get("buffer_size", 2)),
        frame_skip=int(settings.get("frame_skip", 0)),
    )

    # 初始化轨迹标注器
    traj_cfg = settings.get("trajectory", {})
    camera_poses = {}
    for cam_id, pos_cfg in traj_cfg.get("camera_positions", {}).items():
        camera_poses[cam_id] = CameraPose.from_config(pos_cfg)
    annotator = TrajectoryAnnotator(
        camera_poses=camera_poses,
        linger_threshold_sec=float(traj_cfg.get("linger_threshold_sec", 8)),
        vanish_timeout_sec=float(traj_cfg.get("vanish_timeout_sec", 30)),
    )
    traj_output_dir = os.path.join(
        HERE, traj_cfg.get("output_dir", "./trajectories").lstrip("./"),
    )
    floor_plan_path = traj_cfg.get("floor_plan_image", "")
    if floor_plan_path and not os.path.isabs(floor_plan_path):
        floor_plan_path = os.path.join(HERE, floor_plan_path)
    render_cfg = RenderConfig(
        output_size=tuple(traj_cfg.get("render_size", [1200, 900])),
    )
    try:
        renderer = TrajectoryRenderer(floor_plan_path, render_cfg)
    except RuntimeError:
        renderer = None
        logger.warning("Pillow 未安装，轨迹图渲染不可用")
    realtime_interval = float(traj_cfg.get("realtime_interval_sec", 5))
    last_render_time = 0.0

    # 预热模型
    try:
        dummy = np.zeros((480, 640, 3), dtype=np.uint8)
        detector.track(dummy)
        reid.extract(dummy[100:300, 200:280])  # 模拟人员裁剪
        logger.info("模型预热完成")
    except Exception as exc:
        logger.warning("模型预热跳过: %s", exc)

    # 可选 MJPEG 预览
    mjpeg = None
    if mjpeg_port:
        mjpeg = MjpegServer(port=mjpeg_port)
        logger.info("MJPEG 预览: %s", mjpeg.start())

    # 初始化事件存储 + Agent 工具 API
    events_dir = os.path.join(HERE, traj_cfg.get("output_dir", "./trajectories").lstrip("./"), "events")
    store = EventStore(output_dir=events_dir)

    api_cfg = settings.get("api_server", {})
    api_ctx = TrackerContext()
    api_ctx.event_store = store
    api_ctx.annotator = annotator
    api_ctx.renderer = renderer
    # VLM 语义标注（可选）：settings.json → vlm 段；未配置时给出原因并安全跳过
    vlm_call_fn, vlm_reason = build_vlm_call_fn(settings)
    logger.info("VLM: %s", vlm_reason)
    api_ctx.vlm_annotator = VLMAnnotator(call_fn=vlm_call_fn)
    api_ctx.topology = topology
    api_ctx.camera_manager = cam_mgr
    api_ctx.output_dir = traj_output_dir
    api_ctx.floor_plan_image = floor_plan_path or ""
    api_ctx.start_time = time.time()

    api_port = int(api_cfg.get("port", 8765))
    api_host = api_cfg.get("host", "127.0.0.1")
    api = APIServer(host=api_host, port=api_port, context=api_ctx)
    try:
        api_url = api.start()
    except RuntimeError as exc:
        logger.error("Agent 工具 API 启动失败: %s", exc)
        logger.error(
            "  请修改 settings.json 的 api_server.port（当前 %d）后重试，或关闭占用该端口的程序。",
            api_port,
        )
        store.close()
        if mjpeg:
            mjpeg.stop()
        return
    logger.info("Agent 工具 API: %s (6 tools available)", api_url)

    # 每摄像头的轨迹跟踪状态: {cam_id: {track_id: CameraTrack}}
    active_tracks: Dict[str, Dict[int, CameraTrack]] = {
        cam_id: {} for cam_id in topology.cameras
    }
    # 每摄像头最后处理的帧号（避免重复处理）
    last_frame_idx: Dict[str, int] = {cam_id: 0 for cam_id in topology.cameras}
    # 轨迹消失判定: 连续 N 帧未出现则认为消失
    LOST_THRESHOLD_SEC = 3.0

    cam_mgr.start_all()
    fps_t0, fps_count = time.time(), 0
    last_health_log = 0.0

    try:
        while True:
            now = time.time()
            processed_any = False

            # 停滞看门狗：连接看似正常但长时间没有新帧 -> 请求重建连接
            for stalled_cam in cam_mgr.check_stalls(STALL_THRESHOLD_SEC):
                logger.warning(
                    "摄像头 %s 超过 %.0f 秒没有新帧（连接看似正常），已请求重建连接",
                    stalled_cam, STALL_THRESHOLD_SEC,
                )

            for cam_id, frame, ts, frame_idx in cam_mgr.iter_cameras():
                # 跳过已处理的帧
                if frame_idx <= last_frame_idx[cam_id]:
                    continue
                last_frame_idx[cam_id] = frame_idx
                processed_any = True

                # FPS 计算
                fps_count += 1
                if now - fps_t0 >= 1.0:
                    fps = fps_count / (now - fps_t0)
                    fps_t0, fps_count = now, 0
                    api_ctx.fps = fps  # 更新 API 上下文的 FPS
                    active_persons = associator.get_active_persons()
                    logger.info(
                        "FPS=%.1f | persons=%d | gallery=%d | %s",
                        fps, len(active_persons), associator._gallery.size, cam_id,
                    )
                    # 停留检测：遍历活跃轨迹，超过阈值的记录 lingered 事件
                    linger_sec = float(traj_cfg.get("linger_threshold_sec", 8))
                    for tid, trk in active_tracks[cam_id].items():
                        if trk.global_id is not None and trk.duration >= linger_sec:
                            # 只在该轨迹尚未记录过 lingered 时才写入
                            if not hasattr(trk, '_lingered_logged'):
                                trk._lingered_logged = True
                                store.append(TrackingEvent(
                                    event_type="lingered",
                                    global_id=trk.global_id,
                                    camera=cam_id,
                                    timestamp=now,
                                    duration_sec=trk.duration,
                                    track_id=tid,
                                ))

                # 1. YOLO 跟踪
                tracked_boxes = detector.track(frame)

                # 2. 过滤目标类别
                person_boxes = [b for b in tracked_boxes if b.cls in track_class_ids]

                # 3. 检测消失的轨迹
                current_track_ids = {b.track_id for b in person_boxes}
                lost_ids = set(active_tracks[cam_id].keys()) - current_track_ids
                for tid in lost_ids:
                    lost_track = active_tracks[cam_id].pop(tid)
                    if (now - lost_track.last_seen) >= LOST_THRESHOLD_SEC:
                        associator.on_track_lost(lost_track)
                        # 标注器：轨迹消失
                        if lost_track.global_id is not None:
                            last_bbox = None
                            if lost_track.bbox_history:
                                _, bx1, by1, bx2, by2 = lost_track.bbox_history[-1]
                                last_bbox = (bx1, by1, bx2, by2)
                            annotator.on_track_lost(
                                global_id=lost_track.global_id,
                                camera_id=cam_id,
                                last_bbox=last_bbox,
                                frame_size=(frame.shape[1], frame.shape[0]),
                                timestamp=now,
                            )
                            # 事件存储
                            store.append(TrackingEvent(
                                event_type="vanished",
                                global_id=lost_track.global_id,
                                camera=cam_id,
                                timestamp=now,
                                bbox=last_bbox,
                                duration_sec=lost_track.duration,
                                track_id=lost_track.track_id,
                            ))
                        logger.debug(
                            "轨迹消失: cam=%s tid=%d gid=%d",
                            cam_id, tid, lost_track.global_id,
                        )

                # 4. 裁剪人员 + 提取特征
                crops = []
                for b in person_boxes:
                    crop = crop_person(frame, b.x1, b.y1, b.x2, b.y2)
                    crops.append(crop)

                features = reid.extract_batch(crops) if crops else []

                # 5. 更新轨迹 + 跨摄关联
                # 收集其他摄像头的活跃特征（用于重叠视野匹配）
                other_active = {}
                for other_cam, other_tracks in active_tracks.items():
                    if other_cam == cam_id:
                        continue
                    other_feats = []
                    for otid, ot in other_tracks.items():
                        if ot.feature is not None:
                            other_feats.append((otid, ot.feature))
                    if other_feats:
                        other_active[other_cam] = other_feats

                for box, feat in zip(person_boxes, features):
                    if feat is None:
                        continue

                    # 获取或创建轨迹
                    is_new_track = box.track_id not in active_tracks[cam_id]
                    if is_new_track:
                        active_tracks[cam_id][box.track_id] = CameraTrack(
                            track_id=box.track_id,
                            camera_id=cam_id,
                            first_seen=now,
                            last_seen=now,
                        )
                    track = active_tracks[cam_id][box.track_id]
                    track.update((box.x1, box.y1, box.x2, box.y2), now)

                    # 跨摄关联
                    result = associator.associate(
                        track, feat, active_tracks_in_other_cams=other_active,
                    )
                    if result.matched and result.match_source == "new":
                        logger.info(
                            "新人员 global_id=%d 首次出现在 %s",
                            result.global_id, cam_id,
                        )
                        # 标注器：新人员出现
                        annotator.on_track_update(
                            global_id=result.global_id,
                            camera_id=cam_id,
                            bbox=(box.x1, box.y1, box.x2, box.y2),
                            frame_size=(frame.shape[1], frame.shape[0]),
                            timestamp=now,
                            track_is_new=True,
                        )
                        # 事件存储
                        store.append(TrackingEvent(
                            event_type="new_person",
                            global_id=result.global_id,
                            camera=cam_id,
                            timestamp=now,
                            bbox=(box.x1, box.y1, box.x2, box.y2),
                            confidence=box.conf,
                            track_id=box.track_id,
                        ))
                    elif result.matched and result.match_source in ("gallery", "neighbor", "overlap"):
                        logger.info(
                            "跨摄匹配: cam=%s tid=%d -> gid=%d (%s, sim=%.3f)",
                            cam_id, box.track_id, result.global_id,
                            result.match_source, result.similarity,
                        )
                        # 标注器：跨摄转移
                        link = topology.get_link(cam_id, cam_id)  # 获取上一个摄像头
                        transit_time = 2.0  # 默认估计
                        annotator.on_cross_camera_match(
                            global_id=result.global_id,
                            from_camera="",  # 由 annotator 内部推断
                            to_camera=cam_id,
                            bbox=(box.x1, box.y1, box.x2, box.y2),
                            frame_size=(frame.shape[1], frame.shape[0]),
                            timestamp=now,
                            transit_sec=transit_time,
                        )
                        # 事件存储
                        store.append(TrackingEvent(
                            event_type="cross_camera",
                            global_id=result.global_id,
                            camera=cam_id,
                            timestamp=now,
                            bbox=(box.x1, box.y1, box.x2, box.y2),
                            transit_sec=transit_time,
                            confidence=result.similarity,
                            details=f"match_source={result.match_source}",
                        ))
                    elif result.matched and result.match_source == "existing":
                        # 标注器：同轨迹持续更新
                        annotator.on_track_update(
                            global_id=result.global_id,
                            camera_id=cam_id,
                            bbox=(box.x1, box.y1, box.x2, box.y2),
                            frame_size=(frame.shape[1], frame.shape[0]),
                            timestamp=now,
                            track_is_new=False,
                        )
                        # 事件存储：仅在轨迹刚开始时记录 appeared（避免高频写入）
                        if is_new_track:
                            store.append(TrackingEvent(
                                event_type="appeared",
                                global_id=result.global_id,
                                camera=cam_id,
                                timestamp=now,
                                bbox=(box.x1, box.y1, box.x2, box.y2),
                                confidence=box.conf,
                                track_id=box.track_id,
                            ))

                # 6. 可视化（画跟踪框 + global_id）
                if show or mjpeg:
                    vis = frame.copy()
                    for box in person_boxes:
                        track = active_tracks[cam_id].get(box.track_id)
                        gid = track.global_id if track else -1
                        color = (0, 255, 0) if gid >= 0 else (0, 255, 255)
                        cv2.rectangle(vis, (int(box.x1), int(box.y1)),
                                      (int(box.x2), int(box.y2)), color, 2)
                        label = f"G{gid} T{box.track_id}" if gid >= 0 else f"T{box.track_id}"
                        cv2.putText(vis, label, (int(box.x1), max(0, int(box.y1) - 6)),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
                    # 摄像头名称 + FPS
                    cv2.putText(vis, f"{cam_id} | FPS={fps:.1f}", (10, 25),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
                    if mjpeg:
                        mjpeg.update(vis)
                    if show:
                        try:
                            cv2.imshow(f"tracker-{cam_id}", vis)
                            if cv2.waitKey(1) & 0xFF == ord("q"):
                                logger.info("用户中断")
                                return
                        except cv2.error:
                            show = False

            # 健康心跳：即使完全没有新帧也保底输出各摄像头状态（避免用户不知道卡在哪）
            if now - last_health_log >= HEALTH_LOG_INTERVAL_SEC:
                last_health_log = now
                logger.info("健康心跳 | %s", _format_camera_health(cam_mgr))

            # 没有新帧时小睡一下，避免空转吃 CPU
            if not processed_any:
                time.sleep(0.01)

            # 实时轨迹图渲染（每 N 秒刷新一次）
            if renderer and (now - last_render_time) >= realtime_interval:
                last_render_time = now
                try:
                    annotation = annotator.build_annotation(floor_plan_path)
                    live_path = os.path.join(traj_output_dir, "trajectory_live.png")
                    renderer.render(annotation, live_path)
                except Exception as exc:
                    logger.debug("实时轨迹渲染失败: %s", exc)

    finally:
        cam_mgr.stop_all()
        api.stop()
        store.close()
        if mjpeg:
            mjpeg.stop()
        if show:
            cv2.destroyAllWindows()
        # 输出最终轨迹报告
        logger.info("\n%s", associator.trajectory_report())
        # 生成最终轨迹标注图
        if renderer:
            try:
                annotator.on_tracking_end(time.time())
                annotation = annotator.build_annotation(floor_plan_path)
                vlm_annotator = VLMAnnotator(call_fn=vlm_call_fn)  # 未配置 VLM 时自动跳过语义标注
                final_path, _ = annotate_and_render(
                    annotation, renderer, traj_output_dir, vlm_annotator,
                )
                logger.info("最终轨迹图: %s", final_path)
            except Exception as exc:
                logger.error("最终轨迹渲染失败: %s", exc)


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="RTSP 空间检测 / 多摄像头人员追踪")
    p.add_argument("--settings", default=DEFAULT_SETTINGS, help="settings.json 路径")
    p.add_argument("--mode", default=None, help="运行模式: spatial(空间检测) | tracking(人员追踪)")
    p.add_argument("--source", default=None, help="覆盖视频源: rtsp://... | 摄像头索引 | 视频文件")
    p.add_argument("--rtsp", default=None, help="覆盖 RTSP 地址（仅 spatial 模式）")
    p.add_argument("--frame-skip", type=int, default=None, help="每 N 帧处理 1 帧 (0=不跳)")
    p.add_argument("--model", default=None, help="覆盖模型路径，如 yolo26n.pt")
    p.add_argument("--surface-ratio", type=float, default=None, help="on_top 场景表面区域占比默认值 0~1（仅 spatial）")
    p.add_argument("--conf", type=float, default=None, help="置信度阈值")
    p.add_argument("--cooldown", type=float, default=None, help="两次截图最小间隔(秒)（仅 spatial）")
    p.add_argument("--list-classes", action="store_true", help="打印当前模型能力表后退出")
    p.add_argument("--show", action="store_true", help="显示 OpenCV 预览窗口")
    p.add_argument("--mjpeg-port", type=int, default=None,
                   help="MJPEG 直播端口(0/不传=关闭)")
    p.add_argument("--alert-hold", type=float, default=None, help="触发后告警 HUD 保留秒数（仅 spatial）")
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
    if args.mode is not None:
        settings["mode"] = args.mode
    if args.source is not None:
        settings["rtsp_url"] = args.source
    if args.rtsp is not None:
        settings["rtsp_url"] = args.rtsp
    if args.frame_skip is not None:
        settings["frame_skip"] = args.frame_skip
    if args.model is not None:
        settings["model_path"] = args.model
    if args.surface_ratio is not None:
        settings["surface_ratio"] = args.surface_ratio
    if args.conf is not None:
        settings["conf_threshold"] = args.conf
    if args.cooldown is not None:
        settings["save_cooldown"] = args.cooldown
    if args.alert_hold is not None:
        settings["alert_hold"] = args.alert_hold

    # 启动配置校验：把 settings.json 的常见错误一次性列清楚
    config_errors, config_warnings = validate_settings(settings, HERE)
    for w in config_warnings:
        logger.warning("配置提示: %s", w)
    if config_errors:
        logger.error("配置校验未通过（共 %d 项）：", len(config_errors))
        for e in config_errors:
            logger.error("  - %s", e)
        logger.error("请修正 settings.json（%s）后重试。", args.settings)
        return 2

    mode = settings.get("mode", "spatial")

    if mode == "tracking":
        logger.info("=== 多摄像头人员追踪模式 ===")
        try:
            run_tracking(settings, show=args.show, mjpeg_port=args.mjpeg_port or 0)
        except KeyboardInterrupt:
            logger.info("已停止")
        return 0

    # spatial 模式（原版）
    if not settings.get("rtsp_url"):
        logger.error("未配置视频源：请在 settings.json 设置 rtsp_url，或用 --source/--rtsp 指定。")
        return 2

    logger.info("=== 空间关系检测模式 ===")
    logger.info("视频源: %s | 模型: %s", mask_source(settings.get("rtsp_url")), settings.get("model_path", "yolo26n.pt"))
    try:
        run(settings, show=args.show, mjpeg_port=args.mjpeg_port or 0)
    except KeyboardInterrupt:
        logger.info("已停止")
    return 0


if __name__ == "__main__":
    sys.exit(main())
