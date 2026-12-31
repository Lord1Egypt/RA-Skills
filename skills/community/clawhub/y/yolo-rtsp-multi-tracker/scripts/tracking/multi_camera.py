"""多摄像头并行流管理器：每路 RTSP 独立线程读帧，主线程串行推理+关联。

设计要点
--------
* 每个摄像头一个 CameraWorker 守护线程，持续读帧到单帧缓冲区。
* 主线程按轮询方式遍历所有摄像头，取最新帧做 track + 特征提取 + 跨摄关联。
* 推理是串行的（共享 GPU），读帧是并行的（各线程独立 cv2.VideoCapture）。
* 自动重连：RTSP 断流后指数退避重试。

架构
----
CameraWorker (thread)  ──→  最新帧缓冲
CameraWorker (thread)  ──→  最新帧缓冲
CameraWorker (thread)  ──→  最新帧缓冲
                                ↓  主线程轮询
                           YOLO track() → OSNet features → Cross-camera association
"""
from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from core.source_hints import mask_source, describe_source_problem
from tracking.tracking_models import CameraConfig

logger = logging.getLogger("multi_camera")


# ---------------------------------------------------------------------------
# 单路摄像头读取线程
# ---------------------------------------------------------------------------
@dataclass
class FrameBuffer:
    """单帧缓冲区（线程安全）。"""

    frame: Optional[np.ndarray] = None
    timestamp: float = 0.0
    frame_idx: int = 0
    _lock: threading.Lock = None

    def __post_init__(self):
        if self._lock is None:
            self._lock = threading.Lock()

    def update(self, frame: np.ndarray, timestamp: float, frame_idx: int) -> None:
        with self._lock:
            self.frame = frame
            self.timestamp = timestamp
            self.frame_idx = frame_idx

    def get(self) -> Tuple[Optional[np.ndarray], float, int]:
        """返回 (frame, timestamp, frame_idx)。无帧时 frame=None。"""
        with self._lock:
            return self.frame, self.timestamp, self.frame_idx


class CameraWorker:
    """单路摄像头的读帧线程。"""

    def __init__(
        self,
        config: CameraConfig,
        buffer_size: int = 2,
        frame_skip: int = 0,
    ):
        self.config = config
        self.buffer_size = buffer_size
        self.frame_skip = frame_skip

        self._buffer = FrameBuffer()
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._reconnect_delay = 1.0
        self._max_reconnect_delay = 30.0
        self._force_reconnect = False

        # 状态统计
        self.frames_read = 0
        self.reconnects = 0            # 重连尝试次数
        self.last_success_ts = 0.0     # 最近一次成功读到帧的时间
        self.state = "starting"        # starting | connected | reconnecting | stalled
        self.last_error = ""
        self.is_connected = False
        self._open_fail_logged = False

    def start(self) -> None:
        """启动读帧线程。"""
        if self._thread is not None and self._thread.is_alive():
            logger.warning("CameraWorker %s 已在运行", self.config.id)
            return
        self._running = True
        self._thread = threading.Thread(
            target=self._read_loop,
            name=f"cam-{self.config.id}",
            daemon=True,
        )
        self._thread.start()
        logger.info("CameraWorker %s 已启动 (source=%s)", self.config.id, mask_source(self.config.source))

    def stop(self) -> None:
        """停止读帧线程。"""
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=5.0)
            self._thread = None

    def request_reconnect(self) -> None:
        """请求重建连接（供停滞看门狗调用）。

        仅设置标志；真正的关闭/重开由读帧线程在 cap.read() 返回后执行，
        避免跨线程同时操作同一个 VideoCapture 引发未定义行为。
        """
        self._force_reconnect = True

    def get_frame(self) -> Tuple[Optional[np.ndarray], float, int]:
        """获取最新帧。"""
        return self._buffer.get()

    def _read_loop(self) -> None:
        """持续读帧的主循环。"""
        cap = self._open_capture()
        frame_idx = 0

        while self._running:
            # 看门狗请求重建：等 read 返回后再关/重开，保证只有本线程操作 cap
            if self._force_reconnect:
                self._force_reconnect = False
                if cap is not None:
                    logger.warning("[%s] 按停滞看门狗请求重建连接", self.config.id)
                    cap.release()
                    cap = None

            if cap is None or not cap.isOpened():
                self.is_connected = False
                self.state = "reconnecting"
                self.reconnects += 1
                self._log_connect_failure()
                time.sleep(self._reconnect_delay)
                self._reconnect_delay = min(self._reconnect_delay * 1.5, self._max_reconnect_delay)
                cap = self._open_capture()
                continue

            ok, frame = cap.read()
            if not ok:
                self.last_error = "read failed"
                self.is_connected = False
                cap.release()
                cap = None
                continue

            # 读取成功：重置退避与失败标记
            self._reconnect_delay = 1.0
            self._open_fail_logged = False
            self.is_connected = True
            self.state = "connected"
            self.last_success_ts = time.time()
            frame_idx += 1
            self.frames_read += 1

            # 跳帧
            if self.frame_skip and frame_idx % (self.frame_skip + 1) != 0:
                continue

            self._buffer.update(frame, time.time(), frame_idx)

        # 清理
        if cap is not None:
            cap.release()

    def _log_connect_failure(self) -> None:
        """连接失败/断流日志：首次给完整原因归因，之后按频率简要提示。"""
        safe = mask_source(self.config.source)
        if not self._open_fail_logged:
            self._open_fail_logged = True
            logger.warning(
                "[%s] 视频源不可用(%s)，开始自动重连（第 %d 次尝试）",
                self.config.id, safe, self.reconnects,
            )
            for line in describe_source_problem(self.config.source, self.last_error).splitlines():
                logger.warning("[%s]   %s", self.config.id, line)
        elif self.reconnects % 10 == 0:
            logger.warning(
                "[%s] 视频源仍未恢复（已重试 %d 次，当前间隔 %.0f 秒）: %s",
                self.config.id, self.reconnects, self._reconnect_delay, safe,
            )

    def _open_capture(self) -> Optional[cv2.VideoCapture]:
        """打开视频源。"""
        try:
            cap = cv2.VideoCapture(self.config.source)
            if not cap.isOpened():
                # 注意：错误信息会经 /status 暴露，必须脱敏
                self.last_error = f"cannot open {mask_source(self.config.source)}"
                return None
            # RTSP 流设置小缓冲区，减少延迟
            if isinstance(self.config.source, str) and self.config.source.lower().startswith("rtsp"):
                cap.set(cv2.CAP_PROP_BUFFERSIZE, self.buffer_size)
            return cap
        except Exception as exc:
            self.last_error = mask_source(str(exc))
            logger.debug("[%s] 打开视频源异常: %s", self.config.id, mask_source(str(exc)))
            return None


