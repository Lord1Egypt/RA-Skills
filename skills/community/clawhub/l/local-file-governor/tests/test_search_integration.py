"""Search Engine 集成测试"""
import os
import sys
import tempfile
import yaml
import shutil

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.engines.search_engine import SearchEngine


def test_search_engine_integration():
    """检索引擎联通测试"""
    config = yaml.safe_load(
        open('config/default_config.yaml', 'r', encoding='utf-8')
    )
    engine = SearchEngine(config.get('default', {}))

    # 创建测试目录和文件
    test_dir = tempfile.mkdtemp(prefix='fg_search_test_')
    files = ['财务报表2025.docx', '产品需求文档PRD.docx', '会议纪要0601.pdf', '测试数据.xlsx']
    for f in files:
        with open(os.path.join(test_dir, f), 'w', encoding='utf-8') as fh:
            fh.write(f'test content of {f}')

    try:
        # 测试 rebuild_index（元数据索引构建）
        print('=== rebuild_index ===')
        count = engine.rebuild_index([], scan_roots=[test_dir])
        print(f'  indexed: {count}')
        assert count >= 0, "rebuild_index should return >= 0"

        # 测试元数据检索
        print('=== search (metadata) ===')
        results = engine.search('财务')
        print(f'  results for [财务]: {len(results)}')
        for r in results:
            print(f'    {r.file_name} score={r.score}')

        # 测试 search_project
        print('=== search_project ===')
        proj_results = engine.search_project('test')
        print(f'  project results: {len(proj_results)}')

        # 测试 get_index_stats
        print('=== get_index_stats ===')
        stats = engine.get_index_stats()
        print(f'  stats: {stats}')
        assert 'metadata' in stats or 'vector' in stats, "stats should have index info"

        # 测试 notify_file_changed
        print('=== notify_file_changed ===')
        new_file = os.path.join(test_dir, '新增文档.docx')
        with open(new_file, 'w') as fh:
            fh.write('new doc')
        engine.notify_file_changed(new_file)
        print('  notify OK')

        # 测试 notify_file_removed
        print('=== notify_file_removed ===')
        engine.notify_file_removed(new_file)
        print('  remove OK')

        print('\n检索引擎联通测试全部通过!')
    finally:
        shutil.rmtree(test_dir, ignore_errors=True)


if __name__ == '__main__':
    test_search_engine_integration()
