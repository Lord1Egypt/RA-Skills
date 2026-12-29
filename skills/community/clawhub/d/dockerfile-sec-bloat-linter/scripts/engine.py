#!/usr/bin/env python3
"""Dockerfile 离线静态审计。"""
import argparse
import json
import re
import shlex
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "Dockerfile 安全红线、非 Root 基线、密钥残留与镜像层体积膨胀静态审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为静态审计辅助工具，不构成最终审计结论。层数与评分不代表实际镜像大小或运行权限。"
CAPS = dict(layer_cap="12", cache_cap="40", bloat_cap="100", deduction_cap="100")
SECURITY = {
    "ROOT_USER": "最终阶段未确认非 Root 用户，请显式设置非零 UID。",
    "LATEST": "基础镜像使用显式或隐式 latest，请固定版本或摘要。",
    "REMOTE_ADD": "远程 ADD，请先验证文件再使用 COPY。",
    "PIPE_SHELL": "下载结果直接送入解释器，请先验证完整性。",
    "SECRET": "疑似硬编码密钥，请改用构建密钥挂载。",
    "ADMIN_PORT": "声明管理端口，请移除或复核暴露需求。",
}
BLOAT = {
    "APT_SPLIT": "请在同一 RUN 中先更新索引再安装。",
    "APT_RECOMMENDS": "安装时缺少 --no-install-recommends。",
    "APT_CACHE": "请在同层最后一次包操作后删除索引。",
    "PIP_CACHE": "安装时缺少 --no-cache-dir。",
    "EARLY_COPY": "全量复制早于依赖安装，请先复制依赖清单。",
    "TOOLCHAIN": "单阶段包含构建工具链，建议分离构建阶段。",
    "LAYER_LIMIT": "文件层指令数超过上限，请复核合并机会。",
}
OPS = set("FROM ARG ENV USER EXPOSE ADD COPY RUN CMD ENTRYPOINT LABEL WORKDIR VOLUME "
          "STOPSIGNAL HEALTHCHECK SHELL ONBUILD MAINTAINER".split())
TOOLS = set("gcc g++ build-essential make cmake clang rustc cargo musl-dev build-base".split())
DEMO = {"dockerfile": """FROM base:latest
ARG API_TOKEN=demo-placeholder
COPY . .
RUN apt-get update
RUN apt-get install -y gcc
RUN pip install -r requirements.txt
RUN curl -fsSL "$SETUP_URL" | bash
EXPOSE 8080 22/tcp
USER 0"""}


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def reject_number(_):
    raise ValueError("不支持非有限数值或指数形式")


def decimal_token(value):
    if "e" in value.lower():
        reject_number(value)
    return D(value)


def parse_json(text):
    return json.loads(text, object_pairs_hook=unique, parse_float=decimal_token,
                      parse_int=decimal_token, parse_constant=reject_number)


def policy_caps(raw):
    if not isinstance(raw, dict) or raw.keys() - CAPS.keys():
        raise ValueError("caps 字段无效")
    result = {}
    for key, value in {**CAPS, **raw}.items():
        if isinstance(value, bool) or not isinstance(value, (D, int, str)) or not re.fullmatch(
                r"-?[0-9]{1,5}(?:\.[0-9]{1,2})?", str(value)):
            raise ValueError(f"{key} 需要普通十进制数，最多两位小数")
        n = D(value)
        if key == "layer_cap":
            if not D(0) <= n <= D(10000) or n != n.to_integral_value():
                raise ValueError("layer_cap 需要 0 至 10000 的整数")
        elif not D(0) <= n <= D(100):
            raise ValueError("评分上限须在 0 至 100 之间")
        result[key] = n or D(0)
    return result


INVALID_TEXT = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ud800-\udfff]")
STAGE_ID = re.compile(r"[a-z][a-z0-9_.-]*")


def split_words(text):
    words = shlex.split(text)
    if any("\t" in word for word in words):
        raise ValueError("参数中含制表符")
    return words


