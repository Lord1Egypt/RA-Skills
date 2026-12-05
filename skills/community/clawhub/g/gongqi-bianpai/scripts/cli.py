"""统一命令行外壳：把散落的异常收成一句中文，并统一退出码。

为什么要有这一层：24 个脚本各自 `main()`，配置写坏、文件找不到、缺 openpyxl
时抛的是 Python 堆栈（FileNotFoundError / JSONDecodeError / KeyError）。
编计划的人不该读堆栈，也不该看到一个 traceback 之后仍拿到半成品文件。

退出码约定（供上层批处理判断，不要再自定义其它含义）：
  0  成功
  1  未预期错误（有 bug，需看 detail）
  2  输入/配置不可用——改配置或补数据即可重试
  3  环境缺件——缺第三方库、缺模板/资产文件
"""

import json
import os
import sys
import traceback


def _cn(exc):
    """把常见异常翻译成项目人员能直接照做的一句话。"""
    if isinstance(exc, FileNotFoundError):
        p = getattr(exc, "filename", None) or str(exc)
        return (f"文件不存在：{p}\n"
                f"  检查路径是否正确、外接盘是否已挂载，或先用 --help 看该参数要什么。")
    if isinstance(exc, IsADirectoryError):
        return f"这里要文件，给的是目录：{getattr(exc, 'filename', exc)}"
    if isinstance(exc, PermissionError):
        return f"没有读写权限：{getattr(exc, 'filename', exc)}\n  换输出目录，或先把文件从 Excel/WPS 里关掉。"
    if isinstance(exc, json.JSONDecodeError):
        return (f"配置文件不是合法 JSON：第 {exc.lineno} 行第 {exc.colno} 列\n"
                f"  {exc.msg}\n"
                f"  常见原因：多一个逗号、用了中文引号、括号没闭合。可用 python3 -m json.tool 文件 自查。")
    if isinstance(exc, UnicodeDecodeError):
        return ("文件不是 UTF-8 编码，读不了。Excel 另存的 CSV 常是 GBK，"
                "请另存为「CSV UTF-8」再试。")
    if isinstance(exc, KeyError):
        k = exc.args[0] if exc.args else "?"
        return (f"配置里缺少必填项：{k}\n"
                f"  编计划至少要 project、start_date、contract_days、floors、buildings。")
    if isinstance(exc, ImportError):
        return (f"缺少 Python 库：{exc}\n"
                f"  装依赖：python3 -m pip install openpyxl")
    if isinstance(exc, ValueError):
        return f"输入值不合法：{exc}"
    if isinstance(exc, OSError):
        return f"文件操作失败：{exc}"
    return None


def run(main, name=""):
    """执行 main()，异常收成一句话。返回进程退出码。"""
    tag = name or os.path.basename(sys.argv[0] or "gongqi-bianpai")
    try:
        rc = main()
        return rc if isinstance(rc, int) else 0
    except SystemExit:
        raise                      # 脚本自己 sys.exit(...) / PlanInfeasible 走这里
    except KeyboardInterrupt:
        print("\n已中断，未完成的部分没有写出。", file=sys.stderr)
        return 130
    except Exception as exc:        # noqa: BLE001 — 这层就是最后一道网
        msg = _cn(exc)
        if msg is None:
            print(f"✗ {tag} 执行失败：{type(exc).__name__}: {exc}", file=sys.stderr)
            print("  详情：", file=sys.stderr)
            traceback.print_exc(limit=4, file=sys.stderr)
            print("  若反复出现，请把上面几行贴给维护人。", file=sys.stderr)
            return 1
        print(f"✗ {tag} 无法继续：{msg}", file=sys.stderr)
        return 3 if isinstance(exc, (ImportError, ModuleNotFoundError)) else 2
