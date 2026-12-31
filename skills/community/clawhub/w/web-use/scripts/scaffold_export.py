#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scaffold_export — 生成一个配置驱动的 Web 导出项目骨架（三模式）。

把"每次都要从零搭一遍"的部分固化下来：config.json + 主脚本 + 通用库 + 说明文档 +
.gitignore，生成即可填配置跑，且天然具备幂等去重与列漂移检测能力。

三种模式（对应 probe_site.py 推荐的通道，选错会跑不通——先侦察再生成）：
    --mode api      C1：直调 JSON 接口（最优，无需浏览器）
    --mode html     C2：HTTP 拉 HTML + lxml 解析表格（无需浏览器）
    --mode browser  C3/C4：playwright 渲染后抓取（SPA / 懒加载 / 点击翻页）

外加一种交互模式（通用 browser use）：
    --mode recipe   B3/B4：browser_ctl.py 交互探索 + 配方回放（点击/输入/下拉等真交互，
                    探索清楚后固化成 recipe.json 重现，可接 xlsx/state 做增量）

用法：
    python3 scaffold_export.py ~/my-export                        # 默认 api（兼容旧行为）
    python3 scaffold_export.py ~/my-export --mode html --name "工单列表"
    python3 scaffold_export.py ~/my-export --mode browser --force
    python3 scaffold_export.py ~/my-export --mode recipe --name "后台交互导出"

产出（以 html 模式为例）：
    目标目录/
    ├── config.json          ← 只改这里（地址、选择器、字段映射、输出命名）
    ├── scrape_html.py       ← 主脚本
    ├── README.md            ← 上线三步 + 常用命令 + 推荐解释器绝对路径
    ├── .gitignore
    └── lib/                 ← 从 skill 复制的通用库，项目自包含

注意：README 里的解释器路径来自 env_setup.sh --json 的 RECOMMENDED_PYTHON 探测；
探测失败时回退到当前 sys.executable 并在 README 里标注"请自行确认"。
"""
import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
from datetime import datetime

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES_DIR = os.path.join(SKILL_DIR, "assets", "templates")
SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")

# 各模式的 lib 依赖（按主脚本的 import 闭包列出，顺序无关）
MODE_LIBS = {
    "api": ["credentials.py", "web_client.py", "xlsx_lite.py", "export_state.py"],
    "html": ["credentials.py", "web_client.py", "html_extract.py", "xlsx_lite.py", "export_state.py"],
    # browser 模式也要带 dom_snapshot.js：C3 渲染不通、降级到 C4 交互（要点几下才出数据）
    # 时 engine.snapshot() 依赖它，缺了会在项目里报"文件不存在"。
    "browser": ["credentials.py", "access_policy.py", "browser_engine.py", "browser_inventory.py", "har_guard.py",
                "html_extract.py", "xlsx_lite.py", "export_state.py", "browser_fetch.py", "dom_snapshot.js"],
    "recipe": ["access_policy.py", "browser_ctl.py", "browser_inventory.py", "browser_engine.py", "har_guard.py",
               "dom_snapshot.js", "html_extract.py", "xlsx_lite.py", "export_state.py"],
}
MODE_MAIN = {
    "api": ("export_main.py", "export_main.py"),
    "html": ("scrape_html.py", "scrape_html.py"),
    "browser": ("scrape_browser.py", "scrape_browser.py"),
    # recipe 模式主脚本是 recipe.json（配方），走独立生成分支（见 _scaffold_recipe）
    "recipe": ("recipe.example.json", "recipe.json"),
}
MODE_DESC = {
    "api": "C1 接口直调（JSON）",
    "html": "C2 HTML 解析（lxml，无浏览器）",
    "browser": "C3/C4 浏览器渲染（playwright）",
    "recipe": "B3/B4 通用浏览器交互（browser_ctl.py 探索 + 配方回放）",
}
# recipe 模式的 README 模板（与三导出模式的通用 README 不同，单独一份）
RECIPE_README = "README.recipe.md"
RECIPE_GITIGNORE = """.wbe_session.json
.cookie
.storage_state.json
.export_state.json
.column_snapshot.json
export.log
*.png
*.xlsx