# ---------------------------------------------------------------------------
# 多摄像头管理器
# ---------------------------------------------------------------------------
class MultiCameraManager:
    """管理多路摄像头流，提供统一的帧获取接口。

    Parameters
    ----------
    cameras : list of CameraConfig
        摄像头配置列表。
    buffer_size : int
        RTSP 缓冲区大小（越小延迟越低）。
    frame_skip : int
        每 N 帧处理 1 帧（0=不跳）。
    """

    def __init__(
        self,
        cameras: List[CameraConfig],
        buffer_size: int = 2,
        frame_skip: int = 0,
    ):
        self.cameras = {c.id: c for c in cameras}
        self._workers: Dict[str, CameraWorker] = {}
        self._buffer_size = buffer_size
        self._frame_skip = frame_skip

    def start_all(self) -> None:
        """启动所有摄像头的读帧线程。"""
        for cam_id, config in self.cameras.items():
            worker = CameraWorker(config, self._buffer_size, self._frame_skip)
            worker.start()
            self._workers[cam_id] = worker
        logger.info("已启动 %d 路摄像头", len(self._workers))

    def stop_all(self) -> None:
        """停止所有摄像头。"""
        for worker in self._workers.values():
            worker.stop()
        self._workers.clear()
        logger.info("所有摄像头已停止")

    def get_frame(self, cam_id: str) -> Tuple[Optional[np.ndarray], float, int]:
        """获取指定摄像头的最新帧。"""
        worker = self._workers.get(cam_id)
        if worker is None:
            return None, 0.0, 0
        return worker.get_frame()

    def get_all_frames(self) -> Dict[str, Tuple[Optional[np.ndarray], float, int]]:
        """获取所有摄像头的最新帧。"""
        return {cam_id: worker.get_frame() for cam_id, worker in self._workers.items()}

    def iter_cameras(self):
        """遍历所有摄像头，yield (cam_id, frame, timestamp, frame_idx)。

        跳过无帧的摄像头。
        """
        for cam_id, worker in self._workers.items():
            frame, ts, idx = worker.get_frame()
            if frame is not None:
                yield cam_id, frame, ts, idx

    def status(self) -> Dict[str, dict]:
        """返回所有摄像头的状态摘要。"""
        now = time.time()
        result = {}
        for cam_id, worker in self._workers.items():
            _, ts, idx = worker.get_frame()
            result[cam_id] = {
                "connected": worker.is_connected,
                "state": worker.state,
                "frames_read": worker.frames_read,
                "reconnects": worker.reconnects,
                "last_frame_idx": idx,
                "last_frame_age": now - ts if ts > 0 else -1,
                "last_success_age": now - worker.last_success_ts if worker.last_success_ts > 0 else -1,
                "last_error": worker.last_error,
            }
        return result

    def check_stalls(self, threshold_sec: float = 10.0) -> List[str]:
        """检测「连接看似正常但长时间没有新帧」的卡死摄像头并请求重建连接。

        RTSP 半断开（如摄像头掉电但 TCP 未复位）时 read() 可能久久不返回；
        此方法只设置重建标志（线程安全），真正的关闭/重开由各读帧线程在
        cap.read() 返回后执行。

        Returns
        -------
        list of str
            本次新判定为停滞的摄像头 id（供调用方记日志）。
        """
        now = time.time()
        stalled: List[str] = []
        for cam_id, worker in self._workers.items():
            if not worker.is_connected or worker.last_success_ts <= 0:
                continue  # 未连接的状态由 worker 自身重连逻辑处理
            if worker.state == "stalled":
                continue  # 已判定，等待读帧线程重建后恢复
            if now - worker.last_success_ts > threshold_sec:
                worker.state = "stalled"
                worker.request_reconnect()
                stalled.append(cam_id)
        return stalled

    @property
    def camera_ids(self) -> List[str]:
        """所有摄像头 ID 列表。"""
        return list(self.cameras.keys())
