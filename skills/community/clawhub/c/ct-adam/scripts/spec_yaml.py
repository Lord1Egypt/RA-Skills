#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
spec_yaml.py -- ct-adam 的 YAML 规格解析（零依赖·本地·不向不可控第三方外传）

对应 ct-update 周检的 ct-adam 升级项 G / H：
  G: 引入 NovoNordisk-OpenSource/mighty.metadata
     —— 用 YAML 管理 / 描述 CDISC ADaM 数据集规格（dataset specification）
  H: 引入 elong0527/yamaa
     —— 用 YAML 声明式描述 CDISC 映射（mapping）、派生（derivation）、数据 schema

本模块只「参考」二者概念（YAML 声明式规格驱动），不照抄其代码。
ct-adam 为 B 档离线优先、不联网、零外部依赖，故自带一个**极简 YAML 子集解析器**：
  - 仅支持本技能规格所需的块式（block）结构：映射、嵌套映射、标量序列、映射序列；
  - 不支持锚点 / 多文档 / 流式（flow）集合 / 复杂类型；若需完整 YAML，请在本机装 PyYAML。
  - 自动探测：若运行环境已装 PyYAML，则优先用其解析（更健壮），否则回落到内置解析器。

规格 schema（与 scripts/spec_drive.py 的 apply_spec 同构）：
  ADLB:
    fields: [STUDYID, USUBJID, ...]      # 输出变量白名单（缺省合并引擎默认集）
    colmap:                              # 源列别名映射（缺省与引擎默认合并）
      TESTCD: [lbtestcd, testcd]
      ORRES: [lborres]
    params:                              # PARAMCD 白名单（用于增删参数）
      - testcd: ALT
        paramcd: ALT
        param: Alanine Aminotransferase
        paramn: 1
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

# 路径白名单（与 spec_drive / adam_build 同源，避免硬依赖）
_SAFE_PATH_RE = re.compile(r'^[A-Za-z0-9_./:\\$\-]+$')  # $: 放行 UNC 管理共享形态 (\\server\c$\...)


class SpecError(Exception):
    """规格文件错误（schema 不合法 / 取值越界 / 文件不存在）。"""


# ---------------------------------------------------------------------------
# 极简 YAML 子集解析器（块式缩进）
# ---------------------------------------------------------------------------

def _strip_comment(s):
    """去除行尾注释：' #' 之后视为注释（值本身不会含空格+#）。"""
    idx = s.find(' #')
    if idx != -1:
        s = s[:idx].rstrip()
    return s


def _scalar(token):
    """把 YAML 标量 token 转成 Python 值（字符串 / 数字 / 布尔 / None）。"""
    t = token.strip()
    if t == '':
        return None
    if (t[0] == '"' and t[-1] == '"') or (t[0] == "'" and t[-1] == "'"):
        return t[1:-1]
    low = t.lower()
    if low in ('true', 'yes'):
        return True
    if low in ('false', 'no'):
        return False
    if low in ('null', '~', 'none'):
        return None
    try:
        if re.fullmatch(r'[-+]?\d+', t):
            return int(t)
        if re.fullmatch(r'[-+]?(\d+\.\d*|\.\d+|\d+)([eE][-+]?\d+)?', t):
            return float(t)
    except (TypeError, ValueError):
        pass
    return t


def _looks_map(item):
    """判断序列项 'xxx: yyy' 是否为映射首行（避免把 'http://...' 误判）。"""
    idx = item.find(':')
    if idx == -1:
        return False
    key = item[:idx].strip()
    return bool(re.fullmatch(r'[A-Za-z0-9_.\-/ ]+', key))