# HAR 是浏览器原始录制：含**完整未脱敏的 Cookie 请求头**与请求/响应体。
# 本技能鼓励"开浏览器就录 HAR 找降级机会"，所以它极易出现在项目里 —— 绝不能进 Git。
# （profile.json 已对 Cookie 脱敏，但仍含内网 URL / 接口路径 / 选择器，默认同样不入库。）
*.har
profile.json
__pycache__/
"""

GITIGNORE = """.cookie
.storage_state.json
.export_state.json
.column_snapshot.json
export.log
_check_fail.png
*.xlsx

# HAR 是浏览器原始录制：含**完整未脱敏的 Cookie 请求头**与请求/响应体，
# 无法像 profile.json 那样被脱敏（那是浏览器自己写的文件）。本技能鼓励
# "开浏览器就录 HAR 找降级机会"（probe_site --with-browser / browser_fetch --mode har），
# 所以它极易出现在项目里 —— 绝不能进 Git。
*.har
# 侦察产物：Cookie 已脱敏，但仍含内网 URL / 接口路径 / 选择器与分页参数。
profile.json
__pycache__/

# 导出产物：抓下来的往往是内部系统的原件/数据（敏感），默认不入库。
# 若你的产物本就是可公开的、或要随项目一起提交，按需删掉下面几行。
out/
output/
downloads/
manifest.json
*.pdf
*.docx
*.doc
*.pptx
*.zip