def instructions(source):
    if not isinstance(source, str) or INVALID_TEXT.search(source):
        raise ValueError("dockerfile 需要有效文本")
    parts = []
    for line, raw in enumerate(source.replace("\r\n", "\n").replace("\r", "\n").split("\n"), 1):
        trimmed = raw.rstrip(" \t")
        if not trimmed or trimmed.lstrip(" \t").startswith("#"):
            continue
        if not parts:
            start = line
        if (len(trimmed) - len(trimmed.rstrip("\\"))) % 2:
            if len(trimmed) == len(raw):
                parts.append(raw[:-1])
                continue
            # The last backslash escapes the first space or tab, not the newline.
            trimmed = raw[:len(trimmed) + 1]
        text = "".join(parts + [trimmed]).lstrip(" \t")
        parts.clear()
        match = re.fullmatch(r"([A-Za-z]+)[ \t]+(.+)", text)
        if not match or match[1].upper() not in OPS:
            raise ValueError(f"第 {start} 行指令无效")
        op, body = match[1].upper(), match[2]
        if op in ("FROM", "USER", "EXPOSE", "ENV", "ARG", "COPY", "ADD", "WORKDIR"):
            body = strip_comment(body)
            if not body:
                raise ValueError("指令参数为空")
        elif op != "RUN" and "\t" in body:
            # Even count-only instructions may use tabs only between words.
            split_words(body)
        yield start, op, body
    if parts:
        raise ValueError("文件末尾续行未结束")


# Keep quoted operators inside words. Only a word-initial # starts a shell comment.
PART = r"""[^ \t'"\\;&|<>*]+|'[^']*'|"(?:[^"\\]|\\.)*"|\\.|[*]"""
WORD = rf"(?:{PART})+"
OPER = r"&&|\|\||\|&|[;|&]"
REDIRECT = r"&>>?|[0-9]*(?:>>|>&|>\||<&|<>|[<>])"
# Bind the target before looking for another descriptor, e.g. 2>&1>log.
TOKEN = (rf"(?P<redirect>{REDIRECT})[ \t]*(?P<target>{WORD})?"
         rf"|(?P<op>{OPER})|(?P<word>{WORD})|[ \t]+|.")
APT_LISTS = "/var/lib/apt/lists/*"
SHELLS = {"bash", "sh", "dash", "ash", "zsh"}


def strip_comment(text):
    # Consume the separator with # so an escaped space cannot start a comment.
    for token in re.finditer(r"""'[^']*'|"(?:[^"\\]|\\.)*"|\\.|(?P<comment>(?:^|[ \t])#)""", text):
        if token["comment"]:
            return text[:token.start()]
    return text


def commands(text):
    words = []
    pipeline_start = True
    expands_lists = False
    for token in re.finditer(TOKEN, text):
        if token[0][0] in " \t":
            continue
        if token[0].startswith("#"):
            break
        if token["redirect"]:
            target = token["target"]
            if not target or target.startswith("#"):
                raise ValueError("重定向缺少目标")
            split_words(target)  # Validate quoted text without adding it to argv.
        elif token["op"]:
            # A redirection-only command also breaks a direct pipeline.
            yield words, token["op"], expands_lists
            words, expands_lists = [], False
            pipeline_start = token["op"] not in ("|", "|&")
        elif token["word"]:
            raw = token["word"]
            word, = split_words(raw)
            # Only an unquoted shell reserved word can negate a pipeline.
            if pipeline_start and raw == "!":
                continue
            pipeline_start = pipeline_start and raw in ("if", "then", "do")
            # Keep the shell's unquoted stars distinct from literal argv characters.
            if word == APT_LISTS and any(p[0] == "*" for p in re.finditer(PART, raw)):
                expands_lists = True
            words.append(word)
        else:
            raise ValueError("RUN 引号或转义不完整")
    if words:
        yield words, "", expands_lists


def decode_array(text):
    # Only strings can pass validation. Defer rejecting numbers until the
    # decoder has distinguished a complete array from a shell test.
    def non_string(_):
        return None

    return json.loads(text, parse_int=non_string, parse_float=non_string,
                      parse_constant=non_string)


def array(text):
    values = decode_array(text)
    if not isinstance(values, list) or not values or any(type(x) is not str for x in values):
        raise ValueError("需要非空字符串数组")
    if any(INVALID_TEXT.search(x) or re.search(r"[\t\r\n]", x) for x in values):
        raise ValueError("数组参数含非法字符")
    return values


def split_flags(text):
    flags = set()
    while text.startswith("--"):
        flag = re.match(r"""(?:[^ \t'"\\]|'[^']*'|"(?:[^"\\]|\\.)*"|\\.)+[ \t]+""", text)
        if not flag:
            raise ValueError("选项后缺少参数")
        value, = split_words(flag[0])
        flags.add(value.partition("=")[0])
        text = text[flag.end():]
    return flags, text


TEST_BINARY = set("= == != -eq -ne -lt -le -gt -ge -ef -nt -ot -a -o".split())


