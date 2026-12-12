"""
撤销/后悔药机制模块 (UndoManager)

职责：
- 记录每次文件操作的完整链路（源路径 → 目标路径 → 操作类型 → 时间戳）
- 支持一键撤销最近 N 天内的操作
- 操作日志持久化至 SQLite 数据库
"""

import sqlite3
import os
import time
from dataclasses import dataclass, field
from typing import List, Optional
from pathlib import Path
from datetime import datetime, timedelta


@dataclass
class OperationRecord:
    """操作记录"""
    id: int
    operation_type: str  # move / delete / quarantine / archive
    source_path: str
    target_path: str
    file_name: str
    file_size: int
    timestamp: str
    batch_id: str  # 同批次操作共享 batch_id
    is_undone: bool = False


@dataclass
class UndoResult:
    """撤销结果"""
    restored_count: int = 0
    skipped_files: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    batch_id: Optional[str] = None


class UndoManager:
    """
    撤销管理器

    特性：
    - 操作日志 SQLite 持久化
    - 按批次撤销
    - 支持 7 天内撤销（可配置）
    - 文件占用跳过不报错
    """

    def __init__(self, config: dict, data_dir: Optional[str] = None):
        """
        初始化撤销管理器

        Args:
            config: 来自 default_config.yaml 的配置
            data_dir: 数据存储目录路径
        """
        undo_config = config.get("undo", {})
        self._max_days = undo_config.get("max_days", 7)
        db_name = undo_config.get("db_path", "operation_log.db")

        if data_dir is None:
            data_dir = os.path.join(Path(__file__).parent.parent.parent, "data")
        os.makedirs(data_dir, exist_ok=True)

        self._db_path = os.path.join(data_dir, db_name)
        self._init_db()

    def _init_db(self) -> None:
        """初始化 SQLite 数据库"""
        conn = sqlite3.connect(self._db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS operation_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                operation_type TEXT NOT NULL,
                source_path TEXT NOT NULL,
                target_path TEXT NOT NULL,
                file_name TEXT NOT NULL,
                file_size INTEGER DEFAULT 0,
                timestamp TEXT NOT NULL,
                batch_id TEXT NOT NULL,
                is_undone INTEGER DEFAULT 0
            )
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_batch_id ON operation_log(batch_id)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_timestamp ON operation_log(timestamp)
        """)
        conn.commit()
        conn.close()

    def record_operation(self, operation_type: str, source_path: str, target_path: str,
                         file_name: str, file_size: int, batch_id: str) -> None:
        """
        记录一次文件操作

        Args:
            operation_type: 操作类型（move/delete/quarantine/archive）
            source_path: 源路径
            target_path: 目标路径
            file_name: 文件名
            file_size: 文件大小（字节）
            batch_id: 批次 ID
        """
        conn = sqlite3.connect(self._db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO operation_log (operation_type, source_path, target_path, file_name, file_size, timestamp, batch_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (operation_type, source_path, target_path, file_name, file_size,
              datetime.now().isoformat(), batch_id))
        conn.commit()
        conn.close()

    def record_batch(self, operations: List[dict], batch_id: str) -> None:
        """
        批量记录操作

        Args:
            operations: 操作列表，每项包含 operation_type, source_path, target_path, file_name, file_size
            batch_id: 批次 ID
        """
        conn = sqlite3.connect(self._db_path)
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        for op in operations:
            cursor.execute("""
                INSERT INTO operation_log (operation_type, source_path, target_path, file_name, file_size, timestamp, batch_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (op["operation_type"], op["source_path"], op["target_path"],
                  op["file_name"], op.get("file_size", 0), now, batch_id))
        conn.commit()
        conn.close()

    def undo_last(self, days: int = 7) -> UndoResult:
        """
        撤销最近一次批次操作

        Args:
            days: 可撤销的最大天数范围

        Returns:
            UndoResult 撤销结果
        """
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()

        conn = sqlite3.connect(self._db_path)
        cursor = conn.cursor()

        # 获取最近一个未撤销的批次
        cursor.execute("""
            SELECT batch_id FROM operation_log
            WHERE timestamp >= ? AND is_undone = 0
            ORDER BY timestamp DESC LIMIT 1
        """, (cutoff,))
        row = cursor.fetchone()

        if not row:
            conn.close()
            return UndoResult(errors=["没有找到可撤销的操作"])

        batch_id = row[0]
        return self._undo_batch(batch_id, conn)

    def _undo_batch(self, batch_id: str, conn: sqlite3.Connection) -> UndoResult:
        """撤销指定批次的所有操作"""
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, operation_type, source_path, target_path, file_name, is_undone
            FROM operation_log WHERE batch_id = ? AND is_undone = 0
            ORDER BY id DESC
        """, (batch_id,))

        records = cursor.fetchall()
        result = UndoResult(batch_id=batch_id)

        for record in records:
            rec_id, op_type, source_path, target_path, file_name, _ = record
            try:
                if op_type == "move" or op_type == "archive" or op_type == "quarantine":
                    # 逆向移动：从 target 移回 source
                    if os.path.exists(target_path):
                        # 检查源目录是否存在
                        source_dir = os.path.dirname(source_path)
                        os.makedirs(source_dir, exist_ok=True)
                        # 尝试移动（可能被占用）
                        try:
                            os.rename(target_path, source_path)
                            result.restored_count += 1
                        except PermissionError:
                            result.skipped_files.append(target_path)
                    else:
                        result.skipped_files.append(f"目标文件不存在: {target_path}")

                elif op_type == "delete":
                    # 删除操作撤销：从备份恢复
                    if os.path.exists(target_path):
                        source_dir = os.path.dirname(source_path)
                        os.makedirs(source_dir, exist_ok=True)
                        os.rename(target_path, source_path)
                        result.restored_count += 1
                    else:
                        result.skipped_files.append(f"备份不存在: {target_path}")

                # 标记为已撤销
                cursor.execute("UPDATE operation_log SET is_undone = 1 WHERE id = ?", (rec_id,))

            except Exception as e:
                result.errors.append(f"恢复失败 [{file_name}]: {str(e)}")

        conn.commit()
        conn.close()
        return result

    def get_history(self, days: int = 7) -> List[OperationRecord]:
        """
        获取操作历史

        Args:
            days: 查询天数范围

        Returns:
            操作记录列表
        """
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        conn = sqlite3.connect(self._db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, operation_type, source_path, target_path, file_name, file_size, timestamp, batch_id, is_undone
            FROM operation_log WHERE timestamp >= ?
            ORDER BY timestamp DESC
        """, (cutoff,))

        records = []
        for row in cursor.fetchall():
            records.append(OperationRecord(
                id=row[0], operation_type=row[1], source_path=row[2],
                target_path=row[3], file_name=row[4], file_size=row[5],
                timestamp=row[6], batch_id=row[7], is_undone=bool(row[8])
            ))
        conn.close()
        return records
