#!/usr/bin/env python3
"""离线审计单份依赖清单。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python 3.10
    tomllib = None

TITLE = "Python/Node 依赖清单（pyproject/package.json）版本锁定、幽灵依赖与供应链风险审计器"
NOTICE = "仅供静态排查的辅助工具，不构成最终审计结论。锁文件与哈希策略依据输入声明。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
ZERO, ONE, FULL = D("0"), D("1"), D("100")
WATCH = {"node": ["express", "lodash", "react", "axios"],
         "python": ["requests", "numpy", "flask", "pytest"]}
FLOOR = {"node": "20", "python": "3.10"}
PYNAME = r"[a-zA-Z0-9](?:[a-zA-Z0-9._-]*[a-zA-Z0-9])?"
PY_PACKAGE = rf"({PYNAME})(?:\[{PYNAME}(?:[ \t]*,[ \t]*{PYNAME})*\])?"
SEG = r"[a-zA-Z0-9~-][a-zA-Z0-9._~-]*"
NODE = rf"(?:@{SEG}/)?{SEG}"
VERSION = r"[0-9]+(?:\.[0-9]+)*"
NODE_NUMBER = r"(?:0|[1-9][0-9]*)"
NODE_VERSION = rf"{NODE_NUMBER}(?:\.{NODE_NUMBER}){{0,2}}"
PRE_ID = rf"(?:{NODE_NUMBER}|[0-9]*[A-Za-z-][A-Za-z0-9-]*)"
NODE_PIN = re.compile(
    rf"(?:=[ \t]*)?v?({NODE_NUMBER}\.{NODE_NUMBER}\.{NODE_NUMBER}"
    rf"(?:-{PRE_ID}(?:\.{PRE_ID})*)?(?:\+[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*)?)")
PY_PIN = re.compile(
    rf"==[ \t]*v?({VERSION})((?:(?:a|b|rc)[0-9]+)?(?:\.post[0-9]+)?(?:\.dev[0-9]+)?)"
    r"(?:\+([a-z0-9]+(?:[._-][a-z0-9]+)*))?", re.I | re.ASCII)
REMOTE = r"(?ai:(?:git\+)?(?:https?|git|ssh)://|git@|github:|gitlab:|bitbucket:)"
# 优先识别具名引用（包名也可以是 git），第二组只覆盖地址本身。
PY_REMOTE = re.compile(rf"(?:{PY_PACKAGE}[ \t]*@[ \t]*)?({REMOTE}[^ \t]*)")
COMMIT = r"[a-fA-F0-9]{40}"
HASH = r"(?:sha256[:=][a-fA-F0-9]{64}|sha384[:=][a-fA-F0-9]{96}|sha512[:=][a-fA-F0-9]{128})"


def require(ok, reason="清单格式错误或包含不支持的语法"):
    if not ok:
        raise ValueError(reason)


def checked_text(value, allowed=""):
    value.encode("utf-8")
    if "\n" in allowed:
        value = value.replace("\r\n", "\n")
    require(all(c in allowed or (ord(c) >= 32 and not 127 <= ord(c) <= 159)
                for c in value), "含非法控制字符")
    return value


def string(value, *, multiline=False):
    require(isinstance(value, str) and value.strip(), "需要非空字符串")
    return checked_text(value, "\t\n" if multiline else "\t")


def check_decoded(value, path):
    """解码后复查转义字符，未计分的字段也不可藏入控制字符。"""
    if isinstance(value, dict):
        for key, item in value.items():
            checked_text(key)
            check_decoded(item, path + (key,))
    elif isinstance(value, list):
        for item in value:
            check_decoded(item, path + (None,))
    elif isinstance(value, str):
        if path[:-1] == ("package.json", "scripts"):
            checked_text(value, "\t\n")
        elif (path[:-1] in (("package.json", "dependencies"),
                            ("package.json", "optionalDependencies"),
                            ("pyproject.toml", "project", "dependencies"))
              or path in (("package.json", "engines", "node"),
                          ("pyproject.toml", "project", "requires-python"))):
            checked_text(value, "\t")
        else:
            checked_text(value)


def unique(items):
    result = dict(items)
    require(len(result) == len(items), "重复字段或包名")
    return result


def numeric(raw):
    require("e" not in raw.lower(), "不支持指数形式数值")
    n = D(raw)
    require(n.is_finite(), "非有限数值")
    return n


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_float=numeric,
                      parse_int=numeric, parse_constant=numeric)


def cap(value):
    require(not isinstance(value, bool) and isinstance(value, (D, int, str))
            and re.fullmatch(r"-?[0-9]+(?:\.[0-9]{1,2})?", str(value)),
            "critical_cap 需要普通十进制数，最多两位小数")
    n = D(value)
    require(ZERO <= n <= FULL, "critical_cap 超出 0 至 100")
    return abs(n) if n else ZERO


def name(raw, env):
    require(re.fullmatch(NODE if env == "node" else PYNAME, string(raw))
            and len(raw) <= 214, "包名无效")
    return raw.lower() if env == "node" else re.sub(r"[-_.]+", "-", raw.lower())


def names(values, env):
    require(isinstance(values, list), "需要包名数组")
    return unique([(name(v, env), True) for v in values])


def distance(a, b):
    """Levenshtein 动态规划，数组下标仅用于寻址。"""
    previous = [D(i) for i in range(len(b) + 1)]
    for x in a:
        row = [previous[0] + ONE]
        for j, y in enumerate(b):
            row.append(min(previous[j + 1] + ONE, row[-1] + ONE,
                           previous[j] + (ZERO if x == y else ONE)))
        previous = row
    return previous[-1]


TOML_ESCAPES = {'"': '"', "\\": "\\", "b": "\b", "t": "\t", "n": "\n", "f": "\f", "r": "\r"}


def toml_escape(match):
    escape = match[0][1:]
    if escape in TOML_ESCAPES:
        return TOML_ESCAPES[escape]
    require(len(escape) in (5, 9), "TOML 转义无效")
    code = int(escape[1:], 16)
    require(code <= 0x10FFFF and not 0xD800 <= code <= 0xDFFF, "TOML 字符无效")
    return chr(code)


def simple_toml(raw):
    # 3.10 的受限语法，逐个词法单元消费，拒绝无法识别的字段值。
    token = r'''[ \t]+|#[^\n]*|\n|"(?:\\[^\n]|[^"\\\n])*"|'[^'\n]*'|[\[\]=,]|[a-zA-Z0-9_.-]+'''
    tokens = []
    pos = 0
    for match in re.finditer(token, raw.replace("\r\n", "\n")):
        require(match.start() == pos)
        pos = match.end()
        word = match.group()
        if word[0] not in " \t#":
            tokens.append(word)
    require(pos == len(raw.replace("\r\n", "\n")))
    tokens.reverse()

    def take():
        require(tokens)
        return tokens.pop()

    def literal(word):
        if word.startswith('"'):
            return re.sub(r"\\(?:u[\da-fA-F]{4}|U[\da-fA-F]{8}|.)", toml_escape,
                          word[1:-1], flags=re.ASCII)
        require(word.startswith("'"))
        return word[1:-1]

    def skip_lines():
        while tokens and tokens[-1] == "\n":
            take()

    doc = table = {}
    sections = set()
    skip_lines()
    while tokens:
        key = take()
        if key == "[":
            section = take()
            require(take() == "]" and section not in sections)
            sections.add(section)
            table = doc
            for part in section.split("."):
                require(re.fullmatch("[a-zA-Z0-9_-]+", part))
                table = table.setdefault(part, {})
                require(isinstance(table, dict))
        else:
            require(re.fullmatch("[a-zA-Z0-9_-]+", key) and key not in table and take() == "=")
            first = take()
            if first == "[":
                table[key] = []
                skip_lines()
                while tokens and tokens[-1] != "]":
                    table[key].append(literal(take()))
                    skip_lines()
                    if tokens and tokens[-1] == "]":
                        break
                    require(take() == ",")
                    skip_lines()
                require(take() == "]")
            elif first in ("true", "false"):
                table[key] = first == "true"
            else:
                table[key] = literal(first)
        require(not tokens or tokens[-1] == "\n")
        skip_lines()
    return doc


MARKER_NAMES = (
    r"(?:python_version|python_full_version|os_name|sys_platform|platform_release|"
    r"platform_system|platform_version|platform_machine|platform_python_implementation|"
    r"implementation_name|implementation_version|extra)\b")
MARKER_VALUE = r"""(?:"[^"]*"|'[^']*')"""
MARKER_OP = r"(?:===|==|!=|~=|<=|>=|[<>]|\b(?:not[ \t]+)?in\b)"
MARKER_JOIN = re.compile(r"\b(?:and|or)\b")
MARKER_TERM = re.compile(
    rf"(?:{MARKER_NAMES}[ \t]*{MARKER_OP}[ \t]*{MARKER_VALUE}|"
    rf"{MARKER_VALUE}[ \t]*{MARKER_OP}[ \t]*{MARKER_NAMES})")


