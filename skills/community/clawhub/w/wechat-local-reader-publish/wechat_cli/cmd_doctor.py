"""doctor — 一键自检（不读取任何聊天内容）。

检查环境、依赖、微信进程、数据目录、密钥、缓存权限与脱敏规则，
输出红黄绿结果及对应修复命令；--report 可导出纯诊断文本供反馈。
诊断文本只包含状态、数量、版本与路径（家目录会替换为 ~），
不含聊天内容、联系人姓名或密钥值。
"""

import json
import os
import platform
import re
import stat
import subprocess
import sys

import click

from .core_config import VERSION, STATE_DIR, CONFIG_FILE, KEYS_FILE, auto_detect_db_dir
from .core_mask import audit, is_mask_enabled

_OK = "[OK]  "
_WARN = "[WARN]"
_FAIL = "[FAIL]"
_UNCOVERED = "姓名 / 住址 / 单位 / 工号 / 客户编号 / 金额 / 车牌 等未内置"


def _safe_mode(path):
    if platform.system().lower() == "windows":
        return None
    try:
        return stat.S_IMODE(os.stat(path).st_mode)
    except OSError:
        return None


def _check_process():
    system = platform.system().lower()
    if system == "windows":
        try:
            # 中文 Windows 的 tasklist 输出是 GBK，不能用 text=True 按 UTF-8 解码
            r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Weixin.exe"],
                               capture_output=True, timeout=8)
            raw = r.stdout or b""
            out = raw.decode("utf-8", errors="ignore")
            if "Weixin.exe" not in out:
                out = raw.decode("gbk", errors="ignore")
            return ("Weixin.exe" in out, "Weixin.exe")
        except Exception as e:
            return (None, "无法检测: %s" % e)
    name = "WeChat" if system == "darwin" else "wechat"
    try:
        r = subprocess.run(["pgrep", "-f", name], capture_output=True, timeout=8)
        return (r.returncode == 0 and bool((r.stdout or b"").strip()), name)
    except Exception as e:
        return (None, "无法检测: %s" % e)