def single_test_word(raw):
    # A lone word has no operator to distinguish it from a malformed argv list.
    # Keep [ foo, ] as a test but reject [ "sh", ] and [ ,1 ].
    inner = raw.strip(",")
    if inner == raw:
        return True
    try:
        decode_array("[" + inner + "]")
    except json.JSONDecodeError:
        return True
    return False


def starts_shell_test(text):
    """Recognize a standalone [ ... ] command without accepting broken argv lists."""
    if not re.match(r"\[[ \t]", text):
        return False
    args = []
    for token in re.finditer(TOKEN, text[1:]):
        raw = token[0]
        if raw[0] in " \t":
            continue
        if not token["word"] or raw.startswith("#"):
            return False
        if raw == "]":
            if len(args) <= 1:
                return bool(args) and single_test_word(args[0])
            if args[0] == "!" or re.fullmatch("-[a-zA-Z]", args[0]):
                return True
            return len(args) >= 3 and args[1] in TEST_BINARY
        args.append(raw)
    return False


def run_commands(text):
    _, text = split_flags(text)
    if not text.startswith("["):
        return commands(text)
    try:
        argv = array(text)
    except json.JSONDecodeError:
        # Valid JSON (including invalid argument types) always takes precedence.
        if starts_shell_test(text):
            return commands(text)
        raise
    if not argv[0].strip():
        raise ValueError("RUN 可执行文件名为空")
    if argv[0].split("/")[-1] in SHELLS:
        for i, option in enumerate(argv[1:], 1):
            if not re.fullmatch("-[a-zA-Z]+", option):
                break
            if "c" in option:
                if i + 1 == len(argv):
                    raise ValueError("缺少 shell 脚本")
                return commands(argv[i + 1])
    return [(argv, "", False)]


# Options with a separate operand. Attached forms (-oX=Y, --retries=3)
# already occupy a single word. Never treat an option value as a package.
APT_VALUES = set("-o --option -c --config-file -t --target-release --default-release "
                 "-a --host-architecture --build-profiles --solver --planner "
                 "--snapshot --error-on --with-source".split())
PIP_VALUES = set("--python --log --proxy --retries --timeout --default-timeout --exists-action "
                 "--trusted-host --cert --client-cert --cache-dir --use-feature --use-deprecated "
                 "--keyring-provider --progress-bar --resume-retries -i --index-url "
                 "--extra-index-url -f --find-links -r --requirement -c --constraint "
                 "-t --target --platform --python-version --implementation --abi --root --prefix "
                 "--src --root-user-action --report --config-settings -C".split())


def package_args(args, options):
    remaining = iter(args)
    for arg in remaining:
        if arg == "--":
            yield from remaining
            break
        if arg in options:
            if next(remaining, None) is None:
                raise ValueError("包管理器选项缺少参数")
        else:
            yield arg


def tool_package(cmd, arg):
    if cmd == "pip":
        # Compare the distribution name, excluding extras and requirement specifiers.
        name = re.split(r"\[|==|!=|~=|[<>@;]", arg, maxsplit=1)[0].rstrip().lower()
    elif cmd in ("npm", "yarn", "pnpm"):
        name = arg.partition("@")[0]
    else:
        name = arg.partition("=")[0]
    return name in TOOLS


def run_checks(text):
    flags = set()
    piped = updated = dirty = installed = False
    for words, operator, expands_lists in run_commands(text):
        for index, word in enumerate(words):
            cmd = word.rsplit("/", 1)[-1]
            if (cmd in ("sudo", "env") or word in ("then", "do", "if")
                    or re.match(r"^[A-Za-z_][A-Za-z_0-9]*=", word)):
                continue
            break
        else:
            piped = False
            continue
        args = words[index + 1:]
        if piped and cmd in SHELLS:
            flags.add("PIPE_SHELL")
        piped = cmd in ("curl", "wget") and operator in ("|", "|&")
        if re.fullmatch(r"python[23]?(?:\.[0-9]+)?", cmd) and args[:2] == ["-m", "pip"]:
            cmd, args = "pip", args[2:]
        if re.fullmatch(r"pip[23]?(?:\.[0-9]+)?", cmd):
            cmd, args = "pip", list(package_args(args, PIP_VALUES))
        elif cmd in ("apt", "apt-get"):
            args = list(package_args(args, APT_VALUES))
        operands = iter(args)
        action = next((x for x in operands if not x.startswith("-")), "")
        if ((cmd in ("apt", "apt-get", "apk", "yum", "dnf") and action in ("install", "add"))
                or (cmd == "pip" and action == "install")
                or (cmd in ("npm", "yarn", "pnpm") and action in ("ci", "install", "add"))):
            flags.add("dependency")
            if any(tool_package(cmd, arg) for arg in operands):
                flags.add("tool")
        if cmd in ("apt", "apt-get"):
            if action == "update":
                dirty = updated = True
            elif action == "install":
                dirty = installed = True
                if not updated:
                    flags.add("APT_SPLIT")
                if "--no-install-recommends" not in args:
                    flags.add("APT_RECOMMENDS")
        if cmd == "rm" and expands_lists and (
                "-rf" in args or "-fr" in args or {"-r", "-f"} <= set(args)):
            dirty = False
        if cmd == "pip" and action == "install" and "--no-cache-dir" not in args:
            flags.add("PIP_CACHE")
        if cmd in TOOLS:
            flags.add("tool")
    if updated and not installed:
        flags.add("APT_SPLIT")
    if dirty:
        flags.add("APT_CACHE")
    return flags