def check_marker(condition):
    """只校验简单表达式的语法，不求值。"""
    pos = depth = 0
    need_term = True
    while pos < len(condition):
        if condition[pos] in " \t":
            pos += 1
        elif need_term and condition[pos] == "(":
            depth += 1
            pos += 1
        elif not need_term and condition[pos] == ")" and depth:
            depth -= 1
            pos += 1
        else:
            match = (MARKER_TERM if need_term else MARKER_JOIN).match(condition, pos)
            require(match, "环境标记无效")
            pos = match.end()
            need_term = not need_term
    require(not need_term and not depth, "环境标记无效")


PIP_TOKENS = re.compile(rf"{MARKER_VALUE}|(?P<option>[ \t]--hash(?:=|[ \t]+))")


def pip_lines(raw):
    """注释只到物理行末，环境标记的引号状态则保留到逻辑行末。"""
    parts = []
    for line in raw.split("\n"):
        if not parts:
            quote, remote, in_marker, previous = None, None, False, ""
        for token in re.finditer(r"""[;'"]|(?<![^ \t])#""", line):
            if quote:
                if token[0] == quote:
                    quote = None
            elif token[0] == "#":
                line = line[:token.start()].rstrip(" \t")
                break
            elif token[0] == ";" and not in_marker:
                # 地址内部的分号、引号都是路径文本。只在首个分号处判定引用类型。
                if remote is None:
                    remote = bool(PY_REMOTE.match(("".join(parts) + line).lstrip()))
                before = line[token.start() - 1] if token.start() else previous
                in_marker = not remote or before in (" ", "\t")
            elif in_marker and token[0] in "'\"":
                quote = token[0]
        if line.endswith("\\"):
            parts.append(line[:-1])
            if len(line) > 1:
                previous = line[-2]
            continue
        parts.append(line)
        yield "".join(parts)
        parts.clear()
    require(not parts, "requirements 续行缺少换行符")