def parse_yaml(text):
    """解析 YAML 子集文本，返回 dict（顶层须为映射）。

    仅支持块式缩进结构；不支持锚点 / 多文档 / 流集合。复杂 YAML 请用 PyYAML。
    """
    raw = text.splitlines()
    lines = []
    for ln in raw:
        s = _strip_comment(ln.rstrip())
        if s.strip() == '':
            continue
        if s.lstrip().startswith('#'):
            continue
        indent = len(s) - len(s.lstrip(' '))
        lines.append((indent, s.strip()))
    pos = [0]

    def parse_block(indent):
        if pos[0] >= len(lines):
            return None
        _, first = lines[pos[0]]
        if first.startswith('- '):
            return parse_seq(indent)
        return parse_map(indent)

    def parse_map(indent):
        mp = {}
        while pos[0] < len(lines):
            ci, cc = lines[pos[0]]
            if ci != indent or cc.startswith('- '):
                break
            key, _, rest = cc.partition(':')
            key = _scalar(key.strip())
            rest = rest.strip()
            pos[0] += 1
            if rest == '':
                if pos[0] < len(lines) and lines[pos[0]][0] > indent:
                    mp[key] = parse_block(lines[pos[0]][0])
                else:
                    mp[key] = None
            else:
                mp[key] = _scalar(rest)
        return mp

    def parse_seq(indent):
        seq = []
        while pos[0] < len(lines):
            ci, cc = lines[pos[0]]
            if ci != indent or not cc.startswith('- '):
                break
            item = cc[2:].strip()
            if item == '':
                pos[0] += 1
                if pos[0] < len(lines) and lines[pos[0]][0] > indent:
                    seq.append(parse_block(lines[pos[0]][0]))
                else:
                    seq.append(None)
            elif _looks_map(item):
                mp = {}
                key, _, rest = item.partition(':')
                key = _scalar(key.strip())
                rest = rest.strip()
                pos[0] += 1
                if rest == '':
                    if pos[0] < len(lines) and lines[pos[0]][0] > indent:
                        mp[key] = parse_block(lines[pos[0]][0])
                    else:
                        mp[key] = None
                else:
                    mp[key] = _scalar(rest)
                # 续读该映射项的后续键（缩进比序列项深 2）
                while pos[0] < len(lines):
                    nci, ncc = lines[pos[0]]
                    if nci != indent + 2 or ncc.startswith('- '):
                        break
                    k2, _, r2 = ncc.partition(':')
                    k2 = _scalar(k2.strip())
                    r2 = r2.strip()
                    pos[0] += 1
                    if r2 == '':
                        if pos[0] < len(lines) and lines[pos[0]][0] > nci:
                            mp[k2] = parse_block(lines[pos[0]][0])
                        else:
                            mp[k2] = None
                    else:
                        mp[k2] = _scalar(r2)
                seq.append(mp)
            else:
                seq.append(_scalar(item))
                pos[0] += 1
        return seq

    result = parse_block(0)
    return result if isinstance(result, dict) else {}


def load_yaml_spec(path):
    """读取 YAML 规格文件；若本机已装 PyYAML 则优先用它，否则用内置解析器。"""
    if not _SAFE_PATH_RE.match(path or ''):
        raise SpecError(f"规格路径含非法字符：{path}")
    if not os.path.exists(path):
        raise SpecError(f"规格文件不存在：{path}")
    with open(path, encoding='utf-8-sig') as f:
        text = f.read()
    if not text.strip():
        raise SpecError(f"规格文件为空：{path}")
    try:
        import yaml  # 可选依赖：完整 YAML 解析
        data = yaml.safe_load(text)
    except ImportError:
        data = parse_yaml(text)
    except Exception as e:  # PyYAML 解析失败，回落内置解析器并给出友好提示
        data = parse_yaml(text)
        sys.stderr.write(
            f"[提示] PyYAML 解析失败（{e}），已回落内置 YAML 子集解析器；"
            f"若规格含复杂 YAML 特性，请安装 PyYAML 后重试。\n")
    if not isinstance(data, dict):
        raise SpecError("YAML 规格顶层须为映射（dataset: {...}）")
    return data
