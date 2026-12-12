"""
FileGovernor - 主入口/CLI 调度模块

提供命令行接口，注册各子命令并调度对应业务引擎。
"""

import argparse
import sys
import os
import json
from pathlib import Path
from datetime import datetime

# 将项目根目录加入 sys.path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def load_config():
    """加载配置文件"""
    import yaml
    config_path = PROJECT_ROOT / "config" / "default_config.yaml"
    blacklist_path = PROJECT_ROOT / "config" / "system_blacklist.yaml"

    config = {}
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            config["default"] = yaml.safe_load(f)
    if blacklist_path.exists():
        with open(blacklist_path, "r", encoding="utf-8") as f:
            config["blacklist"] = yaml.safe_load(f)
    return config


def cmd_init(args):
    """初始化配置与分区扫描"""
    from src.engines.partition_manager import PartitionManager
    from src.core.security_guard import SecurityGuard
    from src.engines.search_engine import SearchEngine

    print("[FileGovernor] 正在初始化...")
    config = load_config()

    # 初始化安全防护层
    guard = SecurityGuard(config.get("blacklist", {}))
    print("[安全] 系统核心文件黑名单已加载")

    # 扫描分区
    pm = PartitionManager(config.get("default", {}))
    pm.set_security_guard(guard)
    partitions = pm.scan_partitions()
    print(f"[分区] 检测到 {len(partitions)} 个磁盘分区:")
    for p in partitions:
        status = "系统盘(已保护)" if p.is_system else ("已锁定" if p.is_locked else "可用")
        print(f"  {p.drive_letter}: {p.label} - 剩余 {p.free_space_gb:.1f}GB - {status}")

    # 获取默认归档盘
    default_drive = pm.get_default_archive_drive()
    print(f"[归档] 默认归档盘: {default_drive}")

    # 构建索引
    print("[索引] 正在构建文件索引（首次初始化）...")
    try:
        engine = SearchEngine(config.get("default", {}))
        scan_roots = pm.get_scan_roots()
        index_count = engine.rebuild_index(
            [p for p in pm.get_scannable_partitions()],
            scan_roots=scan_roots
        )
        print(f"[索引] 已索引 {index_count} 个文件")
    except Exception as e:
        print(f"[索引] 构建异常（不影响基本功能）: {e}")

    # 启动文件监听（可选）
    if getattr(args, 'watch', False):
        print("[监听] 正在启动文件变更监听...")
        try:
            from src.index.index_coordinator import IndexCoordinator
            watch_dirs = pm.get_scan_roots()
            coordinator = IndexCoordinator(
                config=config.get("default", {}),
                guard=guard,
                watch_dirs=watch_dirs
            )
            started = coordinator.start_watching()
            if started:
                print(f"[监听] 已启动，监听 {len(watch_dirs)} 个目录")
                print("[监听] 按 Ctrl+C 停止监听...")
                try:
                    import time
                    while True:
                        time.sleep(1)
                except KeyboardInterrupt:
                    coordinator.stop_watching()
                    print("\n[监听] 已停止")
            else:
                print("[监听] 启动失败（可能缺少 watchdog 模块）")
        except Exception as e:
            print(f"[监听] 启动异常: {e}")
    else:
        print("[提示] 使用 --watch 启动实时文件监听")

    print("[FileGovernor] 初始化完成。系统目录已物理隔离，所有操作均可撤销。")
    return {"status": "initialized", "partitions": len(partitions), "archive_drive": default_drive}