def egg_name(spec):
    # Git 的 #提交 和 #commit:提交 占用第一个 #，其后才是片段参数。
    fragment = re.sub(rf"^(?:commit:)?{COMMIT}#", "", spec.partition("#")[2])
    eggs = [field for field in fragment.split("&")
            if field.partition("=")[0] == "egg"]
    if not eggs:
        return None
    require(len(eggs) == 1, "egg 参数重复")
    return name(eggs[0].partition("=")[2], "python")


def python_row(line, pip):
    line = string(line).strip()
    remote = PY_REMOTE.match(line)
    hashed = False
    if pip:
        end = len(line)
        for token in reversed(list(PIP_TOKENS.finditer(line, remote.end() if remote else 0))):
            if token.lastgroup != "option":
                continue
            digest = line[token.end():end].rstrip(" \t")
            require(re.fullmatch(HASH.replace("[:=]", ":"), digest), "哈希格式无效")
            end = token.start()
            hashed = True
        line = line[:end]
    marker = re.search(r"[ \t];" if remote else ";", line)
    if marker:
        check_marker(line[marker.end():])
        line = line[:marker.start()]
    line = line.strip()
    if remote:
        spec = line[remote.start(2):]
        return remote[1] or egg_name(spec), spec, hashed
    m = re.fullmatch(rf"{PY_PACKAGE}[ \t]*(.*)", line)
    require(m)
    spec = m[2].strip()
    if spec.startswith("(") and spec.endswith(")"):
        spec = spec[1:-1].strip()
        require(spec)
    require(not spec or spec[0] in "=<>!~^*" or spec == "latest")
    return m[1], spec, hashed


def mapping(value):
    require(isinstance(value, dict), "需要对象")
    return value


