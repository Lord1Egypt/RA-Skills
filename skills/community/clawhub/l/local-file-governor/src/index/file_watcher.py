"""
文件系统监听模块 (FileWatcher)

职责：
- 利用 watchdog 监听文件变更（创建/修改/删除）
- 触发增量索引更新
- 过滤系统黑名单目录和锁定分区
- 后台低负载运行
"""

import os
import time
import threading
from typing import Callable, Optional, List
from dataclasses import dataclass


@dataclass
class FileChangeEvent:
    """文件变更事件"""
    event_type: str    # created / modified / deleted
    file_path: str
    timestamp: str


class FileWatcher:
    """
    文件系统监听器

    特性：
    - 基于 watchdog 库实时监听
    - 过滤系统目录和锁定分区
    - 增量索引回调
    - 防抖处理（避免频繁触发）
    """

    def __init__(self, watch_dirs: List[str], on_change: Optional[Callable] = None):
        """
        初始化文件监听器

        Args:
            watch_dirs: 需要监听的目录列表
            on_change: 文件变更回调函数，接收 FileChangeEvent 参数
        """
        self._watch_dirs = watch_dirs
        self._on_change = on_change
        self._observer = None
        self._is_running = False
        self._debounce_timers: dict = {}
        self._lock = threading.Lock()
        self._debounce_seconds = 2.0  # 防抖间隔

    def start(self) -> bool:
        """
        启动文件监听

        Returns:
            是否成功启动
        """
        try:
            from watchdog.observers import Observer
            from watchdog.events import FileSystemEventHandler

            class Handler(FileSystemEventHandler):
                def __init__(self, watcher):
                    self._watcher = watcher

                def on_created(self, event):
                    if not event.is_directory:
                        self._watcher._handle_event("created", event.src_path)

                def on_modified(self, event):
                    if not event.is_directory:
                        self._watcher._handle_event("modified", event.src_path)

                def on_deleted(self, event):
                    if not event.is_directory:
                        self._watcher._handle_event("deleted", event.src_path)

            self._observer = Observer()
            handler = Handler(self)

            for watch_dir in self._watch_dirs:
                if os.path.isdir(watch_dir):
                    self._observer.schedule(handler, watch_dir, recursive=True)

            self._observer.start()
            self._is_running = True
            return True

        except ImportError:
            # watchdog 未安装，使用轮询降级方案
            self._start_polling()
            return True
        except Exception:
            return False

    def _start_polling(self) -> None:
        """轮询降级方案（watchdog 不可用时）"""
        self._is_running = True

        def poll():
            snapshots = {}
            for watch_dir in self._watch_dirs:
                if os.path.isdir(watch_dir):
                    for root, dirs, files in os.walk(watch_dir):
                        for f in files:
                            path = os.path.join(root, f)
                            try:
                                snapshots[path] = os.path.getmtime(path)
                            except OSError:
                                pass

            while self._is_running:
                time.sleep(10)  # 10秒轮询一次
                new_snapshots = {}
                for watch_dir in self._watch_dirs:
                    if os.path.isdir(watch_dir):
                        for root, dirs, files in os.walk(watch_dir):
                            for f in files:
                                path = os.path.join(root, f)
                                try:
                                    new_snapshots[path] = os.path.getmtime(path)
                                except OSError:
                                    pass

                # 检测变更
                for path, mtime in new_snapshots.items():
                    if path not in snapshots:
                        self._handle_event("created", path)
                    elif mtime != snapshots.get(path):
                        self._handle_event("modified", path)

                for path in snapshots:
                    if path not in new_snapshots:
                        self._handle_event("deleted", path)

                snapshots = new_snapshots

        thread = threading.Thread(target=poll, daemon=True)
        thread.start()

    def _handle_event(self, event_type: str, file_path: str) -> None:
        """处理文件变更事件（带防抖）"""
        # 过滤系统目录
        # 这里简单检查，实际实现应与 SecurityGuard 联动
        if self._is_system_path(file_path):
            return

        # 防抖：相同路径在短时间内只触发一次
        with self._lock:
            if file_path in self._debounce_timers:
                self._debounce_timers[file_path].cancel()

            timer = threading.Timer(
                self._debounce_seconds,
                self._fire_event,
                args=[event_type, file_path]
            )
            self._debounce_timers[file_path] = timer
            timer.start()

    def _fire_event(self, event_type: str, file_path: str) -> None:
        """触发回调"""
        from datetime import datetime
        event = FileChangeEvent(
            event_type=event_type,
            file_path=file_path,
            timestamp=datetime.now().isoformat()
        )

        if self._on_change:
            try:
                self._on_change(event)
            except Exception:
                pass

        # 清理 timer
        with self._lock:
            self._debounce_timers.pop(file_path, None)

    def _is_system_path(self, path: str) -> bool:
        """简易系统路径检测"""
        norm = os.path.normpath(path).lower()
        system_patterns = ["\\windows\\", "\\program files", "\\programdata\\",
                           "\\appdata\\", "\\system32", "\\syswow64"]
        return any(p in norm for p in system_patterns)

    def stop(self) -> None:
        """停止监听"""
        self._is_running = False
        if self._observer:
            self._observer.stop()
            self._observer.join(timeout=5)

    def is_running(self) -> bool:
        """是否正在运行"""
        return self._is_running

    def set_on_change_callback(self, callback: Callable) -> None:
        """设置变更回调"""
        self._on_change = callback
