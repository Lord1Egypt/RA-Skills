"""
索引协调器 (IndexCoordinator)

职责：
- 连接 FileWatcher 与 MetadataIndex/VectorIndex
- 文件变更事件触发增量索引更新
- 过滤系统黑名单和锁定分区
- 防抖与批量合并更新
"""

import os
import time
import threading
from typing import Optional, List
from dataclasses import dataclass

from src.index.file_watcher import FileWatcher, FileChangeEvent
from src.index.metadata_index import MetadataIndex
from src.index.vector_index import VectorIndex
from src.core.security_guard import SecurityGuard


@dataclass
class IndexStats:
    """索引统计"""
    total_indexed: int = 0
    pending_updates: int = 0
    last_update_time: str = ""
    watcher_running: bool = False


class IndexCoordinator:
    """
    索引协调器

    特性：
    - 文件创建/修改 → 更新元数据索引 + 文本向量索引
    - 文件删除 → 移除索引条目
    - 防抖处理：短时间多次变更合并为一次更新
    - 与安全拦截层联动，跳过系统目录
    """

    def __init__(self, config: dict, guard: SecurityGuard,
                 watch_dirs: Optional[List[str]] = None):
        """
        初始化索引协调器

        Args:
            config: 来自 default_config.yaml 的配置
            guard: 安全防护拦截层
            watch_dirs: 需要监听的目录列表
        """
        self._config = config
        self._guard = guard
        self._watch_dirs = watch_dirs or []

        # 延迟初始化的索引组件
        self._metadata_index: Optional[MetadataIndex] = None
        self._vector_index: Optional[VectorIndex] = None
        self._file_watcher: Optional[FileWatcher] = None

        # 防抖队列
        self._pending_events: List[FileChangeEvent] = []
        self._lock = threading.Lock()
        self._flush_timer: Optional[threading.Timer] = None
        self._flush_interval = 3.0  # 3秒防抖窗口

        # 统计
        self._total_indexed = 0
        self._last_update = ""

    def _get_metadata_index(self) -> MetadataIndex:
        """延迟获取元数据索引"""
        if self._metadata_index is None:
            self._metadata_index = MetadataIndex(self._config)
        return self._metadata_index

    def _get_vector_index(self) -> VectorIndex:
        """延迟获取向量索引"""
        if self._vector_index is None:
            self._vector_index = VectorIndex(self._config)
        return self._vector_index

    def start_watching(self) -> bool:
        """
        启动文件监听与增量索引

        Returns:
            是否成功启动
        """
        if not self._watch_dirs:
            return False

        self._file_watcher = FileWatcher(
            watch_dirs=self._watch_dirs,
            on_change=self._on_file_change
        )
        return self._file_watcher.start()

    def stop_watching(self) -> None:
        """停止监听"""
        if self._file_watcher:
            self._file_watcher.stop()

    def _on_file_change(self, event: FileChangeEvent) -> None:
        """
        文件变更回调（防抖处理）

        Args:
            event: 文件变更事件
        """
        # 安全过滤
        if self._guard.is_system_path(event.file_path):
            return
        if self._guard.is_locked_partition(event.file_path):
            return

        # 过滤非目标文件类型
        ext = os.path.splitext(event.file_path)[1].lower()
        from src.engines.ai_archiver import AIArchiver
        if ext not in AIArchiver.DOC_EXTENSIONS and ext not in AIArchiver.IMAGE_EXTENSIONS:
            return

        # 加入防抖队列
        with self._lock:
            self._pending_events.append(event)

            # 重置防抖计时器
            if self._flush_timer:
                self._flush_timer.cancel()
            self._flush_timer = threading.Timer(
                self._flush_interval, self._flush_pending_events
            )
            self._flush_timer.start()

    def _flush_pending_events(self) -> None:
        """批量处理待更新事件"""
        with self._lock:
            events = self._pending_events.copy()
            self._pending_events.clear()

        if not events:
            return

        metadata_index = self._get_metadata_index()

        for event in events:
            try:
                if event.event_type == "deleted":
                    # 删除索引
                    metadata_index.remove_file(event.file_path)
                    self._get_vector_index().remove_vector(event.file_path)
                elif event.event_type in ("created", "modified"):
                    # 更新索引
                    if os.path.exists(event.file_path):
                        metadata_index.update_file(event.file_path)

                        # 文档需要更新向量
                        ext = os.path.splitext(event.file_path)[1].lower()
                        from src.engines.ai_archiver import AIArchiver
                        if ext in AIArchiver.DOC_EXTENSIONS:
                            self._update_doc_vector(event.file_path)
            except Exception:
                continue

        from datetime import datetime
        self._last_update = datetime.now().isoformat()

    def _update_doc_vector(self, file_path: str) -> None:
        """更新文档的语义向量"""
        try:
            from src.models.text_embedder import TextEmbedder
            from src.utils.file_ops import read_text_preview

            embedder = TextEmbedder(self._config)
            # 读取文件内容摘要
            preview = read_text_preview(file_path, max_chars=500)
            if not preview:
                preview = os.path.basename(file_path)

            vector = embedder.encode(preview[:300])
            self._get_vector_index().add_doc_vector(file_path, vector)
        except Exception:
            pass

    def build_full_index(self, scan_roots: List[str]) -> int:
        """
        构建全量索引（首次初始化时调用）

        Args:
            scan_roots: 允许扫描的根目录列表

        Returns:
            索引文件总数
        """
        metadata_index = self._get_metadata_index()
        count = metadata_index.build_full([], scan_roots)
        self._total_indexed = count

        # 构建向量索引（仅文档）
        self._build_vector_index(scan_roots)

        return count

    def _build_vector_index(self, scan_roots: List[str]) -> None:
        """构建文档向量索引"""
        try:
            from src.models.text_embedder import TextEmbedder
            from src.utils.file_ops import read_text_preview

            embedder = TextEmbedder(self._config)
            vector_index = self._get_vector_index()

            for root_dir in scan_roots:
                if not os.path.isdir(root_dir):
                    continue
                for root, dirs, files in os.walk(root_dir):
                    if self._guard.is_system_path(root):
                        dirs.clear()
                        continue
                    dirs[:] = [d for d in dirs if not d.startswith('.')]
                    for f in files:
                        ext = os.path.splitext(f)[1].lower()
                        from src.engines.ai_archiver import AIArchiver
                        if ext in AIArchiver.DOC_EXTENSIONS:
                            file_path = os.path.join(root, f)
                            preview = read_text_preview(file_path, max_chars=300)
                            if not preview:
                                preview = f
                            vector = embedder.encode(preview[:200])
                            vector_index.add_doc_vector(file_path, vector)
        except Exception:
            pass

    def get_stats(self) -> IndexStats:
        """获取索引统计信息"""
        return IndexStats(
            total_indexed=self._total_indexed,
            pending_updates=len(self._pending_events),
            last_update_time=self._last_update,
            watcher_running=self._file_watcher.is_running() if self._file_watcher else False
        )