def manifest(kind, raw):
    rows, hooks, runtime = [], {}, None
    require_hashes = False
    if kind == "package.json":
        doc = mapping(decode(raw))
        check_decoded(doc, (kind,))
        require(doc.keys() & {"name", "dependencies", "optionalDependencies", "scripts",
                              "engines", "devDependencies", "peerDependencies"})
        if "name" in doc:
            name(doc["name"], "node")
        for section in ("dependencies", "optionalDependencies"):
            for key, spec in mapping(doc.get(section, {})).items():
                rows.append((key, string(spec).strip(), False))
        scripts = mapping(doc.get("scripts", {}))
        for key in ("preinstall", "postinstall"):
            if key in scripts:
                hooks[key] = string(scripts[key], multiline=True)
        engines = mapping(doc.get("engines", {}))
        if "node" in engines:
            runtime = string(engines["node"])
    elif kind == "pyproject.toml":
        doc = tomllib.loads(raw, parse_float=numeric) if tomllib else simple_toml(raw)
        check_decoded(doc, (kind,))
        project = mapping(doc.get("project"))
        if "name" in project:
            name(project["name"], "python")
        deps = project.get("dependencies")
        require(isinstance(deps, list), "需要静态 project.dependencies 数组")
        rows = [python_row(line, False) for line in deps]
        if "requires-python" in project:
            runtime = string(project["requires-python"])
    else:
        for line in pip_lines(raw):
            line = line.strip()
            if line == "--require-hashes":
                require_hashes = True
            elif line:
                rows.append(python_row(line, True))
        require(rows, "未找到依赖")
    return rows, hooks, runtime, require_hashes


def version(raw):
    parts = list(map(D, raw.split(".")))
    while parts and parts[-1] == ZERO:
        parts.pop()
    return tuple(parts)


def next_prefix(raw):
    parts = raw.split(".")
    with localcontext() as ctx:
        ctx.prec = max(ctx.prec, len(parts[-1]) + 1)
        return tuple(map(D, parts[:-1])) + (D(parts[-1]) + ONE,)


def lower_bound(spec, env, *, dependency=False):
    """简单交集区间，端点按版本分量排序。"""
    low, high = (version("0"), False), None
    digits = NODE_VERSION if env == "node" else VERSION
    for term in re.split(r"[ \t]*,[ \t]*|[ \t]+(?=[<>=!~^])", spec.strip()):
        m = re.fullmatch(rf"(>=|<=|==|!=|~=|[<>^~=])?[ \t]*v?({digits})(\.[xX*])?", term)
        require(m, "版本区间无效或不支持")
        if dependency and env == "python":
            require(m[1] not in (None, "="), "Python 依赖的每一项都需要有效比较符")
        op, v = m[1], version(m[2])
        partial = env == "node" and m[2].count(".") < 2
        require(not (env == "node" and m[3] and not partial), "版本通配符位置无效")
        if op == "!=":
            continue
        prefix = partial or m[3]
        if prefix and op in (">", "<="):
            v = next_prefix(m[2])
            op = ">=" if op == ">" else "<"
        if op not in ("<", "<="):
            low = max(low, (v, op == ">"))
        if op in (None, "=", "==", "<", "<="):
            if prefix and op in (None, "=", "=="):
                bound = (next_prefix(m[2]), False)
            else:
                bound = (v, op != "<")
            high = min(high, bound) if high else bound
    if high:
        require(low[0] < high[0] or (low[0] == high[0] and not low[1] and high[1]),
                "版本区间冲突")
    return low[0]


def shell_operators(*operators):
    """只在运算符内部跨越续行，保留原始游标、注释及 here-document 的物理行。"""
    return "|".join(r"(?:\\\n)*".join(map(re.escape, op)) for op in operators)


REDIRECT = re.compile(
    r"(?:[0-9](?:\\\n)*)*(?:" + shell_operators(">>", "<<<", "<<-", "<<", "<>", ">&", "<&", ">|")
    + r"|[<>])|" + shell_operators("&>>", "&>"))
SEPARATOR = re.compile(shell_operators("&&", "||", ";;&", ";;", ";&") + r"|[;\n|&()]")
WINDOWS_PATH = re.compile(r"""['"]?(?:[A-Za-z]:[\\/]|\.{1,2}\\|\\\\)""")
EXPANSION = re.compile(shell_operators("$((", "$(", "${", "`"))
ARITHMETIC_END = re.compile(shell_operators("))"))
BACKTICKS = re.compile(r"`((?:\\.|[^\\`])*)`", re.S)
FUNCTION_TAIL = re.compile(r"(?:[ \t]|\\\n)*\((?:[ \t]|\\\n)*\)")
SHELL_NAME = re.compile(r"[a-zA-Z_][a-zA-Z0-9_]*")
PATTERN_REMOVAL = re.compile(
    r"(?:\\\n)*(?:[a-zA-Z_](?:[a-zA-Z0-9_]|\\\n)*"
    r"|[0-9](?:[0-9]|\\\n)*|[-@*#?$!](?:\\\n)*)[%#]")


class HookFound(Exception):
    """任意层命中后立即结束当前钩子的扫描。"""


