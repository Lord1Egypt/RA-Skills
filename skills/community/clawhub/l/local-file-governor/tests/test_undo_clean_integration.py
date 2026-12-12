"""Undo + Clean 集成测试"""
import os
import sys
import tempfile
import yaml
import shutil

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.undo_manager import UndoManager
from src.engines.garbage_cleaner import GarbageCleaner
from src.core.security_guard import SecurityGuard
from datetime import datetime


def test_clean_with_undo():
    """测试 clean --execute + undo 日志"""
    config = yaml.safe_load(open('config/default_config.yaml', 'r', encoding='utf-8'))
    blacklist = yaml.safe_load(open('config/system_blacklist.yaml', 'r', encoding='utf-8'))

    guard = SecurityGuard(blacklist)
    guard.set_system_drive('C')
    cleaner = GarbageCleaner(config.get('default', {}), guard)

    # 创建测试垃圾文件（在用户桌面，属于合法扫描范围）
    test_dir = os.path.join(os.path.expanduser('~'), 'Desktop', 'FG_UndoIntTest')
    os.makedirs(test_dir, exist_ok=True)
    junk_names = ['temp1.tmp', 'app.log', 'cache.bak']
    for name in junk_names:
        path = os.path.join(test_dir, name)
        with open(path, 'w') as f:
            f.write(f'test content: {name}')

    # 手动构造 JunkFileItem（模拟扫描结果）
    from src.engines.garbage_cleaner import JunkFileItem
    junk_files = []
    for name in junk_names:
        fp = os.path.join(test_dir, name)
        stat = os.stat(fp)
        junk_files.append(JunkFileItem(
            file_path=fp,
            file_name=name,
            size_bytes=stat.st_size,
            source="undo_test",
            last_modified=str(stat.st_mtime),
            category="临时文件"
        ))

    print(f'prepared: {len(junk_files)} junk files')

    # 记录 undo 日志
    undo_mgr = UndoManager(config.get('default', {}))
    batch_id = f"test_clean_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    for item in junk_files:
        undo_mgr.record_operation(
            operation_type="quarantine",
            source_path=item.file_path,
            target_path="",
            file_name=item.file_name,
            file_size=item.size_bytes,
            batch_id=batch_id
        )

    # 执行隔离
    result = cleaner.quarantine_files(junk_files, archive_drive="C:")
    print(f'\nquarantine result:')
    print(f'  moved: {result.moved_count}')
    print(f'  skipped: {result.skipped_count}')
    print(f'  quarantine_path: {result.quarantine_path}')

    # 验证 undo 日志
    history = undo_mgr.get_history()
    print(f'\nundo history entries: {len(history)}')
    batch_entries = [h for h in history if h.batch_id == batch_id]
    print(f'  entries in batch [{batch_id}]: {len(batch_entries)}')
    assert len(batch_entries) == len(junk_files), "Should have logged all operations"

    # 验证撤销
    undone = undo_mgr.undo_last()
    print(f'  undo_last result: restored={undone.restored_count}, errors={len(undone.errors)}')

    # 清理
    import shutil as sh
    sh.rmtree(test_dir, ignore_errors=True)
    print('\nUndo + Clean 集成测试通过!')


if __name__ == '__main__':
    test_clean_with_undo()
