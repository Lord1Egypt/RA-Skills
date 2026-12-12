"""
FileGovernor HTTP Server

轻量级 HTTP API 服务，实现 Client/Server 架构。
Agent 工具可通过 HTTP 请求调用 Skill，无需直接执行 CLI。

使用方法：
    python src/server.py                 # 默认 8765 端口
    python src/server.py --port 9000     # 指定端口

API 端点：
    POST /api/clean     - 扫描/清理垃圾
    POST /api/archive   - AI 归档
    POST /api/search    - 文件检索
    POST /api/status    - 系统状态
    POST /api/undo      - 撤销操作
    POST /api/init      - 初始化
    GET  /api/health    - 健康检查
"""

import os
import sys
import json
import argparse
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from datetime import datetime

# 确保项目根目录在 sys.path 中
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.main import (
    load_config,
    cmd_init,
    cmd_clean,
    cmd_archive,
    cmd_search,
    cmd_status,
    cmd_undo,
)


class FileGovernorHandler(BaseHTTPRequestHandler):
    """HTTP 请求处理器"""

    def _set_headers(self, status_code=200, content_type="application/json"):
        self.send_response(status_code)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def _send_json(self, data: dict, status_code=200):
        self._set_headers(status_code)
        response = json.dumps(data, ensure_ascii=False, indent=2)
        self.wfile.write(response.encode("utf-8"))

    def _read_body(self) -> dict:
        content_length = int(self.headers.get("Content-Length", 0))
        if content_length > 0:
            body = self.rfile.read(content_length).decode("utf-8")
            try:
                return json.loads(body)
            except json.JSONDecodeError:
                return {}
        return {}

    def do_OPTIONS(self):
        """处理 CORS 预检请求"""
        self._set_headers(204)

    def do_GET(self):
        """处理 GET 请求"""
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            self._send_json({
                "status": "healthy",
                "service": "FileGovernor",
                "version": "1.0.0",
                "timestamp": datetime.now().isoformat()
            })
        elif path == "/api/status":
            self._handle_status({})
        else:
            self._send_json({"error": "Not Found", "path": path}, 404)

    def do_POST(self):
        """处理 POST 请求"""
        parsed = urlparse(self.path)
        path = parsed.path
        body = self._read_body()

        try:
            if path == "/api/clean":
                self._handle_clean(body)
            elif path == "/api/archive":
                self._handle_archive(body)
            elif path == "/api/search":
                self._handle_search(body)
            elif path == "/api/status":
                self._handle_status(body)
            elif path == "/api/undo":
                self._handle_undo(body)
            elif path == "/api/init":
                self._handle_init(body)
            else:
                self._send_json({"error": "Unknown endpoint", "path": path}, 404)
        except Exception as e:
            self._send_json({
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }, 500)

    def _handle_init(self, body: dict):
        """初始化"""
        class Args:
            watch = False

        try:
            result = cmd_init(Args())
            self._send_json({
                "status": "initialized",
                "result": str(result) if result else "ok",
                "timestamp": datetime.now().isoformat()
            })
        except Exception as e:
            self._send_json({"status": "error", "error": str(e)}, 500)

    def _handle_clean(self, body: dict):
        """清理扫描/执行"""
        class Args:
            execute = body.get("execute", False)
            json = True
            partition = body.get("partition", None)
            interactive = False

        from src.engines.garbage_cleaner import GarbageCleaner
        config = load_config()
        cleaner = GarbageCleaner(config.get("default", {}))
        junk_files = cleaner.scan_all_partitions()

        result_data = {
            "status": "executed" if Args.execute else "scan_complete",
            "total_count": len(junk_files),
            "total_size_mb": round(sum(f.size_kb for f in junk_files) / 1024, 2),
            "files": [f.to_dict() for f in junk_files[:20]],
            "timestamp": datetime.now().isoformat()
        }

        if Args.execute:
            from src.core.undo_manager import UndoManager
            undo_mgr = UndoManager(config.get("default", {}))
            batch_id = f"clean_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            for item in junk_files:
                undo_mgr.record_operation(
                    operation_type="quarantine",
                    source_path=item.file_path,
                    target_path="",
                    metadata={"batch_id": batch_id}
                )
            actual_result = cleaner.quarantine_files(junk_files)
            result_data["status"] = "executed"
            result_data["quarantined"] = actual_result.quarantined_count
            result_data["batch_id"] = batch_id

        self._send_json(result_data)

    def _handle_archive(self, body: dict):
        """AI 归档"""
        from src.engines.ai_archiver import AIArchiver
        config = load_config()
        archiver = AIArchiver(config.get("default", {}))

        execute = body.get("execute", False)
        classification = archiver.classify_documents()

        result_data = {
            "status": "analyzed" if not execute else "executed",
            "categories": {k: len(v) for k, v in classification.items()},
            "total_docs": sum(len(v) for v in classification.values()),
            "timestamp": datetime.now().isoformat()
        }

        if execute:
            archive_drive = archiver.get_default_archive_drive()
            duplicates = archiver.detect_duplicates()
            archive_result = archiver.execute_archive(classification, duplicates, archive_drive)
            result_data["status"] = "executed"
            result_data["archived"] = archive_result.archived_count

        self._send_json(result_data)

    def _handle_search(self, body: dict):
        """文件检索"""
        from src.engines.search_engine import SearchEngine
        query = body.get("query", "")
        if not query:
            self._send_json({"status": "error", "error": "Missing 'query' parameter"}, 400)
            return

        config = load_config()
        engine = SearchEngine(config.get("default", {}))
        filters = {"partition": body.get("partition")} if body.get("partition") else None
        results = engine.search(query, filters=filters)

        self._send_json({
            "status": "search_complete",
            "query": query,
            "count": len(results),
            "results": [r.to_dict() for r in results[:20]],
            "timestamp": datetime.now().isoformat()
        })

    def _handle_status(self, body: dict):
        """系统状态"""
        import psutil

        disks = []
        for part in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(part.mountpoint)
                disks.append({
                    "mount": part.mountpoint,
                    "total_gb": round(usage.total / (1024**3), 1),
                    "free_gb": round(usage.free / (1024**3), 1),
                    "used_percent": usage.percent
                })
            except PermissionError:
                continue

        self._send_json({
            "status": "ok",
            "disks": disks,
            "task_status": "idle",
            "timestamp": datetime.now().isoformat()
        })

    def _handle_undo(self, body: dict):
        """撤销操作"""
        from src.core.undo_manager import UndoManager
        config = load_config()
        undo_mgr = UndoManager(config.get("default", {}))

        result = undo_mgr.undo_last()
        self._send_json({
            "status": "undone" if result.restored_count > 0 else "nothing_to_undo",
            "restored_count": result.restored_count,
            "batch_id": result.batch_id if hasattr(result, 'batch_id') else None,
            "timestamp": datetime.now().isoformat()
        })

    def log_message(self, format, *args):
        """自定义日志格式"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {args[0] if args else ''}")


def run_server(port: int = 8765):
    """启动 HTTP 服务"""
    server = HTTPServer(("127.0.0.1", port), FileGovernorHandler)
    print("=" * 50)
    print(f"  FileGovernor HTTP Server")
    print(f"  地址: http://127.0.0.1:{port}")
    print(f"  健康检查: GET http://127.0.0.1:{port}/api/health")
    print("=" * 50)
    print()
    print("API 端点:")
    print(f"  POST /api/clean     - 扫描/清理垃圾")
    print(f"  POST /api/archive   - AI 智能归档")
    print(f"  POST /api/search    - 文件检索")
    print(f"  POST /api/status    - 系统状态")
    print(f"  POST /api/undo      - 撤销操作")
    print(f"  POST /api/init      - 初始化")
    print(f"  GET  /api/health    - 健康检查")
    print()
    print("示例调用:")
    print(f'  curl -X POST http://127.0.0.1:{port}/api/clean -H "Content-Type: application/json" -d "{{}}"')
    print(f'  curl -X POST http://127.0.0.1:{port}/api/search -H "Content-Type: application/json" -d "{{\\"query\\": \\"财务报表\\"}}"')
    print()
    print("按 Ctrl+C 停止服务")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[Server] 服务已停止")
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="FileGovernor HTTP Server")
    parser.add_argument("--port", type=int, default=8765, help="服务端口 (默认 8765)")
    args = parser.parse_args()
    run_server(args.port)
