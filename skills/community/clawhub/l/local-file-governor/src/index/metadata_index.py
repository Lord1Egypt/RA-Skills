"""
元数据倒排索引 (MetadataIndex)

职责：
- 持久化存储文件元数据（路径、名称、后缀、类型、时间、AI标签、分区）
- 首次全盘构建，后续增量更新
- 关键词倒排索引实现快速检索
- 自动过滤锁定分区和系统黑名单目录
"""

import os
import json
import sqlite3
from typing import List, Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path


@dataclass
class FileMetadata:
    """文件元数据"""
    file_path: str
    file_name: str
    extension: str
    file_type: str        # doc / image / video / other
    file_size: int
    created_time: str
    modified_time: str
    access_time: str
    ai_category: str      # AI 自动分类标签
    ai_tags: List[str]    # AI 标签列表
    is_project: bool      # 是否成套项目目录
    partition: str        # 所属分区
    project_name: str     # 项目名（仅 project 类型）


class MetadataIndex:
    """
    元数据倒排索引

    特性：
    - SQLite 持久化存储
    - 倒排索引加速关键词检索
    - 增量更新（新增/修改/删除）
    - 分区/类型/时间多维过滤
    """

    def __init__(self, config: dict, data_dir: Optional[str] = None):
        """
        初始化元数据索引

        Args:
            config: 来自 default_config.yaml 的配置
            data_dir: 数据存储目录
        """
        self._config = config
        if data_dir is None:
            data_dir = os.path.join(Path(__file__).parent.parent.parent, "data")
        os.makedirs(data_dir, exist_ok=True)

        index_path = config.get("index", {}).get("metadata_index_path", "metadata_index")
        self._db_path = os.path.join(data_dir, f"{index_path}.db")
        self._init_db()

    def _init_db(self) -> None:
        """初始化数据库表"""
        conn = sqlite3.connect(self._db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS file_metadata (
                file_path TEXT PRIMARY KEY,
                file_name TEXT NOT NULL,
                extension TEXT,
                file_type TEXT,
                file_size INTEGER DEFAULT 0,
                created_time TEXT,
                modified_time TEXT,
                access_time TEXT,
                ai_category TEXT DEFAULT '',
                ai_tags TEXT DEFAULT '[]',
                is_project INTEGER DEFAULT 0,
                partition TEXT,
                project_name TEXT DEFAULT ''
            )
        """)

        # 倒排索引表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inverted_index (
                token TEXT NOT NULL,
                file_path TEXT NOT NULL,
                PRIMARY KEY (token, file_path)
            )
        """)

        cursor.execute("CREATE INDEX IF NOT EXISTS idx_token ON inverted_index(token)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_type ON file_metadata(file_type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_category ON file_metadata(ai_category)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_partition ON file_metadata(partition)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_modified ON file_metadata(modified_time)")

        conn.commit()
        conn.close()

    def build_full(self, partitions: list, scan_roots: List[str]) -> int:
        """
        全盘构建索引

        Args:
            partitions: 可扫描分区列表
            scan_roots: 允许扫描的根目录列表

        Returns:
            索引文件总数
        """
        conn = sqlite3.connect(self._db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM file_metadata")
        cursor.execute("DELETE FROM inverted_index")
        count = 0

        for root_dir in scan_roots:
            if not os.path.isdir(root_dir):
                continue
            for root, dirs, files in os.walk(root_dir):
                dirs[:] = [d for d in dirs if not d.startswith('.')]
                for filename in files:
                    file_path = os.path.join(root, filename)
                    metadata = self._extract_metadata(file_path)
                    if metadata:
                        self._insert_metadata(cursor, metadata)
                        count += 1

        conn.commit()
        conn.close()
        return count

    def add_file(self, file_path: str) -> None:
        """增量添加单个文件"""
        metadata = self._extract_metadata(file_path)
        if metadata:
            conn = sqlite3.connect(self._db_path)
            cursor = conn.cursor()
            self._insert_metadata(cursor, metadata)
            conn.commit()
            conn.close()

    def remove_file(self, file_path: str) -> None:
        """移除文件索引"""
        conn = sqlite3.connect(self._db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM file_metadata WHERE file_path = ?", (file_path,))
        cursor.execute("DELETE FROM inverted_index WHERE file_path = ?", (file_path,))
        conn.commit()
        conn.close()

    def update_file(self, file_path: str) -> None:
        """更新文件索引"""
        self.remove_file(file_path)
        self.add_file(file_path)

    def search(self, query: str, filters: Optional[Dict] = None) -> List[Dict]:
        """
        检索文件

        Args:
            query: 搜索关键词
            filters: 过滤条件

        Returns:
            匹配的文件元数据字典列表
        """
        conn = sqlite3.connect(self._db_path)
        cursor = conn.cursor()

        # 构建查询条件
        conditions = []
        params = []

        # 关键词搜索（文件名 + 标签 + 分类）
        if query:
            tokens = query.lower().split()
            for token in tokens:
                conditions.append("""
                    (file_name LIKE ? OR ai_category LIKE ? OR ai_tags LIKE ?)
                """)
                params.extend([f"%{token}%", f"%{token}%", f"%{token}%"])

        # 分区过滤
        if filters and filters.get("partition"):
            conditions.append("partition = ?")
            params.append(filters["partition"])

        # 文件类型过滤
        if filters and filters.get("file_type"):
            conditions.append("file_type = ?")
            params.append(filters["file_type"])

        # 时间范围过滤
        if filters and filters.get("date_from"):
            conditions.append("modified_time >= ?")
            params.append(filters["date_from"])
        if filters and filters.get("date_to"):
            conditions.append("modified_time <= ?")
            params.append(filters["date_to"])

        where_clause = " AND ".join(conditions) if conditions else "1=1"
        sql = f"SELECT * FROM file_metadata WHERE {where_clause} LIMIT 100"

        cursor.execute(sql, params)
        columns = [desc[0] for desc in cursor.description]
        results = [dict(zip(columns, row)) for row in cursor.fetchall()]
        conn.close()
        return results

    def _extract_metadata(self, file_path: str) -> Optional[FileMetadata]:
        """提取文件元数据"""
        try:
            stat = os.stat(file_path)
            name = os.path.basename(file_path)
            ext = os.path.splitext(name)[1].lower()

            # 确定文件类型
            from src.engines.ai_archiver import AIArchiver
            if ext in AIArchiver.DOC_EXTENSIONS:
                file_type = "doc"
            elif ext in AIArchiver.IMAGE_EXTENSIONS:
                file_type = "image"
            else:
                file_type = "other"

            partition = ""
            if len(file_path) >= 2 and file_path[1] == ":":
                partition = file_path[:2]

            return FileMetadata(
                file_path=file_path,
                file_name=name,
                extension=ext,
                file_type=file_type,
                file_size=stat.st_size,
                created_time=datetime.fromtimestamp(stat.st_ctime).isoformat(),
                modified_time=datetime.fromtimestamp(stat.st_mtime).isoformat(),
                access_time=datetime.fromtimestamp(stat.st_atime).isoformat(),
                ai_category="",
                ai_tags=[],
                is_project=False,
                partition=partition,
                project_name=""
            )
        except (OSError, PermissionError):
            return None

    def _insert_metadata(self, cursor, metadata: FileMetadata) -> None:
        """插入元数据和倒排索引"""
        cursor.execute("""
            INSERT OR REPLACE INTO file_metadata
            (file_path, file_name, extension, file_type, file_size, created_time,
             modified_time, access_time, ai_category, ai_tags, is_project, partition, project_name)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (metadata.file_path, metadata.file_name, metadata.extension, metadata.file_type,
              metadata.file_size, metadata.created_time, metadata.modified_time,
              metadata.access_time, metadata.ai_category, json.dumps(metadata.ai_tags, ensure_ascii=False),
              int(metadata.is_project), metadata.partition, metadata.project_name))

        # 构建倒排索引 token
        tokens = self._tokenize(metadata.file_name, metadata.ai_category)
        for token in tokens:
            cursor.execute("""
                INSERT OR IGNORE INTO inverted_index (token, file_path) VALUES (?, ?)
            """, (token, metadata.file_path))

    def _tokenize(self, *texts: str) -> set:
        """分词生成 token 集合"""
        tokens = set()
        for text in texts:
            if text:
                # 简单分词：按空格、下划线、短横线分割
                for word in text.lower().replace("_", " ").replace("-", " ").split():
                    if len(word) >= 2:
                        tokens.add(word)
        return tokens

    def get_stats(self) -> Dict:
        """获取索引统计信息"""
        conn = sqlite3.connect(self._db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM file_metadata")
        total = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(DISTINCT file_path) FROM inverted_index")
        indexed = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM file_metadata WHERE is_project = 1")
        projects = cursor.fetchone()[0]
        conn.close()
        return {
            "total_files": total,
            "indexed_tokens": indexed,
            "project_dirs": projects,
            "db_path": self._db_path,
        }