def cmd_clean(args):
    """执行垃圾扫描与隔离"""
    from src.engines.garbage_cleaner import GarbageCleaner
    from src.engines.partition_manager import PartitionManager
    from src.core.security_guard import SecurityGuard
    from src.core.undo_manager import UndoManager

    config = load_config()
    guard = SecurityGuard(config.get("blacklist", {}))
    pm = PartitionManager(config.get("default", {}))
    pm.set_security_guard(guard)
    pm.scan_partitions()
    cleaner = GarbageCleaner(config.get("default", {}), guard)

    partitions = pm.get_scannable_partitions()
    junk_files = cleaner.scan_junk_files(partitions)

    total_size = sum(item.size_bytes for item in junk_files)

    # JSON 输出模式（供 Agent/Skill UI 解析）
    if getattr(args, 'json', False) and args.dry_run:
        # 预览模式 + JSON：仅输出扫描结果
        result_data = {
            "status": "scan_complete",
            "total_count": len(junk_files),
            "total_size_mb": round(total_size / 1024 / 1024, 2),
            "files": [
                {
                    "path": item.file_path,
                    "name": item.file_name,
                    "size_kb": round(item.size_bytes / 1024, 1),
                    "source": item.source,
                    "category": item.category,
                }
                for item in junk_files[:200]  # 限制输出量
            ]
        }
        print(json.dumps(result_data, ensure_ascii=False, indent=2))
        return result_data

    # 人类可读输出
    print(f"[FileGovernor] 扫描发现 {len(junk_files)} 个垃圾文件:")
    for item in junk_files[:50]:  # 控制台最多显示50条
        print(f"  [{item.source}] {item.file_path} ({item.size_bytes / 1024 / 1024:.1f}MB)")
    if len(junk_files) > 50:
        print(f"  ... 还有 {len(junk_files) - 50} 个文件（使用 --json 查看完整列表）")
    print(f"[汇总] 总计可清理: {total_size / 1024 / 1024:.1f}MB")

    if not args.dry_run:
        # 交互确认模式
        if getattr(args, 'interactive', False):
            confirm = input(f"\n确认将 {len(junk_files)} 个文件移入隔离仓？(y/N): ")
            if confirm.lower() != 'y':
                print("[取消] 用户取消操作")
                return {"status": "cancelled"}

        print("[操作] 记录撤销日志并移入隔离仓...")
        undo_mgr = UndoManager(config.get("default", {}))
        batch_id = f"clean_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        for item in junk_files:
            undo_mgr.record_operation(
                operation_type="quarantine",
                source_path=item.file_path,
                target_path="",
                file_name=item.file_name,
                file_size=item.size_bytes,
                batch_id=batch_id
            )

        result = cleaner.quarantine_files(junk_files)

        if getattr(args, 'json', False):
            # 执行模式 + JSON：输出执行结果
            result_data = {
                "status": "executed",
                "total_count": len(junk_files),
                "total_size_mb": round(total_size / 1024 / 1024, 2),
                "quarantined": result.moved_count,
                "quarantine_path": result.quarantine_path,
                "batch_id": batch_id,
            }
            print(json.dumps(result_data, ensure_ascii=False, indent=2))
            return result_data

        print(f"[完成] 已隔离 {result.moved_count} 个文件至 {result.quarantine_path}")
        print(f"[撤销] 批次ID: {batch_id}")
        return {"status": "cleaned", "count": result.moved_count, "batch_id": batch_id}
    else:
        print("[预览模式] 未执行任何文件操作。使用 --execute 执行清理。")
        return {"status": "preview", "count": len(junk_files),
                "total_size_mb": round(total_size / 1024 / 1024, 2)}