@click.command("doctor")
@click.option("--report", default=None, help="把诊断文本写入指定文件（不含聊天内容）")
@click.pass_context
def doctor(ctx, report):
    """一键自检环境与隐私配置，输出可直接粘贴给开发者的诊断文本。"""
    out = []
    fixes = []
    counts = {"ok": 0, "warn": 0, "fail": 0}

    def add(status, item, detail, fix=None):
        out.append("%s %s: %s" % (status, item, detail))
        if status == _OK:
            counts["ok"] += 1
        elif status == _WARN:
            counts["warn"] += 1
        else:
            counts["fail"] += 1
        if fix:
            fixes.append("  · %s → %s" % (item, fix))

    out.append("=== 微信本地管家 自检报告 v%s ===" % VERSION)
    out.append("平台: %s %s | Python %s" % (platform.system(), platform.release(),
                                            platform.python_version()))
    out.append("")

    # 1. Python 版本
    ok = sys.version_info >= (3, 10)
    add(_OK if ok else _FAIL, "Python 版本",
        "%s（要求 >= 3.10）" % platform.python_version(),
        None if ok else "安装 Python 3.10+ 后重新运行 setup")

    # 2. 依赖
    import importlib.util
    missing = [m for m in ("click", "Crypto", "zstandard")
               if importlib.util.find_spec(m) is None]
    if missing:
        add(_FAIL, "运行依赖", "缺少 " + ", ".join(missing),
            "python -m pip install -r requirements.txt")
    else:
        add(_OK, "运行依赖", "click / pycryptodome / zstandard 齐全")

    # 3. 微信进程
    found, pinfo = _check_process()
    if found is True:
        add(_OK, "微信客户端进程", "已检测到 %s 正在运行" % pinfo)
    elif found is None:
        add(_WARN, "微信客户端进程", pinfo, "确认微信电脑版已登录并保持运行")
    else:
        add(_WARN, "微信客户端进程", "未检测到 %s（init 需要它处于登录运行状态）" % pinfo,
            "启动并登录微信电脑版后再执行 wechat-cli init")

    # 4. 数据目录
    try:
        db_dir = auto_detect_db_dir()
    except Exception as e:
        db_dir = None
        add(_WARN, "数据目录探测", "探测异常: %s" % e,
            "wechat-cli init --db-dir <你的 db_storage 路径>")
    if db_dir:
        exists = os.path.isdir(db_dir)
        add(_OK if exists else _FAIL, "微信数据目录",
            "%s%s" % (db_dir, "" if exists else "（目录不存在）"),
            None if exists else "wechat-cli init --db-dir <正确的 db_storage 路径>")
    else:
        add(_FAIL, "微信数据目录", "未自动探测到 db_storage",
            "wechat-cli init --db-dir <你的 db_storage 路径>")

    # 5. 配置文件
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, encoding="utf-8") as f:
                cfg = json.load(f)
            extra = len(cfg.get("mask_extra_patterns", []) or [])
            add(_OK, "配置文件", "存在，自定义脱敏规则 %d 条" % extra)
        except Exception as e:
            add(_WARN, "配置文件", "存在但无法解析: %s" % e,
                "检查 ~/.wechat-cli/config.json 的 JSON 格式")
    else:
        add(_WARN, "配置文件", "尚未生成（首次 init 后自动创建）",
            "wechat-cli init")

    # 6. 密钥文件（只报告存在性与条目数，绝不输出密钥值）
    if os.path.exists(KEYS_FILE):
        try:
            with open(KEYS_FILE, encoding="utf-8") as f:
                n = len(json.load(f))
        except Exception:
            n = -1
        mode = _safe_mode(KEYS_FILE)
        detail = "存在，%s 个数据库密钥" % (n if n >= 0 else "数量未知")
        if mode is not None:
            detail += "，权限 %o" % mode
            if mode & 0o077:
                add(_WARN, "密钥文件", detail + "（同组/其他人可读）",
                    "chmod 600 ~/.wechat-cli/all_keys.json")
            else:
                add(_OK, "密钥文件", detail)
        else:
            add(_OK, "密钥文件", detail)
    else:
        add(_FAIL, "密钥文件", "不存在（%s）" % KEYS_FILE,
            "以管理员身份运行 wechat-cli init")

    # 7. 明文缓存
    dec = os.path.join(STATE_DIR, "decrypted")
    n_plain = 0
    if os.path.isdir(dec):
        for _, _, files in os.walk(dec):
            n_plain += len(files)
    if n_plain:
        add(_WARN, "明文解密缓存", "存在 %d 个明文文件，建议用完即清" % n_plain,
            "wechat-cli clean")
    else:
        add(_OK, "明文解密缓存", "无残留明文副本")

    # 8. 脱敏开关与规则自检
    if is_mask_enabled():
        add(_OK, "输出脱敏", "默认开启（--no-mask 可关闭，不建议）")
    else:
        add(_WARN, "输出脱敏", "当前已关闭", "去掉 --no-mask / 取消 WECHAT_CLI_NO_MASK")
    bad = [name for name, ok, _ in audit() if not ok]
    if bad:
        add(_FAIL, "脱敏规则自检", "以下类别未通过: " + ", ".join(bad),
            "检查 core_mask.py 的正则规则")
    else:
        add(_OK, "脱敏规则自检", "手机号/身份证/银行卡/邮箱 4 类规则均生效")
    add(_WARN, "脱敏覆盖边界", _UNCOVERED,
        "在 ~/.wechat-cli/config.json 用 mask_extra_patterns 补充")

    out.append("")
    out.append("--- 汇总 ---")
    out.append("OK %d 项 / WARN %d 项 / FAIL %d 项" %
               (counts["ok"], counts["warn"], counts["fail"]))
    if fixes:
        out.append("")
        out.append("--- 修复建议 ---")
        out.extend(fixes)
    out.append("")
    out.append("--- 隐私说明 ---")
    out.append("本报告只含环境、版本、文件存在性/数量/权限与规则自检结果，")
    out.append("不含任何聊天内容、联系人姓名或密钥值；家目录路径已替换为 ~。")

    text = "\n".join(out)
    home = os.path.expanduser("~")
    text = text.replace(home, "~").replace(home.replace("\\", "/"), "~")
    # 微信数据目录里含账号标识（如 qq<账号数字>_xxxx），诊断文本外发前一并脱敏
    text = re.sub(r"(xwechat_files[\\/])[^\\/\s]+", r"\1<账号目录>", text)
    click.echo(text)

    if report:
        try:
            with open(report, "w", encoding="utf-8") as f:
                f.write(text + "\n")
            click.echo("\n[OK] 诊断文本已导出: %s" % report, err=True)
        except Exception as e:
            click.echo("[FAIL] 诊断文本导出失败: %s" % e, err=True)
            ctx.exit(2)

    if counts["fail"]:
        ctx.exit(1)
