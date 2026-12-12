"""
多模态本地极速检索引擎 (SearchEngine)

职责：
- 双层混合索引：元数据倒排索引 + 多模态向量索引
- 自然语言模糊检索文档与图片
- 成套项目目录整体检索
- 分区过滤
- 实时增量索引（结合 Watchdog）
"""

import os
from typing import List, Dict, Optional
from dataclasses import dataclass
from datetime import datetime


@dataclass
class SearchResult:
    """搜索结果"""
    file_path: str
    file_name: str
    file_type: str       # doc / image / project
    file_size: int
    match_reason: str    # 匹配原因描述
    score: float = 0.0   # 相关性分数
    category: str = ""   # AI 分类标签
    modified_time: str = ""

    def to_dict(self) -> dict:
        return {
            "file_path": self.file_path,
            "file_name": self.file_name,
            "file_type": self.file_type,
            "file_size": self.file_size,
            "match_reason": self.match_reason,
            "score": self.score,
            "category": self.category,
            "modified_time": self.modified_time,
        }


class SearchEngine:
    """
    多模态本地极速检索引擎

    特性：
    - 元数据倒排索引（文件名、后缀、时间、标签）
    - 多模态向量索引（文本语义、图片视觉特征）
    - 毫秒级响应
    - 冷热数据自动淘汰
    - 分区过滤
    """

    def __init__(self, config: dict):
        """
        初始化检索引擎

        Args:
            config: 来自 default_config.yaml 的配置
        """
        self._config = config
        self._metadata_index = None  # 延迟初始化
        self._vector_index = None    # 延迟初始化
        self._text_embedder = None   # 延迟初始化

    def _ensure_metadata_index(self):
        """确保元数据索引已加载"""
        if self._metadata_index is None:
            try:
                from src.index.metadata_index import MetadataIndex
                self._metadata_index = MetadataIndex(self._config)
            except ImportError:
                return False
        return True

    def _ensure_vector_index(self):
        """确保向量索引已加载"""
        if self._vector_index is None:
            try:
                from src.index.vector_index import VectorIndex
                self._vector_index = VectorIndex(self._config)
            except ImportError:
                return False
        return True

    def _ensure_text_embedder(self):
        """确保文本编码器已加载"""
        if self._text_embedder is None:
            try:
                from src.models.text_embedder import TextEmbedder
                self._text_embedder = TextEmbedder(self._config)
            except ImportError:
                return False
        return True

    def search(self, query: str, filters: Optional[Dict] = None) -> List[SearchResult]:
        """
        自然语言模糊检索

        Args:
            query: 搜索关键词或自然语言描述
            filters: 过滤条件（如 partition, file_type, date_range）

        Returns:
            搜索结果列表（按相关性降序）
        """
        results = []

        # 第一层：元数据倒排索引检索（零 AI 算力消耗）
        metadata_results = self._search_metadata(query, filters)
        results.extend(metadata_results)

        # 第二层：向量语义检索（需要 AI 算力）
        # 仅在元数据结果不足时启用
        if len(results) < 10:
            vector_results = self._search_vector(query, filters)
            # 去重合并
            existing_paths = {r.file_path for r in results}
            for r in vector_results:
                if r.file_path not in existing_paths:
                    results.append(r)
                    existing_paths.add(r.file_path)

        # 按分数排序
        results.sort(key=lambda r: r.score, reverse=True)
        return results

    def search_image(self, description: str) -> List[SearchResult]:
        """
        以文搜图（基于图片视觉特征匹配）

        Args:
            description: 图片画面描述

        Returns:
            匹配的图片搜索结果
        """
        if not self._ensure_vector_index() or not self._ensure_text_embedder():
            return []

        try:
            # 将文本描述编码为向量
            query_vector = self._text_embedder.encode(description)
            # 图片向量检索
            matches = self._vector_index.search_images(query_vector, top_k=20)
            # 元数据补充
            self._ensure_metadata_index()
            results = []
            for file_path, score in matches:
                if score < 0.2:
                    continue
                meta = self._get_file_meta(file_path)
                results.append(SearchResult(
                    file_path=file_path,
                    file_name=os.path.basename(file_path),
                    file_type="image",
                    file_size=meta.get("size", 0),
                    match_reason=f"视觉特征匹配: {description}",
                    score=score,
                    category="",
                    modified_time=meta.get("modified_time", ""),
                ))
            return results
        except Exception:
            return []

    def search_project(self, query: str) -> List[SearchResult]:
        """
        检索成套项目目录

        Args:
            query: 项目名称或关键词

        Returns:
            匹配的项目目录结果
        """
        if not self._ensure_metadata_index():
            return []

        try:
            # 元数据索引中 is_project=1 的条目
            results = self._metadata_index.search(query, {"is_project": True})
            search_results = []
            for r in results:
                search_results.append(SearchResult(
                    file_path=r.get("file_path", ""),
                    file_name=r.get("project_name", r.get("file_name", "")),
                    file_type="project",
                    file_size=r.get("file_size", 0),
                    match_reason=f"项目匹配: {query}",
                    score=1.0,
                    category=r.get("ai_category", ""),
                    modified_time=r.get("modified_time", ""),
                ))
            return search_results
        except Exception:
            return []

    def rebuild_index(self, partitions: list, scan_roots: Optional[List[str]] = None) -> int:
        """
        重建索引（全盘整理时调用）

        Args:
            partitions: 可扫描分区列表
            scan_roots: 允许扫描的根目录列表

        Returns:
            索引条目数
        """
        if not self._ensure_metadata_index():
            return 0

        try:
            if scan_roots is None:
                scan_roots = [p for p in partitions]
            count = self._metadata_index.build_full(partitions, scan_roots)
            # 重建向量索引（为已有元数据生成向量）
            self._rebuild_vector_index()
            return count
        except Exception:
            return 0

    def notify_file_changed(self, file_path: str) -> None:
        """
        通知单个文件变更（增量索引）

        Args:
            file_path: 变更的文件路径
        """
        self._ensure_metadata_index()
        if self._metadata_index:
            self._metadata_index.add_file(file_path)

    def notify_file_removed(self, file_path: str) -> None:
        """
        通知文件删除

        Args:
            file_path: 删除的文件路径
        """
        self._ensure_metadata_index()
        if self._metadata_index:
            self._metadata_index.remove_file(file_path)
        self._ensure_vector_index()
        if self._vector_index:
            self._vector_index.remove_vector(file_path)

    def get_index_stats(self) -> Dict:
        """获取索引统计信息"""
        stats = {}
        self._ensure_metadata_index()
        if self._metadata_index:
            stats["metadata"] = self._metadata_index.get_stats()
        self._ensure_vector_index()
        if self._vector_index:
            stats["vector"] = self._vector_index.get_stats()
        return stats

    def _search_metadata(self, query: str, filters: Optional[Dict]) -> List[SearchResult]:
        """
        元数据倒排索引检索

        支持：文件名关键词匹配、后缀过滤、时间范围、分区过滤、AI标签匹配
        """
        if not self._ensure_metadata_index():
            return []

        try:
            raw_results = self._metadata_index.search(query, filters)
            results = []
            for r in raw_results:
                results.append(SearchResult(
                    file_path=r.get("file_path", ""),
                    file_name=r.get("file_name", ""),
                    file_type=r.get("file_type", ""),
                    file_size=r.get("file_size", 0),
                    match_reason=f"元数据匹配: {query}",
                    score=0.8,  # 元数据匹配给基础分
                    category=r.get("ai_category", ""),
                    modified_time=r.get("modified_time", ""),
                ))
            return results
        except Exception:
            return []

    def _search_vector(self, query: str, filters: Optional[Dict]) -> List[SearchResult]:
        """
        向量语义检索

        将查询文本转为向量，与文档/图片向量计算余弦相似度
        """
        if not self._ensure_vector_index() or not self._ensure_text_embedder():
            return []

        try:
            import numpy as np
            # 编码查询文本为向量
            query_vector = self._text_embedder.encode(query)
            # 向量相似度检索
            matches = self._vector_index.search_docs(
                query_vector, top_k=20, filters=filters
            )
            # 元数据补充
            self._ensure_metadata_index()
            results = []
            for file_path, score in matches:
                if score < 0.3:
                    continue
                meta = self._get_file_meta(file_path)
                results.append(SearchResult(
                    file_path=file_path,
                    file_name=os.path.basename(file_path),
                    file_type=meta.get("type", "doc"),
                    file_size=meta.get("size", 0),
                    match_reason=f"语义相似度匹配",
                    score=score,
                    category=meta.get("category", ""),
                    modified_time=meta.get("modified_time", ""),
                ))
            return results
        except Exception:
            return []

    def _rebuild_vector_index(self) -> int:
        """
        为已有元数据中的文档生成向量索引

        Returns:
            索引条目数
        """
        if not self._ensure_vector_index() or not self._ensure_text_embedder():
            return 0
        if not self._ensure_metadata_index():
            return 0

        try:
            # 从元数据索引获取所有文档条目
            all_docs = self._metadata_index.search("", {"file_type": "doc"})
            count = 0
            # 分批编码（避免内存溢出）
            batch_size = 100
            for i in range(0, len(all_docs), batch_size):
                batch = all_docs[i:i + batch_size]
                file_names = [d.get("file_name", "") for d in batch]
                vectors = self._text_embedder.encode_batch(file_names)
                for doc, vec in zip(batch, vectors):
                    fp = doc.get("file_path", "")
                    if fp:
                        self._vector_index.add_doc_vector(fp, vec)
                        count += 1
            return count
        except Exception:
            return 0

    def _get_file_meta(self, file_path: str) -> Dict:
        """获取文件基础元数据"""
        try:
            stat = os.stat(file_path)
            return {
                "size": stat.st_size,
                "modified_time": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "type": "doc",
                "category": "",
            }
        except Exception:
            return {"size": 0, "modified_time": "", "type": "doc", "category": ""}