def cmd_archive(args):
    """执行 AI 智能归档"""
    from src.engines.ai_archiver import AIArchiver
    from src.engines.partition_manager import PartitionManager
    from src.core.security_guard import SecurityGuard
    from src.core.undo_manager import UndoManager
    from src.engines.search_engine import SearchEngine

    config = load_config()
    guard = SecurityGuard(config.get("blacklist", {}))
    pm = PartitionManager(config.get("default", {}))
    pm.set_security_guard(guard)
    pm.scan_partitions()
    archiver = AIArchiver(config.get("default", {}), guard)

    print("[阶段1] 后台分片扫描与 AI 分类中...")
    classification = archiver.scan_and_classify(pm.get_scannable_partitions())
    duplicates = archiver.detect_duplicates(pm.get_scannable_partitions())

    # JSON 输出模式（供 Agent/Skill UI 解析）- 仅预览时
    if getattr(args, 'json', False) and not getattr(args, 'execute', False):
        result_data = {
            "status": "analyzed",
            "doc_count": classification.doc_count,
            "image_count": classification.image_count,
            "duplicate_groups": len(duplicates),
            "categories": {
                cat: len(files) for cat, files in classification.doc_classifications.items() if files
            },
            "sample_files": {
                cat: [os.path.basename(f) for f in files[:5]]
                for cat, files in classification.doc_classifications.items() if files
            }
        }
        print(json.dumps(result_data, ensure_ascii=False, indent=2))
        return result_data

    # 人类可读输出
    print(f"[分类] 文档: {classification.doc_count}, 图片: {classification.image_count}")
    print(f"[重复] 发现 {len(duplicates)} 组重复文件")
    print("[阶段2] 操作清单:")
    for category, files in classification.doc_classifications.items():
        if files:
            print(f"  [{category}] {len(files)} 个文档")

    if not getattr(args, 'execute', False):
        print("[预览模式] 以上为归档计划。使用 --execute 确认执行。")
        return {"status": "analyzed", "docs": classification.doc_count,
                "images": classification.image_count, "duplicates": len(duplicates)}

    # 执行归档
    print("[阶段3] 执行归档操作...")
    # 确定归档盘
    archive_drive = pm.get_default_archive_drive()
    if not archive_drive:
        archive_drive = "D:"
        print(f"[提示] 未设置归档盘，使用默认: {archive_drive}")

    # 初始化撤销管理器
    undo_mgr = UndoManager(config.get("default", {}))
    batch_id = f"archive_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    # 计算归档目标路径（与 execute_archive 逻辑一致）
    archive_root = os.path.join(
        archive_drive.rstrip("\\") + "\\",
        config.get("default", {}).get("archive", {}).get("root_dir_name", "本地AI归档库")
    )
    doc_dir = os.path.join(archive_root, config.get("default", {}).get("archive", {}).get("doc_subdir", "语义文档集"))

    # 记录操作日志（包含完整的 target_path）
    for category, files in classification.doc_classifications.items():
        cat_dir = os.path.join(doc_dir, category)
        for fp in files:
            target_path = os.path.join(cat_dir, os.path.basename(fp))
            undo_mgr.record_operation(
                operation_type="archive",
                source_path=fp,
                target_path=target_path,
                file_name=os.path.basename(fp),
                file_size=os.path.getsize(fp) if os.path.exists(fp) else 0,
                batch_id=batch_id
            )

    # 执行实际归档
    archive_result = archiver.execute_archive(classification, duplicates, archive_drive)
    print(f"[完成] 归档至: {archive_result.archive_path}")
    print(f"  已归档文档: {archive_result.archived_count} 个")
    print(f"  已隔离重复: {archive_result.duplicate_backup_count} 个")
    print(f"  跳过/失败: {archive_result.skipped_count} 个")
    print(f"[撤销] 批次ID: {batch_id}")

    # 触发索引构建
    print("[阶段4] 构建索引...")
    index_count = 0
    try:
        engine = SearchEngine(config.get("default", {}))
        index_count = engine.rebuild_index(
            [p for p in pm.get_scannable_partitions()],
            scan_roots=[archive_result.archive_path] if archive_result.archive_path else None
        )
        print(f"[索引] 已索引 {index_count} 个文件")
    except Exception as e:
        print(f"[索引] 构建异常（不影响已归档文件）: {e}")

    # 执行模式 + JSON 输出
    if getattr(args, 'json', False):
        result_data = {
            "status": "executed",
            "archive_path": archive_result.archive_path,
            "archived_count": archive_result.archived_count,
            "duplicate_backup_count": archive_result.duplicate_backup_count,
            "skipped_count": archive_result.skipped_count,
            "indexed_count": index_count,
            "batch_id": batch_id,
        }
        print(json.dumps(result_data, ensure_ascii=False, indent=2))
        return result_data

    return {"status": "archived", "archive_path": archive_result.archive_path,
            "docs": archive_result.archived_count, "batch_id": batch_id}


def cmd_search(args):
    """多模态检索"""
    from src.engines.search_engine import SearchEngine

    config = load_config()
    engine = SearchEngine(config.get("default", {}))

    results = engine.search(args.query, filters={"partition": args.partition} if getattr(args, 'partition', None) else None)

    result_data = {
        "status": "search_complete",
        "query": args.query,
        "count": len(results),
        "results": [r.to_dict() for r in results[:20]]
    }

    if getattr(args, 'json', False):
        print(json.dumps(result_data, ensure_ascii=False, indent=2))
    else:
        print(f"[FileGovernor] 搜索: {args.query}")
        print(f"[结果] 找到 {len(results)} 个匹配项:")
        for r in results[:20]:
            print(f"  [{r.file_type}] {r.file_path} - {r.match_reason} (score={r.score:.2f})")

    return result_data


def cmd_undo(args):
    """撤销操作"""
    from src.core.undo_manager import UndoManager

    print("[FileGovernor] 撤销操作...")
    config = load_config()
    undo_mgr = UndoManager(config.get("default", {}))

    if args.last:
        result = undo_mgr.undo_last(days=1)
    else:
        result = undo_mgr.undo_last(days=config.get("default", {}).get("undo", {}).get("max_days", 7))

    print(f"[撤销] 恢复 {result.restored_count} 个文件")
    if result.skipped_files:
        print(f"[跳过] {len(result.skipped_files)} 个文件因占用或已不存在而跳过")

    return {"status": "undone", "restored": result.restored_count, "skipped": len(result.skipped_files)}


