"""client.py — short-lived CLI client for local-invoice-ocr.

Syncs runtime scripts to the temp dir, ensures the server is running,
sends one request per file over the named pipe, then writes the Excel
expense sheet and prints a Chinese summary.

Exit codes: 0 success | 1 general error | 2 connection error | 3 model downloading (--continue)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from multiprocessing.connection import Client
from pathlib import Path

SKILL_NAME = "local-invoice-ocr"
PIPE_ADDRESS = rf"\\.\pipe\{SKILL_NAME}"
AUTHKEY = SKILL_NAME.encode("utf-8")

BASE_DIR = Path.home() / ".openvino"
TEMP_DIR = BASE_DIR / "temp" / SKILL_NAME
LOG_DIR = BASE_DIR / "log"
PENDING_FILE = BASE_DIR / f"{SKILL_NAME}-pending-request.json"

SYNC_FILES = ["server.py", "invoice_engine.py", "model_download.py", "info.json"]
DOWNLOAD_WAIT_TIMEOUT = 8 * 60
ERROR_RETRY_MAX = 1

DOC_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff", ".pdf"}

EXCEL_HEADERS = [
    "发票代码", "发票号码", "发票日期", "查验结果", "序号",
    "购买方名称", "购买方纳税号", "购买方地址电话", "购买方开户行帐号",
    "销售方名称", "销售方纳税号", "销售方地址电话", "销售方开户行帐号",
    "税前金额", "税额", "税后金额", "查验次数", "校验码", "备注",
    "货物名称", "货物型号", "货物单位", "货物数量", "货物单价",
    "货物金额", "货物税额", "货物税率",
    "报销类别", "票据类型", "文件名", "页",
]
HEADER_KEYS = [
    "invoice_code", "invoice_no", "invoice_date", None, None,
    "buyer", "buyer_tax_id", "buyer_addr_tel", "buyer_bank_account",
    "seller", "seller_tax_id", "seller_addr_tel", "seller_bank_account",
    "amount", "tax", "total", None, "check_code", "remark",
]
ITEM_KEYS = ["name", "model", "unit", "quantity", "unit_price", "amount", "tax", "tax_rate"]
TAIL_KEYS = ["category", "invoice_type", "file", "page"]


def _configure_stream_encoding(stream) -> None:
    reconfigure = getattr(stream, "reconfigure", None)
    if callable(reconfigure):
        reconfigure(encoding="utf-8")


_configure_stream_encoding(sys.stdout)
_configure_stream_encoding(sys.stderr)


class Log:
    def __init__(self) -> None:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        ts = time.strftime("%Y%m%d-%H%M%S")
        self.path = LOG_DIR / f"{SKILL_NAME}-client-py-{ts}.log"
        self._fh = open(self.path, "a", encoding="utf-8")

    def __call__(self, msg: str) -> None:
        line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [client pid={os.getpid()}] {msg}"
        self._fh.write(line + "\n")
        self._fh.flush()


LOG = Log()


def _progress(msg: str) -> None:
    """Live progress goes to stderr so agent hosts can stream it while
    stdout stays clean for the final summary / JSON payload."""
    print(msg, file=sys.stderr, flush=True)


# ---------------- pipe helpers ----------------

def _send(payload: dict, retries: int = 3):
    last_exc = None
    for _ in range(retries):
        try:
            with Client(PIPE_ADDRESS, authkey=AUTHKEY) as conn:
                conn.send(payload)
                return conn.recv()
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            time.sleep(0.5)
    raise ConnectionError(f"pipe communication failed: {last_exc}")


def _try_status() -> dict | None:
    try:
        with Client(PIPE_ADDRESS, authkey=AUTHKEY) as conn:
            conn.send({"op": "status"})
            return conn.recv()
    except Exception:  # noqa: BLE001
        return None


# ---------------- server lifecycle ----------------

def _scripts_digest(src_dir: Path) -> str:
    h = hashlib.sha256()
    for name in SYNC_FILES:
        h.update((src_dir / name).read_bytes())
    return h.hexdigest()


def _sync_scripts() -> None:
    """Copy runtime files to the temp dir; restart the server on changes."""
    script_dir = Path(__file__).resolve().parent
    skill_root = script_dir.parent
    TEMP_DIR.mkdir(parents=True, exist_ok=True)

    digest = hashlib.sha256()
    for name in SYNC_FILES:
        src = script_dir / name if (script_dir / name).exists() else skill_root / name
        digest.update(src.read_bytes())
    new_digest = digest.hexdigest()

    marker = TEMP_DIR / ".scripts-sha256"
    old_digest = marker.read_text().strip() if marker.exists() else ""
    if new_digest == old_digest and all((TEMP_DIR / n).exists() for n in SYNC_FILES):
        return

    if _try_status() is not None:
        LOG("scripts changed; shutting down old server")
        try:
            _send({"op": "shutdown", "timeout": 10.0}, retries=1)
        except Exception:  # noqa: BLE001
            pass
        time.sleep(1.0)

    for name in SYNC_FILES:
        src = script_dir / name if (script_dir / name).exists() else skill_root / name
        shutil.copy2(src, TEMP_DIR / name)
    marker.write_text(new_digest)
    LOG(f"scripts synced to {TEMP_DIR}")


def _spawn_server() -> None:
    DETACHED_PROCESS = 0x00000008
    CREATE_NEW_PROCESS_GROUP = 0x00000200
    CREATE_NO_WINDOW = 0x08000000
    # pythonw.exe never allocates a console — no black window can flash up
    # regardless of how the host launched us.
    exe = Path(sys.executable).with_name("pythonw.exe")
    if not exe.exists():
        exe = Path(sys.executable)
    subprocess.Popen(
        [str(exe), str(TEMP_DIR / "server.py")],
        cwd=str(TEMP_DIR),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW,
        close_fds=True,
    )
    LOG("server spawned")


def _ensure_server() -> None:
    _sync_scripts()
    if _try_status() is None:
        _spawn_server()


def _wait_ready(argv: list[str]) -> None:
    deadline = time.time() + DOWNLOAD_WAIT_TIMEOUT
    printed_state = ""
    retries = 0
    while time.time() < deadline:
        st = _try_status()
        if st is None:
            time.sleep(1.0)
            continue
        state = st.get("state", "")
        if state == "running":
            return
        if state == "error":
            err = (st.get("error") or "")[-800:]
            if retries < ERROR_RETRY_MAX:
                retries += 1
                LOG(f"server error, retry {retries}: {err}")
                try:
                    _send({"op": "shutdown"}, retries=1)
                except Exception:  # noqa: BLE001
                    pass
                time.sleep(2.0)
                _spawn_server()
                continue
            print("服务初始化失败:")
            print(err)
            print(f"完整日志见: {LOG_DIR}")
            sys.exit(1)
        if state != printed_state:
            if state == "downloading":
                _progress("首次运行, 正在下载本地模型 (约1.1GB), 请耐心等待...")
            elif state == "loading":
                _progress("正在加载本地模型 (OpenVINO)...")
            printed_state = state
        time.sleep(1.5)
    PENDING_FILE.write_text(json.dumps({"argv": argv}, ensure_ascii=False), encoding="utf-8")
    print("模型正在下载, 请用命令 'scripts\\run.ps1 --continue' 继续运行")
    sys.exit(3)


# ---------------- input & output ----------------

def _collect_files(inputs: list[str]) -> list[Path]:
    files: list[Path] = []
    for item in inputs:
        p = Path(item).expanduser()
        if p.is_dir():
            files.extend(
                f for f in sorted(p.rglob("*"))
                if f.is_file() and f.suffix.lower() in DOC_EXTS
            )
        elif p.is_file():
            if p.suffix.lower() in DOC_EXTS:
                files.append(p)
            else:
                print(f"跳过不支持的文件类型: {p.name}")
        else:
            print(f"找不到路径: {item}")
            sys.exit(1)
    seen = set()
    unique = []
    for f in files:
        if f not in seen:
            seen.add(f)
            unique.append(f)
    return unique


def _mark_duplicates(records: list[dict]) -> None:
    # 发票号码只在同一发票代码内唯一, 查重键用 代码+号码 组合
    by_key: dict[str, list[dict]] = {}
    for r in records:
        r.setdefault("remark", None)
        no = r.get("invoice_no")
        if no:
            key = f"{r.get('invoice_code') or ''}-{no}"
            by_key.setdefault(key, []).append(r)
    for key, group in by_key.items():
        if len(group) > 1:
            no = group[0].get("invoice_no")
            for r in group:
                r["remark"] = f"疑似重复: 发票号码 {no} 出现 {len(group)} 次"


def _write_excel(records: list[dict], out_path: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    wb = Workbook()
    ws = wb.active
    ws.title = "发票台账"

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="2F5496")
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.append(EXCEL_HEADERS)
    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
        cell.border = border

    def header_cells(r: dict, seq: int) -> list:
        cells = []
        for k in HEADER_KEYS:
            if k is not None:
                cells.append(r.get(k))
            else:
                cells.append(None)
        cells[3] = "未查验"   # 查验结果: 本skill不联网查验
        cells[4] = seq
        cells[16] = ""        # 查验次数
        # 备注列 = 票面备注 + 系统标记(疑似重复等)
        cells[18] = " ; ".join(x for x in (r.get("note"), r.get("remark")) if x) or None
        return cells

    # 一张发票多行货物: 表头字段只填在首行, 合计不重复累加
    data_rows = 0
    for seq, r in enumerate(records, start=1):
        items = r.get("items") or []
        if not items:
            items = [dict.fromkeys(ITEM_KEYS)]
        for j, it in enumerate(items):
            head = header_cells(r, seq) if j == 0 else [None] * len(HEADER_KEYS)
            item_cells = [it.get(k) for k in ITEM_KEYS]
            tail = [r.get(k) for k in TAIL_KEYS] if j == 0 else [None] * len(TAIL_KEYS)
            ws.append(head + item_cells + tail)
            data_rows += 1

    money_cols = {"N", "O", "P", "X", "Y", "Z"}
    for row in ws.iter_rows(min_row=2, max_row=1 + data_rows):
        for cell in row:
            cell.border = border
            if cell.column_letter in money_cols and cell.value is not None:
                cell.number_format = "#,##0.00"

    total_row = 2 + data_rows
    ws.cell(row=total_row, column=1, value="合计").font = Font(bold=True)
    for col in ("N", "O", "P"):
        c = ws.cell(row=total_row, column=ws[f"{col}1"].column,
                    value=f"=SUM({col}2:{col}{total_row - 1})" if data_rows else 0)
        c.font = Font(bold=True)
        c.number_format = "#,##0.00"
        c.border = border

    widths = [12, 22, 12, 9, 6,
              26, 20, 30, 30,
              26, 20, 30, 30,
              11, 10, 11, 9, 22, 26,
              24, 18, 8, 9, 11, 11, 10, 9,
              10, 14, 22, 5]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = w
    ws.freeze_panes = "F2"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)


# ---------------- main ----------------

def _parse_args(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="run.ps1", add_help=True)
    ap.add_argument("inputs", nargs="*", help="发票图片/PDF文件或文件夹")
    ap.add_argument("-o", "--output", help="输出Excel路径")
    ap.add_argument("--json", action="store_true", help="以JSON输出结果(供Agent解析)")
    ap.add_argument("--fast", action="store_true", help="快速模式: 只抽核心字段, 约快3倍")
    ap.add_argument("--no-excel", action="store_true", help="只识别不写Excel")
    ap.add_argument("--continue", dest="cont", action="store_true", help="继续上次因下载中断的请求")
    ap.add_argument("--status", action="store_true", help="查看本地服务状态")
    ap.add_argument("--shutdown", action="store_true", help="关闭本地服务")
    return ap.parse_args(argv)


def main(argv: list[str]) -> int:
    args = _parse_args(argv)

    if args.status:
        st = _try_status()
        print(json.dumps(st or {"state": "not_running"}, ensure_ascii=False))
        return 0
    if args.shutdown:
        try:
            _send({"op": "shutdown"}, retries=1)
            print("已请求关闭本地服务")
        except Exception:  # noqa: BLE001
            print("本地服务未在运行")
        return 0

    effective_argv = [a for a in argv if a != "--continue"]
    if args.cont:
        if not PENDING_FILE.exists():
            print("没有待继续的请求")
            return 1
        pending = json.loads(PENDING_FILE.read_text(encoding="utf-8"))
        effective_argv = [a for a in pending.get("argv", []) if a != "--continue"]
        args = _parse_args(effective_argv)

    if not args.inputs:
        print("用法: scripts\\run.ps1 <发票文件或文件夹> [-o 输出.xlsx] [--json]")
        return 1

    files = _collect_files(args.inputs)
    if not files:
        print("没有找到可识别的发票文件 (支持 jpg/png/bmp/webp/tif/pdf)")
        return 1

    _ensure_server()
    _wait_ready(effective_argv)
    if PENDING_FILE.exists():
        PENDING_FILE.unlink()

    records: list[dict] = []
    failures: list[dict] = []
    t0 = time.time()
    for i, f in enumerate(files, start=1):
        _progress(f"[{i}/{len(files)}] 识别中: {f.name}")
        try:
            resp = _send({"op": "request", "path": str(f), "fast": args.fast})
        except ConnectionError as exc:
            LOG(f"connection lost: {exc}")
            print(f"与本地服务通信失败: {exc}")
            print(f"日志: {LOG_DIR}")
            return 2
        if not resp.get("ok"):
            failures.append({"file": f.name, "error": resp.get("error")})
            _progress(f"  × 失败: {resp.get('error')}")
            continue
        recs = resp.get("records", [])
        if not recs:
            _progress("  - 未识别到票据内容, 已跳过")
        for r in recs:
            total = r.get("total")
            total_s = f"{total:,.2f}" if isinstance(total, (int, float)) else "?"
            _progress(f"  ✓ {r.get('invoice_type') or '票据'} | 价税合计 ¥{total_s} | {r.get('category')} | 用时 {r.get('llm_seconds', 0) + r.get('ocr_seconds', 0):.0f}s")
        records.extend(recs)

    _mark_duplicates(records)

    out_path = None
    if records and not args.no_excel:
        if args.output:
            out_path = Path(args.output).expanduser()
        else:
            base = files[0].parent if len(files) == 1 else Path(args.inputs[0]).expanduser()
            if base.is_file():
                base = base.parent
            out_path = base / f"发票汇总_{time.strftime('%Y%m%d_%H%M%S')}.xlsx"
        _write_excel(records, out_path)

    grand_total = round(sum(r["total"] for r in records if isinstance(r.get("total"), (int, float))), 2)
    dup_count = sum(1 for r in records if r.get("remark"))

    if args.json:
        print(json.dumps({
            "ok": True,
            "count": len(records),
            "total_amount": grand_total,
            "duplicates": dup_count,
            "excel": str(out_path) if out_path else None,
            "records": records,
            "failures": failures,
            "elapse_seconds": round(time.time() - t0, 1),
        }, ensure_ascii=False))
    else:
        print()
        print(f"识别完成: {len(records)} 张票据 | 合计金额 ¥{grand_total:,.2f} | 耗时 {time.time() - t0:.0f} 秒")
        if dup_count:
            print(f"⚠ 发现 {dup_count} 条疑似重复发票, 已在Excel备注列标记")
        if failures:
            print(f"× {len(failures)} 个文件识别失败: " + ", ".join(x["file"] for x in failures))
        if out_path:
            print(f"报销单已生成: {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