def expansion_end(script, opening, double_quoted=False):
    """命令替换使用独立的命令和引号状态。其他展开只递归检查其中的替换。"""
    operator = opening[0].replace("\\\n", "")
    i = opening.end()
    if operator == "`":
        match = BACKTICKS.match(script, opening.start())
        require(match, "反引号未闭合")
        scan_commands(re.sub(r"\\([$\\`])", r"\1", match[1]))
        return match.end()
    if operator == "$(":
        return scan_commands(script, i)

    # 双引号内的参数默认值中，单引号是字面字符。模式删除和算术表达式独立处理。
    arithmetic = operator == "$(("
    literal_apostrophe = double_quoted and not arithmetic and not PATTERN_REMOVAL.match(script, i)
    quote, depth = None, 0
    while i < len(script):
        c = script[i]
        if c == "\\" and quote != "'":
            i += 2
            continue
        if quote != "'" and (nested := EXPANSION.match(script, i)):
            i = expansion_end(script, nested, literal_apostrophe or quote == '"')
            continue
        if c == quote:
            quote = None
        elif not quote:
            if c == '"' or (c == "'" and not literal_apostrophe):
                quote = c
            elif not arithmetic and c == "}":
                return i + 1
            elif arithmetic and c == "(":
                depth += 1
            elif arithmetic and c == ")":
                if not depth:
                    closing = ARITHMETIC_END.match(script, i)
                    require(closing, "算术展开未闭合")
                    return closing.end()
                depth -= 1
        i += 1
    raise ValueError("展开未闭合")


def heredoc_end(script, i, pending):
    for delimiter, strip_tabs, quoted in pending:
        parts = []
        while True:
            require(i < len(script), "here-document 缺少结束行")
            end = script.find("\n", i)
            line = script[i:] if end < 0 else script[i:end]
            i = len(script) if end < 0 else end + 1
            # 未引用的正文先拼接逻辑行。成对的反斜杠不会转义换行。
            if not quoted and end >= 0 and (len(line) - len(line.rstrip("\\"))) % 2:
                parts.append(line[:-1])
                continue
            if parts:
                parts.append(line)
                line = "".join(parts)
                parts.clear()
            if (line.lstrip("\t") if strip_tabs else line) == delimiter:
                break
            require(end >= 0, "here-document 缺少结束行")
            require(quoted or ("$(" not in line and "`" not in line),
                    "不支持 here-document 正文中的命令替换")
    return i


def shell_tokens(script, i, pending):
    """返回类别、词和结束位置，供函数声明前瞻和命令替换返回外层使用。"""
    heredoc = None
    while i < len(script):
        if script[i] in " \t":
            i += 1
        elif script.startswith("\\\n", i):
            i += 2
        elif script[i] == "#":
            i = script.find("\n", i)
            if i < 0:
                break
        elif match := REDIRECT.match(script, i):
            require(heredoc is None, "here-document 缺少分隔词")
            operator = match[0].replace("\\\n", "")
            if operator.lstrip("0123456789") in ("<<", "<<-"):
                heredoc = operator.endswith("-")
            i = match.end()
            yield "redirect", operator, i
        elif match := SEPARATOR.match(script, i):
            require(heredoc is None, "here-document 缺少分隔词")
            i = match.end()
            yield "separator", match[0].replace("\\\n", ""), i
            if match[0] == "\n" and pending:
                i = heredoc_end(script, i, pending)
                pending.clear()
        else:
            quote = None
            quoted = False
            windows = WINDOWS_PATH.match(script, i)
            word = []
            while i < len(script):
                c = script[i]
                if not quote and c in " \t\n;|&()<>":
                    break
                if quote != "'" and heredoc is None and (opening := EXPANSION.match(script, i)):
                    end = expansion_end(script, opening, quote == '"')
                    word.append(script[i:end])
                    i = end
                    continue
                i += 1
                if c == "\\" and quote != "'" and i < len(script):
                    # 兼容路径分隔符，同时保留 shell 元字符的转义语义。
                    if ((windows and not quote and script[i] not in " \t\n;|&()<>\"'\\$`")
                            or (quote and script[i] not in '"\\$`\n')):
                        word.append(c)
                        continue
                    if script[i] != "\n":
                        quoted = True
                        word.append(script[i])
                    i += 1
                elif quote == c:
                    quote = None
                elif not quote and c in "'\"":
                    quoted = True
                    quote = c
                else:
                    word.append(c)
            require(quote is None, "脚本引号未闭合")
            part = "".join(word)
            if heredoc is not None:
                pending.append((part, heredoc, quoted))
                heredoc = None
            yield "quoted" if quoted else "word", part, i
    require(heredoc is None and not pending, "here-document 不完整")