SENSITIVE = re.compile(
    r"(?:^|_)(?:PASSWORD|PASSWD|PASS|TOKEN|SECRET(?:_?KEY)?|API_?KEY|PRIVATE_?KEY|"
    r"ACCESS_?KEY|ACCESSKEYID|AUTHTOKEN|DATABASE_URL)(?:_VALUE)?$", re.I | re.ASCII)


def has_secret(op, text):
    # Keep a literal backslash before escaped dollars through shlex unquoting.
    words = split_words(text.replace(r"\$", r"\\$"))
    if not words:
        raise ValueError("变量为空")
    if op == "ENV" and "=" not in words[0]:
        if len(words) < 2:
            raise ValueError("ENV 缺少值")
        words = [words[0] + "=" + " ".join(words[1:])]
    found = False
    for word in words:
        key, sep, value = word.partition("=")
        if not re.fullmatch("[A-Za-z_][A-Za-z_0-9]*", key) or (op == "ENV" and not sep):
            raise ValueError("变量声明无效")
        camel = re.sub("([a-z])([A-Z])", r"\1_\2", key)
        if (SENSITIVE.search(key) or SENSITIVE.search(camel)) and value and not re.fullmatch(
                r"\$(?:[A-Za-z_][A-Za-z_0-9]*|\{[A-Za-z_][A-Za-z_0-9]*\})", value):
            found = True
    return found


def admin_port(words):
    found = False
    for word in words:
        match = re.fullmatch(r"([0-9]{1,5})(?:-([0-9]{1,5}))?(?:/(?:tcp|udp|sctp))?",
                             word, re.I | re.ASCII)
        if not match:
            raise ValueError("EXPOSE 格式无效")
        low, high = D(match[1]), D(match[2] or match[1])
        if not D(1) <= low <= high <= D(65535):
            raise ValueError("端口越界或范围倒置")
        if any(low <= D(p) <= high for p in ("22", "23", "3389")):
            found = True
    return found


def stage_base(words, aliases):
    if len(words) not in (1, 3) or (len(words) == 3 and words[1].upper() != "AS"):
        raise ValueError("FROM 格式无效")
    alias = words[2].lower() if len(words) == 3 else None
    if alias is not None and (not STAGE_ID.fullmatch(alias) or alias in aliases):
        raise ValueError("阶段 ID 无效或重复")
    image = words[0]
    if not image or image.endswith((":", "/", "@")) or re.search(r"[ \t#]", image):
        raise ValueError("基础镜像无效")
    tag = image.split("/")[-1]
    latest = (image.lower() not in aliases and image.lower() != "scratch" and "@" not in image
              and (":" not in tag or tag.endswith(":latest")))
    return alias, aliases.get(image.lower(), False), latest


