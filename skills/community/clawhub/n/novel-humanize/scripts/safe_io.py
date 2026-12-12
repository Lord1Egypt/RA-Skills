#!/usr/bin/env python3
"""统一的本地文件读取与错误提示。

所有脚本只用标准库；本模块不联网、不改稿件。
read_text / read_json / read_jsonl 均返回 (数据, 错误信息)，错误信息可直接打印给用户，
包含「出了什么问题」和「怎么改」，避免出现裸异常栈。
"""
import json
import sys
from pathlib import Path

MAX_FILE_BYTES = 20 * 1024 * 1024  # 单文件硬上限 20MB；超出不读入，给拆分建议


def read_text(path, label="文件"):
    """读 UTF-8 文本。失败返回 (None, 可操作的错误说明)。"""
    try:
        p = Path(path)
        size = p.stat().st_size
        if size > MAX_FILE_BYTES:
            return None, ("%s超过大小上限 %dMB（实际 %.1fMB）：%s；"
                          "超出部分不会读入，请按章拆分后再处理"
                          % (label, MAX_FILE_BYTES // (1024 * 1024), size / (1024 * 1024), path))
        return p.read_text(encoding="utf-8"), None
    except FileNotFoundError:
        return None, "%s不存在：%s（检查路径，或先按 SKILL.md 第 1 节备份原稿）" % (label, path)
    except IsADirectoryError:
        return None, "%s是目录，不是文本文件：%s" % (label, path)
    except UnicodeDecodeError as e:
        return None, ("%s不是 UTF-8 文本：%s（第 %d 字节）；"
                      "请用编辑器另存为 UTF-8，或先运行 iconv -f GB18030 -t UTF-8 %s > 新文件"
                      % (label, path, e.start, path))
    except OSError as e:
        return None, "读取%s失败：%s：%s（检查权限或磁盘空间）" % (label, path, e)


def read_json(path, label="JSON 文件"):
    """读 JSON；缺键/格式错不抛异常，交给调用方的 merge/validate 处理。"""
    text, err = read_text(path, label)
    if err:
        return None, err
    try:
        return json.loads(text), None
    except json.JSONDecodeError as e:
        return None, ("%s 不是合法 JSON：第 %d 行第 %d 列（%s）；"
                      "从 references/lint-rules.json 复制完整模板后只改需要的值"
                      % (path, e.lineno, e.colno, e.msg))


def read_jsonl(path, label="记录文件"):
    """逐行读 JSONL；坏行跳过并通过 warn() 提示，不让一条脏数据毁掉整次查询。"""
    text, err = read_text(path, label)
    if err:
        return None, err
    rows, bad = [], []
    for i, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            bad.append(i)
            continue
        if not isinstance(obj, dict):
            bad.append(i)
            continue
        rows.append(obj)
    if bad:
        warn("%s 跳过 %d 条坏行（第 %s 行）；可备份后手工删除这些行"
             % (path, len(bad), "、".join(str(n) for n in bad[:10])))
    return rows, None


def warn(message):
    """诊断信息一律走 stderr，保证 stdout 的 JSON/报告纯净。"""
    print(message, file=sys.stderr)