PREFIX_ARGS = {
    "env": {"-u", "--unset", "-C", "--chdir"},
    "sudo": {"-u", "--user", "-g", "--group", "-h", "--host", "-p", "--prompt",
             "-C", "--close-from", "-D", "--chdir", "-T", "--command-timeout"},
    "command": set(),
}


def risky(script):
    try:
        scan_commands(script)
    except HookFound:
        return True
    return False


def scan_commands(script, substitution_start=None):
    """扫描一层命令，在对应的右括号处把游标交回外层。"""
    start, redirect, prefix, option_arg = True, False, None, False
    for_header = None
    cases = []
    depth = 0
    pending = []
    for kind, part, end in shell_tokens(script, substitution_start or 0, pending):
        # case 的匹配词和模式不是命令，只有右括号之后才进入分支命令。
        if cases and cases[-1] != "body":
            if kind == "separator" and part == "\n":
                continue
            if cases[-1] == "subject":
                cases[-1] = "in"
            elif cases[-1] == "in":
                require(kind == "word" and part == "in", "case 缺少 in")
                cases[-1] = "clause"
            elif cases[-1] == "clause" and kind == "word" and part == "esac":
                cases.pop()
                start = False
            elif kind == "separator" and part == ")":
                cases[-1] = "body"
                start = True
            else:
                cases[-1] = "pattern"  # 模式列表内的 esac 只是一个候选词。
            continue
        if kind == "separator":
            if part == "|":
                raise HookFound
            if part == "(":
                depth += 1
            elif part == ")":
                if depth:
                    depth -= 1
                elif substitution_start is not None:
                    require(not cases, "case 不完整")
                    require(not pending, "here-document 缺少结束行")
                    return end
            if cases and part in (";;", ";&", ";;&"):
                cases[-1] = "clause"
            start, redirect, prefix, option_arg = True, False, None, False
            for_header = None
        elif for_header:
            # for 名称 do 可省略分隔符。in 后的枚举词仍是参数。
            start = for_header == "do" and kind == "word" and part == "do"
            if for_header == "name" and kind == "word" and SHELL_NAME.fullmatch(part):
                for_header = "do"
            else:
                for_header = None
        elif kind == "redirect":
            redirect = True
        elif redirect:
            redirect = False
        elif start:
            if option_arg:
                option_arg = False
                continue
            if prefix and part.startswith("-"):
                if part == "--":
                    prefix = None
                elif prefix == "command" and re.fullmatch(r"-p*[vV][pvV]*", part):
                    start = False
                else:
                    option_arg = part in PREFIX_ARGS[prefix]
                continue
            if re.match(r"[a-zA-Z_][a-zA-Z0-9_]*=", part):
                continue
            if kind == "word" and not prefix:
                if SHELL_NAME.fullmatch(part) and FUNCTION_TAIL.match(script, end):
                    continue  # 函数名不是调用，函数体仍照常检查。
                if part == "for":
                    for_header = "name"
                    start = False
                    continue
                if part == "case":
                    cases.append("subject")
                    continue
                if part == "esac" and cases:
                    cases.pop()
                if part in ("if", "then", "elif", "else", "while", "until", "do", "!", "{"):
                    continue
            word = part.replace("\\", "/").rsplit("/", 1)[-1].lower().removesuffix(".exe")
            if word in ("curl", "eval", "wget"):
                raise HookFound
            prefix = word if word in PREFIX_ARGS else None
            start = prefix is not None
    require(not cases, "case 不完整")
    require(substitution_start is None, "命令替换未闭合")


def is_source(spec, env):
    if re.match(REMOTE, spec):
        return True
    if env == "node" and re.fullmatch(r"[\w.-]+/[\w.-]+(?:#.+)?", spec):
        return all(part not in (".", "..") for part in spec.partition("#")[0].split("/"))
    return False