def fixed(value):
    return format(value.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    if not isinstance(data, dict) or not {"dockerfile"} <= data.keys() <= {"dockerfile", "caps"}:
        raise ValueError("必填 dockerfile，可选 caps")
    caps = policy_caps(data.get("caps", {}))
    alerts, aliases = [], {}
    count = layers = stages = D(0)
    copies = []
    tool_line = None

    def alert(code, line):
        level = "CRITICAL" if code in SECURITY else "WARNING"
        alerts.append(dict(line=line, level=level, code=code,
                           message=SECURITY.get(code) or BLOAT[code]))

    for line, op, text in instructions(data["dockerfile"]):
        count += D(1)
        if not stages and op not in ("FROM", "ARG"):
            raise ValueError("首阶段前仅允许 ARG")
        if op in ("ADD", "COPY", "RUN"):
            layers += D(1)
            if layers == caps["layer_cap"] + D(1):
                alert("LAYER_LIMIT", line)
        if op == "FROM":
            _, payload = split_flags(text)
            alias, safe, latest = stage_base(split_words(payload), aliases)
            stages += D(1)
            copies = []
            user_line = line
            if alias:
                aliases[alias] = safe
            if latest:
                alert("LATEST", line)
        elif op == "USER":
            words = split_words(text)
            if len(words) != 1 or not re.fullmatch(
                    r"[A-Za-z0-9_.$}{-]+(?::[A-Za-z0-9_.$}{-]+)?", words[0]):
                raise ValueError("USER 格式无效")
            user = words[0].partition(":")[0]
            if user.startswith("-"):
                raise ValueError("用户无效")
            safe = user.lower() != "root" and not re.fullmatch("0+", user) and "$" not in user
            user_line = line
            if alias:
                aliases[alias] = safe
        elif op in ("ENV", "ARG") and has_secret(op, text):
            alert("SECRET", line)
        elif op == "EXPOSE" and admin_port(split_words(text)):
            alert("ADMIN_PORT", line)
        elif op == "WORKDIR":
            paths = split_words(text)
            if len(paths) != 1 or not paths[0]:
                raise ValueError("WORKDIR 需要一个非空路径")
        elif op in ("ADD", "COPY"):
            options, payload = split_flags(text)
            paths = array(payload) if payload.startswith("[") else split_words(payload)
            if len(paths) < 2 or not all(paths):
                raise ValueError("文件指令缺少路径")
            if op == "ADD" and any(re.match(r"(?ai)^https?://[^/ \t]+", p) for p in paths[:-1]):
                alert("REMOTE_ADD", line)
            if op == "COPY" and "--from" not in options and (
                    set(paths[:-1]) & {".", "./"}):
                copies.append(line)
        elif op == "RUN":
            flags = run_checks(text)
            if "dependency" in flags:
                for prior in copies:
                    alert("EARLY_COPY", prior)
                copies.clear()
            if "tool" in flags and tool_line is None:
                tool_line = line
            for code in sorted(flags - {"dependency", "tool"}):
                alert(code, line)
    if not stages:
        raise ValueError("缺少 FROM")
    if not safe:
        alert("ROOT_USER", user_line)
    if stages == D(1) and tool_line:
        alert("TOOLCHAIN", tool_line)
    alerts.sort(key=lambda item: (item["line"], item["code"]))
    critical = sum((D(1) for a in alerts if a["level"] == "CRITICAL"), D(0))
    warnings = D(len(alerts)) - critical
    early = sum((D(1) for a in alerts if a["code"] == "EARLY_COPY"), D(0))
    penalty = min(caps["cache_cap"], early * D(20))
    bloat = min(caps["bloat_cap"], penalty + (warnings - early) * D(10))
    readiness = D(100) - min(caps["deduction_cap"], critical * D(20))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                caps={k: int(v) if k == "layer_cap" else fixed(v) for k, v in caps.items()},
                instruction_count=int(count), layer_count=int(layers), stage_count=int(stages),
                critical_count=int(critical), warning_count=int(warnings),
                cache_penalty=fixed(penalty), bloat_score=fixed(bloat),
                security_score=fixed(readiness), alerts=alerts)


def markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"## 审计参数（{POLICY}）", "",
             "，".join(f"{k}={v}" for k, v in r["caps"].items()), "",
             f"阶段 {r['stage_count']}，逻辑指令 {r['instruction_count']}，文件层指令 {r['layer_count']}。",
             f"安全就绪度 {r['security_score']}，膨胀分 {r['bloat_score']}，缓存失效罚分 {r['cache_penalty']}。",
             "", f"## 严重 {r['critical_count']}，预警 {r['warning_count']}", "",
             "|起始行|级别|规则|建议|", "|---:|---|---|---|"]
    lines.extend("|{line}|{level}|{code}|{message}|".format(**a) for a in r["alerts"])
    if not r["alerts"]:
        lines.append("|—|—|—|未命中已覆盖规则|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="脱敏演示")
    group.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = DEMO if args.demo else parse_json(args.input.read_bytes().decode("utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError):
        print("[ERROR] 输入无效，请检查文件、JSON 字段、参数范围及指令语法。", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["critical_count"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())