def cmd_status(args):
    """查看状态与进度"""
    from src.core.scheduler import AsyncScheduler
    from src.core.disk_space_checker import DiskSpaceChecker
    from src.engines.search_engine import SearchEngine

    config = load_config()
    checker = DiskSpaceChecker()
    disk_info = checker.get_all_disks_info()

    print("[FileGovernor] 系统状态:")
    for disk in disk_info:
        print(f"  {disk['drive']}: {disk['free_gb']:.1f}GB 可用 / {disk['total_gb']:.1f}GB 总计 ({disk['usage_percent']:.0f}% 已用)")

    scheduler = AsyncScheduler()
    progress = scheduler.get_progress()
    print(f"\n[任务] 当前状态: {progress.status}")
    if progress.current_task:
        print(f"  正在执行: {progress.current_task}")
        print(f"  进度: {progress.percentage:.0f}%")

    # 索引统计
    print("\n[索引] 统计信息:")
    try:
        engine = SearchEngine(config.get("default", {}))
        stats = engine.get_index_stats()
        if "metadata" in stats:
            m = stats["metadata"]
            print(f"  元数据: {m.get('total_files', 0)} 个文件, {m.get('indexed_tokens', 0)} 个索引条目")
        if "vector" in stats:
            v = stats["vector"]
            print(f"  向量索引: {v.get('doc_vector_count', 0)} 个文档向量, {v.get('image_vector_count', 0)} 个图片向量")

        # 冷热淘汰检查
        from src.index.vector_index import VectorIndex
        vi = VectorIndex(config.get("default", {}))
        cold_months = config.get("default", {}).get("index", {}).get("cold_data_months", 3)
        removed = vi.cleanup_cold_data()
        if removed > 0:
            print(f"  [冷热淘汰] 已清理 {removed} 条 {cold_months}个月未访问的向量数据")
        else:
            print(f"  [冷热淘汰] 无过期数据（阈值: {cold_months}个月）")
    except Exception as e:
        print(f"  索引信息获取异常: {e}")

    result = {"status": "ok", "disks": disk_info}
    if getattr(args, 'json', False):
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def cmd_lock(args):
    """锁定分区"""
    from src.engines.partition_manager import PartitionManager

    config = load_config()
    pm = PartitionManager(config.get("default", {}))
    pm.lock_partition(args.drive.upper())
    print(f"[分区] 已锁定分区 {args.drive.upper()}，工具将不再扫描该分区。")
    return {"status": "locked", "drive": args.drive.upper()}


def cmd_unlock(args):
    """解锁分区"""
    from src.engines.partition_manager import PartitionManager

    config = load_config()
    pm = PartitionManager(config.get("default", {}))
    pm.unlock_partition(args.drive.upper())
    print(f"[分区] 已解锁分区 {args.drive.upper()}。")
    return {"status": "unlocked", "drive": args.drive.upper()}


def main():
    parser = argparse.ArgumentParser(
        prog="FileGovernor",
        description="端侧本地 AI 全链路文件治理 Skill"
    )
    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # init
    init_parser = subparsers.add_parser("init", help="初始化配置与分区扫描")
    init_parser.add_argument("--watch", action="store_true", help="启动实时文件变更监听")

    # clean
    clean_parser = subparsers.add_parser("clean", help="执行垃圾扫描与隔离")
    clean_parser.add_argument("--execute", dest="dry_run", action="store_false", default=True, help="执行清理（默认为预览模式）")
    clean_parser.add_argument("--json", action="store_true", help="以JSON格式输出扫描结果")
    clean_parser.add_argument("-i", "--interactive", action="store_true", help="执行前逐条确认")

    # archive
    archive_parser = subparsers.add_parser("archive", help="执行 AI 智能归档")
    archive_parser.add_argument("--execute", action="store_true", help="确认执行归档操作")
    archive_parser.add_argument("--json", action="store_true", help="以JSON格式输出分析结果")

    # search
    search_parser = subparsers.add_parser("search", help="多模态检索")
    search_parser.add_argument("query", type=str, help="搜索关键词/自然语言描述")
    search_parser.add_argument("--partition", "-p", type=str, help="指定分区过滤")
    search_parser.add_argument("--json", action="store_true", help="以JSON格式输出检索结果")

    # undo
    undo_parser = subparsers.add_parser("undo", help="撤销操作")
    undo_parser.add_argument("--last", action="store_true", help="仅撤销最近一次操作")

    # status
    status_parser = subparsers.add_parser("status", help="查看状态与进度")
    status_parser.add_argument("--json", action="store_true", help="以JSON格式输出")

    # lock
    lock_parser = subparsers.add_parser("lock", help="锁定分区")
    lock_parser.add_argument("drive", type=str, help="盘符（如 D）")

    # unlock
    unlock_parser = subparsers.add_parser("unlock", help="解锁分区")
    unlock_parser.add_argument("drive", type=str, help="盘符（如 D）")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    command_map = {
        "init": cmd_init,
        "clean": cmd_clean,
        "archive": cmd_archive,
        "search": cmd_search,
        "undo": cmd_undo,
        "status": cmd_status,
        "lock": cmd_lock,
        "unlock": cmd_unlock,
    }

    handler = command_map.get(args.command)
    if handler:
        result = handler(args)
        # 输出 JSON 结果供 Agent 消费
        print(f"\n__RESULT_JSON__:{json.dumps(result, ensure_ascii=False)}")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