def fixed_source(spec, hashed):
    require(re.fullmatch(r"[^ \t\r\n]+", spec))
    remote = re.match(REMOTE, spec)
    if remote and remote[0].endswith("://"):
        address = re.fullmatch(r"([^/?#]+)(.*)", spec[remote.end():])
        require(address, "远程地址缺少主机")
        host = address[1].rpartition("@")[2]
        require(host and not host.startswith(":"), "远程地址缺少主机")
        path = address[2].lstrip("/")
        if remote[0].partition(":")[0].lower() in ("http", "https") and not re.search(
                r"\.git(?:@|$)", re.split(r"[?#]", path, maxsplit=1)[0], re.I | re.ASCII):
            fragment = spec.partition("#")[2]
            return hashed or ("#" not in fragment and any(
                re.fullmatch(HASH.replace("[:=]", "="), field) for field in fragment.split("&")))
    elif remote and remote[0].lower() == "git@":
        address = re.fullmatch(r"[^/:@?#]+(?::(?!//)|/)(.*)", spec[remote.end():])
        require(address, "Git 地址缺少主机或仓库路径")
        path = address[1]
    else:
        path = spec[remote.end():] if remote else spec

    # 只在仓库路径后识别提交，用户信息、主机和查询参数不能提供提交证据。
    # 首个 .git@ 优先于目录分隔符，引用中的 / 不能让后面的片段变成提交证据。
    location = re.split(r"[?#]", path, maxsplit=1)[0]
    suffix = re.search(r"\.git(?=@|$)", location, re.I | re.ASCII)
    if suffix:
        repo = location[:suffix.end()]
    else:
        directory, slash, leaf = location.rpartition("/")
        repo = directory + slash + leaf.partition("@")[0]
    require(repo.strip("/"), "Git 地址缺少仓库路径")
    return bool(re.fullmatch(rf"(?:#(?:commit:)?|@){COMMIT}"
                             r"(?:#(?:egg|subdirectory)=[^#]+)?", path[len(repo):]))


def classify(spec, env, hashed, pkg=None):
    if is_source(spec, env):
        if env == "python":
            egg = egg_name(spec)
            require(not egg or egg == pkg, "egg 与声明包名不一致")
        return None if fixed_source(spec, hashed) else "RAW_SOURCE"
    if not spec or spec.lower() in ("*", "latest", "x"):
        return "WILDCARD"
    if env == "node":
        if NODE_PIN.fullmatch(spec):
            return None
        if not re.match(r"v[0-9]", spec) and re.fullmatch(r"[a-zA-Z][\w.-]*", spec):
            return "FLOATING"
    elif PY_PIN.fullmatch(spec):
        return None
    elif re.fullmatch(VERSION, spec):
        return None  # 传递清单的裸版本
    elif re.match(r"=(?!=)", spec):
        raise ValueError("Python 固定版本需要双等号")
    for branch in spec.split("||"):
        lower_bound(branch, env, dependency=True)
    if re.fullmatch(r">=[ \t]*v?" + VERSION, spec):
        return "UNBOUNDED"
    return "FLOATING"


def pin_id(spec, env):
    if env == "node":
        return NODE_PIN.fullmatch(spec)[1]
    pin = PY_PIN.fullmatch(spec)
    if not pin:
        return version(spec), "", ()
    suffix = re.sub(r"[0-9]+", lambda m: m[0].lstrip("0") or "0", pin[2].lower())
    local = tuple((item.lstrip("0") or "0") if item.isdigit() else item
                  for item in re.split(r"[._-]", pin[3].lower())) if pin[3] else ()
    return version(pin[1]), suffix, local


MESSAGES = {
    "LOCKFILE": "未确认锁文件", "INTEGRITY": "未确认强制校验完整性",
    "WILDCARD": "未指定固定版本", "UNBOUNDED": "仅声明版本下限",
    "FLOATING": "版本可浮动", "RAW_SOURCE": "远程来源缺少固定提交或强哈希",
    "TYPO": "疑似仿冒包，请核实拼写", "HOOK": "安装钩子含高风险命令或管道",
    "DUPLICATE": "直接与传递依赖重复", "CONFLICT": "直接与传递固定版本冲突",
    "GHOST": "使用的包未直接声明", "EOL": "运行时允许低于拟议维护下限的版本",
}