# 二次分发（导入网盘/知识库/数据库）产生的状态与索引：含远端 node id 和
# 内部分享链接，同样是敏感信息，别提交。
.upload_state.json
.uploaded.json
*_index.json
library_index.json
"""

def detect_recommended_python():
    """跑 env_setup.sh --json 拿 RECOMMENDED_PYTHON；失败回退 sys.executable。

    返回 (path, verified)。verified=False 表示是回退值，README 里会提示用户自行确认。
    """
    env_sh = os.path.join(SCRIPTS_DIR, "env_setup.sh")
    if os.path.exists(env_sh):
        try:
            out = subprocess.run(["bash", env_sh, "--check", "--json"],
                                 capture_output=True, text=True, timeout=60)
            # --json 输出在 stdout 末尾（前面是禁用了的人类可读输出，--check 不会装东西）
            txt = out.stdout or ""
            start = txt.find("{")
            if start >= 0:
                data = json.loads(txt[start:])
                py = data.get("recommended_python") or ""
                if py and os.path.exists(py):
                    return py, True
        except Exception:
            pass
    return sys.executable, False


def render(text, name, target_dir, mode, main_py, rec_py, verified):
    return (text.replace("__PROJECT_NAME__", name)
                .replace("__GENERATED__", datetime.now().strftime("%Y-%m-%d %H:%M"))
                .replace("__ABS_PATH__", os.path.abspath(target_dir))
                .replace("__MODE__", MODE_DESC[mode])
                .replace("__CHANNEL__", mode)
                .replace("__MAIN_PY__", main_py)
                .replace("__RECOMMENDED_PYTHON__", rec_py)
                .replace("__MISSING_PKGS__",
                         "requests lxml cssselect beautifulsoup4 'playwright>=1.48,<2'"
                         if mode in ("browser", "recipe") else
                         ("requests lxml cssselect beautifulsoup4" if mode == "html"
                          else "requests")))


def ensure_empty(target_dir, force):
    if os.path.isdir(target_dir) and os.listdir(target_dir) and not force:
        sys.exit("目标目录非空: %s\n加 --force 覆盖同名文件，或换一个目录。" % target_dir)
    os.makedirs(target_dir, exist_ok=True)


def _scaffold_recipe(target, name, rec_py, verified):
    """recipe 模式（B3/B4 通用浏览器交互）专用生成：recipe.json + 专属 README + .gitignore。"""
    # 1) recipe.json（从模板复制，保留示例步骤与注释）
    tpl = os.path.join(TEMPLATES_DIR, MODE_MAIN["recipe"][0])
    if not os.path.exists(tpl):
        sys.exit("缺少模板: %s（skill 安装不完整）" % tpl)
    with open(tpl, encoding="utf-8") as f:
        recipe_text = f.read()
    with open(os.path.join(target, "recipe.json"), "w", encoding="utf-8") as f:
        f.write(recipe_text)

    # 2) README（专属模板，含 B4 探索 → B3 固化 → 回放 → 接导出的工作流）
    rd = os.path.join(TEMPLATES_DIR, RECIPE_README)
    if not os.path.exists(rd):
        sys.exit("缺少模板: %s（skill 安装不完整）" % rd)
    with open(rd, encoding="utf-8") as f:
        content = render(f.read(), name, target, "recipe", "recipe.json", rec_py, verified)
    with open(os.path.join(target, "README.md"), "w", encoding="utf-8") as f:
        f.write(content)

    # 3) .gitignore（recipe 模式忽略会话文件与截图）
    with open(os.path.join(target, ".gitignore"), "w", encoding="utf-8") as f:
        f.write(RECIPE_GITIGNORE)

    print("已生成交互项目: %s（%s）" % (target, MODE_DESC["recipe"]))
    for fn in ["recipe.json", "README.md", ".gitignore", "lib/"]:
        print("  - %s" % fn)
    if not verified:
        print("\n[!] 未能从 env_setup.sh 探测到推荐解释器，README 里写的是当前解释器 %s"
              "\n    请运行 bash %s/env_setup.sh --check 确认后手工修正 README"
              % (rec_py, SCRIPTS_DIR))
    print("\n下一步（B4 探索 → B3 固化）:")
    print("  1) cd %s" % target)
    print('  2) CTL="%s lib/browser_ctl.py"; $CTL start' % rec_py)
    print("  3) $CTL goto <目标URL> && $CTL snapshot   # 读索引树，逐步 click/input 探索")
    print("  4) $CTL stop   # 探索完关掉释放内存")
    print("  5) 把动作序列写进 %s/recipe.json 的 steps" % target)
    print("  6) $CTL replay recipe.json --dry-run  # 核实来源、操作和输出后按 README 授权")


def _selftest():
    """离线自测：四模式各生成一次骨架，校验产出完整自洽。

    重点防回归：**任何带走 browser_engine.py 的模式都必须带 dom_snapshot.js**——
    browser 模式漏过一次，导致项目里 engine.snapshot() 报文件不存在（C3 降级到 C4
    交互时才暴露，很隐蔽）。
    """
    import tempfile
    print("  scaffold_export.py --selftest（离线，只写临时目录）")
    ok = fail = 0

    def chk(label, cond, extra=""):
        nonlocal ok, fail
        if cond:
            ok += 1
        else:
            fail += 1
            print("  FAIL %s %s" % (label, extra))

    for mode in sorted(MODE_LIBS):
        tmp = tempfile.mkdtemp(prefix="wbuse-scaffold-selftest-")
        try:
            subprocess.run([sys.executable, os.path.abspath(__file__), tmp,
                            "--mode", mode],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=120)
            libdir = os.path.join(tmp, "lib")
            entry = "lib/browser_ctl.py" if mode == "recipe" else MODE_MAIN[mode][1]
            for script in ([entry, "lib/browser_fetch.py"] if mode == "browser" else [entry]):
                run = subprocess.run([sys.executable, "-E", "-B", script, "--help"],
                                     cwd=tmp, capture_output=True, timeout=30)
                chk("%s 独立入口 %s" % (mode, script), run.returncode == 0,
                    run.stderr.decode("utf-8", "replace")[:300])
            if mode in ("browser", "recipe"):
                run = subprocess.run([sys.executable, "-E", "-B", "-c", "import browser_inventory"],
                                     cwd=libdir, capture_output=True, timeout=30)
                chk("%s 独立浏览器发现模块" % mode, run.returncode == 0)
            for dep in MODE_LIBS[mode]:
                chk("%s/lib/%s" % (mode, dep),
                    os.path.isfile(os.path.join(libdir, dep)))
            # 回归护栏：engine 与 dom_snapshot.js 必须成对出现
            if "browser_engine.py" in MODE_LIBS[mode]:
                chk("%s engine 配 dom_snapshot.js" % mode,
                    os.path.isfile(os.path.join(libdir, "dom_snapshot.js")))
            cfg = os.path.join(tmp, "config.json")
            if os.path.isfile(cfg):
                try:
                    json.load(open(cfg, encoding="utf-8"))
                    chk("%s config.json 可解析" % mode, True)
                except Exception as e:
                    chk("%s config.json 可解析" % mode, False, str(e))
            else:  # recipe 模式是 recipe.json
                rp = os.path.join(tmp, "recipe.json")
                chk("%s recipe.json 存在" % mode, os.path.isfile(rp))
                if os.path.isfile(rp):
                    try:
                        json.load(open(rp, encoding="utf-8"))
                        chk("%s recipe.json 可解析" % mode, True)
                    except Exception as e:
                        chk("%s recipe.json 可解析" % mode, False, str(e))
            rd = os.path.join(tmp, "README.md")
            chk("%s README 含解释器绝对路径" % mode,
                os.path.isfile(rd) and "bin/python" in open(
                    rd, encoding="utf-8").read())
            # 凭据红线护栏：生成的 .gitignore 必须挡住 HAR 与侦察产物。
            # HAR 是浏览器原始录制、含**未脱敏**的完整 Cookie 请求头，且无法被本技能
            # 脱敏（那是浏览器自己写的文件）——唯一防线就是不入库。本技能又鼓励
            # "开浏览器就录 HAR"，所以它几乎必然出现在项目里。
            # 校验**真实生成的文件**而非模板常量：模板改了但没写出去也要能拦住。
            gi = os.path.join(tmp, ".gitignore")
            gi_txt = open(gi, encoding="utf-8").read() if os.path.isfile(gi) else ""
            chk("%s .gitignore 存在" % mode, bool(gi_txt))
            chk("%s .gitignore 挡住 *.har（含未脱敏 Cookie）" % mode,
                "*.har" in gi_txt)
            chk("%s .gitignore 挡住 profile.json（含内网 URL/接口路径）" % mode,
                "profile.json" in gi_txt)
            chk("%s .gitignore 仍挡住 .cookie" % mode, ".cookie" in gi_txt)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    print("-" * 64)
    print("  通过 %d / %d" % (ok, ok + fail))
    print("=" * 64)
    return 0 if fail == 0 else 1


def main():
    ap = argparse.ArgumentParser(description="生成 Web 数据导出项目骨架（四模式）")
    ap.add_argument("target", nargs="?", help="目标目录（不存在会创建）")
    ap.add_argument("--mode", default="api", choices=sorted(MODE_LIBS),
                    help="api=C1 接口直调；html=C2 HTML 解析；browser=C3/C4 浏览器渲染；"
                         "recipe=B3/B4 交互配方")
    ap.add_argument("--name", default=None, help="项目/系统名称（默认取目录名）")
    ap.add_argument("--force", action="store_true", help="目标非空时仍覆盖同名文件")
    ap.add_argument("--selftest", action="store_true",
                    help="离线自测：四模式各生成一次并校验产出完整")
    args = ap.parse_args()

    if args.selftest:
        sys.exit(_selftest())
    if not args.target:
        ap.error("缺少 target（或用 --selftest）")

    target = os.path.abspath(os.path.expanduser(args.target))
    name = args.name or os.path.basename(target.rstrip(os.sep)) or "数据导出"
    mode = args.mode
    ensure_empty(target, args.force)

    # 0) 解释器探测（README 要写绝对路径，定时任务禁止裸 python3）
    rec_py, verified = detect_recommended_python()

    # 1) 通用库
    lib_dir = os.path.join(target, "lib")
    os.makedirs(lib_dir, exist_ok=True)
    for fn in MODE_LIBS[mode]:
        src = os.path.join(SCRIPTS_DIR, fn)
        if not os.path.exists(src):
            sys.exit("缺少库文件: %s（skill 安装不完整）" % src)
        shutil.copy2(src, os.path.join(lib_dir, fn))

    # recipe 模式走独立生成分支（产出 recipe.json + 专属 README，不用 config.json）
    if mode == "recipe":
        _scaffold_recipe(target, name, rec_py, verified)
        return

    # 2) 主脚本 + config + README
    tpl_name, main_py = MODE_MAIN[mode]
    files = [(tpl_name, main_py),
             ("config.example.json", "config.json"),
             ("README.template.md", "README.md")]
    for src_name, dst_name in files:
        src = os.path.join(TEMPLATES_DIR, src_name)
        if not os.path.exists(src):
            sys.exit("缺少模板: %s（skill 安装不完整）" % src)
        with open(src, encoding="utf-8") as f:
            if dst_name == "config.json":
                config = json.load(f)
                config["system"]["name"] = name
                config["source"]["channel"] = mode
                if mode in ("html", "browser"):
                    config["source"]["max_pages"] = 50
                content = json.dumps(config, ensure_ascii=False, indent=2) + "\n"
            else:
                content = render(f.read(), name, target, mode, main_py, rec_py, verified)
        with open(os.path.join(target, dst_name), "w", encoding="utf-8") as f:
            f.write(content)

    # 3) 辅助文件
    with open(os.path.join(target, ".gitignore"), "w", encoding="utf-8") as f:
        f.write(GITIGNORE)

    main_path = os.path.join(target, main_py)
    os.chmod(main_path, os.stat(main_path).st_mode | stat.S_IXUSR)

    print("已生成导出项目: %s（%s）" % (target, MODE_DESC[mode]))
    for fn in ["config.json", main_py, "README.md", ".gitignore", "lib/"]:
        print("  - %s" % fn)
    if not verified:
        print("\n[!] 未能从 env_setup.sh 探测到推荐解释器，README 里写的是当前解释器 %s"
              "\n    请运行 bash %s/env_setup.sh --check 确认后手工修正 README"
              % (rec_py, SCRIPTS_DIR))
    print("\n下一步:")
    if mode == "api":
        print("  1) 编辑 %s/config.json，填 system.base_url / list.url / list.params / fields" % target)
        print("  2) 需要登录时，配置 system.cookie_env 或 system.cookie_keyring")
        print("  3) %s %s/export_main.py --check   # 验证登录态" % (rec_py, target))
        print("  4) %s %s/export_main.py --limit 20 --dry-run   # 小样本试跑" % (rec_py, target))
    elif mode == "html":
        print("  1) 编辑 %s/config.json，填 source.url / source.table_selector / source.id_column" % target)
        print("  2) 需要登录时，配置 system.cookie_env 或 system.cookie_keyring")
        print("  3) %s %s/scrape_html.py --check   # 验证能看到数据表" % (rec_py, target))
        print("  4) %s %s/scrape_html.py --limit 20 --dry-run" % (rec_py, target))
    else:
        print("  1) %s %s/scrape_browser.py --doctor   # 浏览器环境体检" % (rec_py, target))
        print("  2) 编辑 %s/config.json，填 source.url / source.table_selector / source.browser.*" % target)
        print("  3) %s %s/scrape_browser.py --check   # 起浏览器验证" % (rec_py, target))
        print("  4) %s %s/scrape_browser.py --limit 20 --dry-run" % (rec_py, target))


if __name__ == "__main__":
    main()
