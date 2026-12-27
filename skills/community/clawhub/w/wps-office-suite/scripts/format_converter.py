# 格式转换脚本 v2.2 - 三引擎支持（v5.7.0 补齐纯 Python PDF 导出 + MSOFFICE COM 正确路由）
import argparse
import json
import sys
from pathlib import Path

from wps_common import (get_wps, release_wps, get_ms_word, get_ms_excel,
                        get_ms_ppt, release_ms, safe_path, detect_engine)


def _fail(error_id: str, message: str) -> dict:
    return {"success": False, "error_id": error_id, "error": f"【{error_id}】{message}"}


def _office_app(ext: str, engine: str):
    """按引擎与文档类型返回正确的 COM 对象与释放函数（v5.2.5 三槽位一致）。"""
    if engine == "WPS":
        return get_wps(), release_wps
    if engine == "MSOFFICE":
        if ext == ".docx":
            return get_ms_word(), release_ms
        if ext == ".xlsx":
            return get_ms_excel(), release_ms
        if ext == ".pptx":
            return get_ms_ppt(), release_ms
    return None, None


def convert_format(input_path: str, output_format: str, output_path: str = "") -> dict:
    """单文件格式转换（自动选择引擎；PURE + pdf 走纯本地渲染器）"""
    try:
        filepath = safe_path(input_path).resolve()
        if not filepath.exists():
            return _fail("E003", f"文件不存在: {filepath}")

        engine = detect_engine()
        ext = filepath.suffix.lower()
        target = Path(output_path).resolve() if output_path else filepath.with_suffix(f".{output_format}")

        # v5.7.0：无 Office 时 docx/xlsx/pptx → pdf 走纯 Python 渲染路径
        if engine == "PURE" and output_format == "pdf" and ext in (".docx", ".xlsx", ".pptx"):
            from pdf_render import export_pdf
            result = export_pdf(str(filepath), str(target))
            if not result.get("success"):
                return _fail(result.get("error_id", "E016"),
                             result.get("error", "纯本地 PDF 导出失败"))
            result["engine"] = result.get("engine", "PURE")
            return result

        # Word 转换
        if ext == ".docx":
            fmt_map = {"pdf": 17, "txt": 7, "html": 8}
            fmt = fmt_map.get(output_format)
            if fmt is None:
                return _fail("E015", f"Word 不支持转 {output_format}，支持: {list(fmt_map.keys())}")
            if engine in ("WPS", "MSOFFICE"):
                app, release = _office_app(ext, engine)
                doc = app.Documents.Open(str(filepath))
                try:
                    doc.SaveAs(str(target), fmt)
                finally:
                    doc.Close()
                    release()
            else:
                return _fail("E004", f"纯 Python 模式不支持 Word 转 {output_format}，请安装 WPS 或 MS Office")

        # Excel 转换
        elif ext == ".xlsx":
            fmt_map = {"csv": 6, "pdf": 0, "xlsx": 51}
            fmt = fmt_map.get(output_format)
            if fmt is None:
                return _fail("E015", f"Excel 不支持转 {output_format}，支持: csv/pdf/xlsx")
            if engine in ("WPS", "MSOFFICE"):
                app, release = _office_app(ext, engine)
                wb = app.Workbooks.Open(str(filepath))
                try:
                    wb.SaveAs(str(target), fmt)
                finally:
                    wb.Close()
                    release()
            else:
                return _fail("E004", f"纯 Python 模式不支持 Excel 转 {output_format}，请安装 WPS 或 MS Office")

        # PPT 转换
        elif ext == ".pptx":
            fmt_map = {"pdf": 32, "png": 17, "jpg": 17}
            fmt = fmt_map.get(output_format)
            if fmt is None:
                return _fail("E015", f"PPT 不支持转 {output_format}，支持: pdf/png/jpg")
            if engine in ("WPS", "MSOFFICE"):
                app, release = _office_app(ext, engine)
                ppt = app.Presentations.Open(str(filepath))
                try:
                    ppt.SaveAs(str(target), fmt)
                finally:
                    ppt.Close()
                    release()
            else:
                return _fail("E004", f"纯 Python 模式不支持 PPT 转 {output_format}，请安装 WPS 或 MS Office")

        else:
            return _fail("E015", f"不支持的文件类型: {ext}")

        return {"success": True, "path": str(target), "engine": engine}

    except Exception as e:
        return _fail("E014", str(e))


def batch_convert(input_dir: str, input_format: str, output_format: str) -> dict:
    """批量转换（带逐文件进度）"""
    try:
        input_dir = Path(input_dir).resolve()
        if not input_dir.exists() or not input_dir.is_dir():
            return _fail("E003", f"目录不存在: {input_dir}")

        files = list(input_dir.glob(f"*.{input_format}"))
        files = [f for f in files if not f.name.startswith("~$")]

        if not files:
            return {"success": True, "message": f"目录内没有 .{input_format} 文件", "results": []}

        engine = detect_engine()
        results = []
        success_count = 0

        for idx, f in enumerate(files, start=1):
            result = convert_format(str(f), output_format)
            result["index"] = f"{idx}/{len(files)}"
            result["file"] = f.name
            if result.get("success"):
                success_count += 1
            results.append(result)

        return {
            "success": True,
            "engine": engine,
            "total": len(files),
            "success_count": success_count,
            "fail_count": len(files) - success_count,
            "message": f"转换完成：{success_count}/{len(files)} 个文件成功",
            "results": results,
        }

    except Exception as e:
        return _fail("E014", str(e))


def main():
    print("⚠️ [deprecated] format_converter 已合并到 python scripts/wps convert，旧脚本仍可用，将于 v6.0.0 移除", file=sys.stderr)
    parser = argparse.ArgumentParser(description="格式转换 v2.2")
    sub = parser.add_subparsers(dest="command", required=True)

    p_convert = sub.add_parser("convert", help="单文件转换")
    p_convert.add_argument("--input", required=True, help="输入文件路径")
    p_convert.add_argument("--output-format", required=True, help="目标格式")
    p_convert.add_argument("--output", default="", help="输出文件路径（可选）")

    p_batch = sub.add_parser("batch", help="批量转换")
    p_batch.add_argument("--input-dir", required=True, help="输入目录")
    p_batch.add_argument("--input-format", required=True, help="源格式")
    p_batch.add_argument("--output-format", required=True, help="目标格式")

    args = parser.parse_args()

    try:
        if args.command == "convert":
            result = convert_format(args.input, args.output_format, args.output)
        elif args.command == "batch":
            result = batch_convert(args.input_dir, args.input_format, args.output_format)
        else:
            result = _fail("E015", f"未知命令: {args.command}")

        print(json.dumps(result, ensure_ascii=False, default=str))
        if not result.get("success"):
            sys.exit(1)
    finally:
        release_wps()
        release_ms()


if __name__ == "__main__":
    main()