def audit(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return calculate(data)


def calculate(data):
    require({"kind", "content"} <= mapping(data).keys() <=
            {"kind", "content", "lockfile", "integrity", "watchlist", "imports",
             "transitive", "critical_cap"}, "输入字段缺失或多余")
    kind = data["kind"]
    require(kind in ("package.json", "pyproject.toml", "requirements.txt"), "清单类型无效")
    env = "node" if kind == "package.json" else "python"
    limit = cap(data.get("critical_cap", "59"))
    watch = names(data.get("watchlist", WATCH[env]), env)
    imports = names(data.get("imports", []), env)
    rows, hooks, runtime, require_hashes = manifest(kind, string(data["content"], multiline=True))
    findings, direct = [], {}

    def add(code, target, detail="", critical=False):
        findings.append(dict(level="CRITICAL" if critical else "WARNING", code=code,
                             target=target, message=MESSAGES[code] + detail))

    for key in ("lockfile", "integrity"):
        if key in data:
            require(type(data[key]) is bool, "控制项必须为布尔值")
        enforced = key == "integrity" and require_hashes
        require(not enforced or data.get(key, True), "integrity 与 --require-hashes 矛盾")
        if not data.get(key, enforced):
            add(key.upper(), kind, "（声明缺失）" if key in data else "（未知）")
    for i, (raw, spec, hashed) in enumerate(rows, 1):
        pkg = name(raw, env) if raw is not None else f"#{i}"
        require(pkg not in direct, "生产依赖包名重复")
        code = classify(spec, env, hashed, pkg)
        direct[pkg] = (spec, code)
        if code:
            add(code, pkg, critical=code == "RAW_SOURCE")
        if raw and pkg not in watch:
            for candidate in sorted(watch):
                if abs(D(len(pkg)) - D(len(candidate))) <= ONE and distance(pkg, candidate) == ONE:
                    add("TYPO", pkg, f"（{candidate}，编辑距离 1）", True)
                    break
    for hook, script in hooks.items():
        if risky(script):
            add("HOOK", hook, critical=True)
    if runtime is not None:
        bounds = [version("0") if b.strip() == "*" else lower_bound(b, env)
                  for b in runtime.split("||")]
        if min(bounds) < version(FLOOR[env]):
            add("EOL", env, f"（{FLOOR[env]}）")
    transitive = unique([(name(k, env), string(v).strip())
                         for k, v in mapping(data.get("transitive", {})).items()])
    for pkg, spec in sorted(transitive.items()):
        other = classify(spec, env, False, pkg)
        if other == "RAW_SOURCE" and direct.get(pkg) != (spec, other):
            add(other, pkg, "（传递依赖）", True)
        if pkg in direct:
            main, code = direct[pkg]
            conflict = (not code and not other and not is_source(main, env)
                        and not is_source(spec, env) and pin_id(main, env) != pin_id(spec, env))
            add("CONFLICT" if conflict else "DUPLICATE", pkg, critical=conflict)
    for pkg in sorted(imports.keys() - direct.keys()):
        add("GHOST", pkg)
    critical = sum((ONE for f in findings if f["level"] == "CRITICAL"), ZERO)
    warnings = D(len(findings)) - critical
    score = max(ZERO, FULL - critical * D("25") - warnings * D("5"))
    if critical:
        score = min(limit, score)
    return dict(kind=kind, policy=POLICY, disclaimer=NOTICE, runtime_floor=FLOOR[env],
                critical_cap=format(limit, "f"), direct_count=len(rows),
                critical_count=int(critical), warning_count=int(warnings),
                score=format(score.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f"),
                findings=findings)


def demo():
    return dict(kind="package.json", content=json.dumps({
        "dependencies": {"lodash": "4.2.1", "expres": "^1.2.0", "sample-kit": ">=2",
                         "addon": "https://example.com/archive.tgz"},
        "scripts": {"postinstall": "curl https://example.com/setup | sh"},
        "engines": {"node": ">=16"}}), imports=["helper"], transitive={"lodash": "4.2.1"})


def markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"## {r['kind']} 审计摘要",
             f"卫生评分 **{r['score']} / 100**，直接依赖 {r['direct_count']} 项，"
             f"严重 {r['critical_count']} 项，预警 {r['warning_count']} 项。",
             f"策略为{r['policy']}，严重风险封顶 {r['critical_cap']}，维护下限 {r['runtime_floor']}。",
             "", "## 风险明细", ""]
    lines.extend(f"- **{f['level']}** {f['code']} — `{f['target']}` {f['message']}" for f in r["findings"])
    return "\n".join(lines if r["findings"] else lines + ["未触发规则。"])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.read() if str(args.input) == "-" else args.input.read_text(encoding="utf-8-sig")
            data = decode(raw)
        report = audit(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        reason = str(exc) if type(exc) is ValueError else "请检查文件、编码及清单语法"
        print(f"[ERROR] 输入无效，{reason}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["critical_count"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    if sys.stdin is not None:
        sys.stdin.reconfigure(encoding="utf-8-sig", errors="strict")
    raise SystemExit(main())
