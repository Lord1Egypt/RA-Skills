"""
异步任务调度中心 (AsyncScheduler)

职责：
- 将全盘扫描、AI 推理、索引构建拆分为小批次任务
- 后台低负载运行，不抢占前台算力
- 任务优先级调度
- 任务状态可视化
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import Callable, Optional, Dict, Any
from enum import Enum
from concurrent.futures import ThreadPoolExecutor, Future
import threading


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskPriority(Enum):
    """任务优先级"""
    LOW = 0       # 后台预处理
    MEDIUM = 1    # 索引构建
    HIGH = 2      # 前台检索
    CRITICAL = 3  # 用户交互操作


@dataclass
class TaskHandle:
    """任务句柄"""
    task_id: str
    name: str
    priority: TaskPriority
    status: TaskStatus = TaskStatus.PENDING
    progress: float = 0.0
    result: Any = None
    error: Optional[str] = None


@dataclass
class ProgressInfo:
    """进度信息"""
    status: str = "idle"
    current_task: Optional[str] = None
    percentage: float = 0.0
    total_tasks: int = 0
    completed_tasks: int = 0
    estimated_remaining: Optional[float] = None


class AsyncScheduler:
    """
    异步任务调度中心

    特性：
    - 分片任务分发：将大任务拆分为小批次
    - 优先级调度：前台请求优先于后台预处理
    - 线程池管理：控制最大并发数
    - 进度追踪：实时更新任务进度
    """

    def __init__(self, max_workers: int = 2, batch_size: int = 500, batch_interval: float = 0.5):
        """
        初始化调度器

        Args:
            max_workers: 最大并发线程数
            batch_size: 每批次处理文件数
            batch_interval: 批次间休眠秒数
        """
        self._max_workers = max_workers
        self._batch_size = batch_size
        self._batch_interval = batch_interval
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        self._tasks: Dict[str, TaskHandle] = {}
        self._futures: Dict[str, Future] = {}
        self._lock = threading.Lock()
        self._progress_callbacks: list = []

    def submit_task(self, name: str, func: Callable, priority: TaskPriority = TaskPriority.LOW, **kwargs) -> TaskHandle:
        """
        提交异步任务

        Args:
            name: 任务名称
            func: 执行函数
            priority: 优先级
            **kwargs: 传递给函数的参数

        Returns:
            TaskHandle 任务句柄
        """
        task_id = str(uuid.uuid4())[:8]
        handle = TaskHandle(task_id=task_id, name=name, priority=priority)

        with self._lock:
            self._tasks[task_id] = handle

        future = self._executor.submit(self._run_task, task_id, func, kwargs)
        self._futures[task_id] = future

        return handle

    def _run_task(self, task_id: str, func: Callable, kwargs: dict) -> Any:
        """内部任务执行包装"""
        handle = self._tasks[task_id]
        handle.status = TaskStatus.RUNNING
        self._notify_progress()

        try:
            result = func(
                progress_callback=lambda p: self._update_progress(task_id, p),
                **kwargs
            )
            handle.result = result
            handle.status = TaskStatus.COMPLETED
            handle.progress = 100.0
        except Exception as e:
            handle.error = str(e)
            handle.status = TaskStatus.FAILED
        finally:
            self._notify_progress()

        return handle.result

    def _update_progress(self, task_id: str, progress: float) -> None:
        """更新任务进度"""
        if task_id in self._tasks:
            self._tasks[task_id].progress = min(progress, 100.0)
            self._notify_progress()

    def _notify_progress(self) -> None:
        """通知进度回调"""
        for cb in self._progress_callbacks:
            try:
                cb(self.get_progress())
            except Exception:
                pass

    def register_progress_callback(self, callback: Callable) -> None:
        """注册进度回调函数"""
        self._progress_callbacks.append(callback)

    def cancel_task(self, task_id: str) -> bool:
        """
        取消任务

        Args:
            task_id: 任务 ID

        Returns:
            是否成功取消
        """
        if task_id in self._futures:
            cancelled = self._futures[task_id].cancel()
            if cancelled:
                self._tasks[task_id].status = TaskStatus.CANCELLED
            return cancelled
        return False

    def get_progress(self) -> ProgressInfo:
        """
        获取当前进度信息

        Returns:
            ProgressInfo 进度信息
        """
        with self._lock:
            total = len(self._tasks)
            completed = sum(1 for t in self._tasks.values() if t.status == TaskStatus.COMPLETED)
            running = [t for t in self._tasks.values() if t.status == TaskStatus.RUNNING]

            if running:
                current = running[0]
                return ProgressInfo(
                    status="running",
                    current_task=current.name,
                    percentage=current.progress,
                    total_tasks=total,
                    completed_tasks=completed,
                )
            elif completed < total:
                return ProgressInfo(
                    status="pending",
                    total_tasks=total,
                    completed_tasks=completed,
                )
            else:
                return ProgressInfo(
                    status="idle" if total == 0 else "completed",
                    total_tasks=total,
                    completed_tasks=completed,
                )

    def wait_all(self, timeout: Optional[float] = None) -> None:
        """等待所有任务完成"""
        for future in self._futures.values():
            future.result(timeout=timeout)

    def shutdown(self, wait: bool = True) -> None:
        """关闭调度器"""
        self._executor.shutdown(wait=wait)
