# -*- coding: utf-8 -*-
"""
mochi_check.py — 网络小说创作技能 v7.34 墨尺本地AI味检测（朱雀额度用尽的本地兜底）
工具: 墨尺 mochi-ruler（github.com/yycqyjq/mochi-ruler，MIT，纯标准库本地服务）
     评分 0-10、**越高越像真人**（注意：与朱雀 ai_pct / AI味指数方向相反）
用法: python mochi_check.py <章节文件.md|txt> [--min 9] [--floor 8] [--top 5]
                                     [--url http://127.0.0.1:8765] [--timeout 60]
     python mochi_check.py --book <项目根> [--only 3,7-12] [--delay 0] [其余同上]
服务: 默认连 http://127.0.0.1:8765。服务没起时：
     MOCHI_RULER_DIR 或 mochi_setup.py 持久化路径（~/.mochi_ruler_path.json，v7.41 起）
     → 自动启动 server.py；都没有 → 提示一键安装（python scripts/mochi_setup.py）后退出码 2。
判定: 每章总分 total（0-10）换算百分制人类分 = total×10（与朱雀「人类分≥90」同一条交付线）
     human ≥ min×10（默认90）通过；floor×10 ≤ human < min×10（默认80-89）警告；
     human < floor×10（默认<80）→ 退出码 1 禁止交付，按最差指标项定向改写。
退出码: 0=通过, 1=存在不达标章(禁止交付), 2=输入/配置错误(文件不存在/服务起不来),
        3=分析失败章(服务500等；全书=存在失败章且无不达标章)
报告: --book 模式落盘 <项目根>/mind/墨尺检测报告.md（轮次/较上轮/待修复清单/最差指标）
阈值真源: references/常量表.md「六、AI味检测（朱雀线上 + 墨尺本地）」
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from config import DEFAULT_MOCHI_FLOOR, DEFAULT_MOCHI_MIN, SKILL_VERSION

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_chapter import body_lines, count_chars, load_text  # noqa: E402
from gen_index import collect_chapters  # noqa: E402
from mochi_setup import resolve_ruler_dir  # noqa: E402

DEFAULT_URL = "http://127.0.0.1:8765"
KEY_ENV_DIR = "MOCHI_RULER_DIR"
REPORT_NAME = os.path.join("mind", "墨尺检测报告.md")
MIN_CHARS = 50  # 与朱雀通路一致的送检下限

DIMS = [("real", "真人感"), ("human", "人味"), ("imm", "代入感"), ("rhy", "节奏"), ("syn", "句法")]


def parse_only(spec):
    out = set()
    for part in (spec or "").split(","):
        part = part.strip()
        if not part:
            continue
        if re.fullmatch(r"\d+-\d+", part):
            a, b = (int(x) for x in part.split("-"))
            if a > b:
                return None
            out.update(range(a, b + 1))
        elif part.isdigit():
            out.add(int(part))
        else:
            return None
    return out or None


def launch_server(ruler_dir, port):
    """在墨尺仓库目录后台拉起 server.py（与 mochi_setup 起服自检同款）。"""
    subprocess.Popen([sys.executable, "server.py", str(port)], cwd=ruler_dir,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def ensure_server(base_url, timeout=10.0):
    """探测墨尺服务；没起且有可用墨尺路径（环境变量/持久化）则自动启动。成功返回 None，失败返回原因 str。"""
    # 端口严格按 URL 解析（v7.30：此前字符串切分会把 host:8765/path 的端口切成
    # "8765/path" 传给 server.py；无端口 URL 静默回退 8765，但探测走 base_url 的
    # 默认端口，自动起的服务永远探不通 → 超时误报）
    try:
        parsed_url = urllib.parse.urlsplit(base_url)
        port = parsed_url.port
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.hostname or port == 0:
            return "墨尺服务地址非法；请使用 http://127.0.0.1:8765 这样的地址"
    except ValueError as exc:
        return f"墨尺服务地址非法：{exc}"

    def alive():
        try:
            with urllib.request.urlopen(base_url + "/", timeout=2):
                pass
            return True
        except urllib.error.HTTPError:
            return True  # 服务在，只是路径不回 200
        except (urllib.error.URLError, OSError):
            return False

    if alive():
        return None
    if port is None:
        return (f"墨尺服务未启动（{base_url}），且 --url 未带端口、无法自动启动：\n"
                f"    墨尺默认地址 http://127.0.0.1:8765——请用带端口的 --url 重试，"
                f"或手动启动：cd <墨尺目录> && python server.py")
    if parsed_url.hostname not in {"localhost", "127.0.0.1", "::1"}:
        return f"远程墨尺服务无法连接：{base_url}；请在服务所在主机启动后重试"
    ruler_dir = resolve_ruler_dir()  # 环境变量 > mochi_setup 持久化路径 > 默认目录（v7.41）
    if not ruler_dir:
        return (f"墨尺服务未启动（{base_url}），且未安装墨尺。任选其一：\n"
                f"    a) 一键安装：python scripts/mochi_setup.py（clone+持久化+自检，装完免环境变量）\n"
                f"    b) 手动启动：cd <墨尺目录> && python server.py\n"
                f"    c) 设环境变量 {KEY_ENV_DIR}=<墨尺仓库路径>，本脚本自动启动")
    try:
        launch_server(ruler_dir, port)
    except OSError as exc:
        return f"自动启动墨尺服务失败：{exc}"
    deadline = time.time() + timeout
    while time.time() < deadline:
        if alive():
            print(f"[i] 已自动启动墨尺服务（ruler_dir={ruler_dir}，端口 {port}）")
            return None
        time.sleep(0.5)
    return f"自动启动墨尺服务超时（{timeout:.0f}s），请手动启动后重试"


def call_analyze(base_url, text, name, timeout):
    """POST /api/analyze。成功返回 dict，失败抛 RuntimeError。"""
    payload = json.dumps({"text": text, "name": name}).encode("utf-8")
    req = urllib.request.Request(
        base_url + "/api/analyze", data=payload, method="POST",
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", errors="replace")[:150]
        except Exception:
            pass
        raise RuntimeError(f"HTTP {e.code}：{detail or e.reason}")
    except (urllib.error.URLError, OSError) as e:
        raise RuntimeError(f"连接墨尺服务失败：{e}")
    except json.JSONDecodeError:
        raise RuntimeError("响应不是合法 JSON")
    if not isinstance(data, dict) or "chapters" not in data:
        raise RuntimeError(f"响应异常：{str(data)[:150]}")
    return data


def worst_items(items, top):
    """40 项逐项分里取最低的前 top 项（<7 才算值得看的短板）。"""
    if not isinstance(items, dict):
        return []
    rows = sorted(((k, v) for k, v in items.items() if isinstance(v, (int, float)) and v < 7),
                  key=lambda x: x[1])
    return [f"{k}={v:.1f}" for k, v in rows[:top]]


def evaluate(total, floor, min_):
    if total < floor:
        return "fail"
    if total < min_:
        return "warn"
    return "pass"


def _score_arg(text):
    try:
        v = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"不是数字：{text}")
    if not math.isfinite(v) or not 0 <= v <= 10:
        raise argparse.ArgumentTypeError(f"须为 0-10 的有限数：{text}")
    return v


def _relevel_reused(rows, floor, min_):
    """旧数据按本轮阈值重判（v7.25，与朱雀通路同规则）：数值沿用上轮省时间，
    结论必须反映当前交付线——此前提高阈值后 --only 局部重测，未重测章仍沿用旧「通过」。"""
    for r in rows:
        if r.get("reused") and r.get("level") != "error":
            r["level"] = evaluate(r["total"], floor, min_)


# ─────────────── 报告（与朱雀报告同构：轮次/合并/较上轮）───────────────

def load_prev_report(path):
    """读上一轮墨尺报告 -> (轮次, {章号: total}, {章号: 行dict})。
    数字列损坏的行跳过（「失败」结论行除外），不再整表崩溃（v7.25）。"""
    if not os.path.isfile(path):
        return 0, {}, {}
    rnd, prev, rows = 0, {}, {}
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                m = re.search(r"轮次[:：]\s*(\d+)", line)
                if m:
                    rnd = int(m.group(1))
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) < 10 or not cells[0].isdigit():
                    continue
                num = int(cells[0])
                if not re.fullmatch(r"[\d.]+", cells[2]):
                    if "失败" in cells[9]:
                        rows[num] = {"num": num, "title": cells[1], "level": "error",
                                     "prev": None, "weak": [], "reused": True}
                    continue
                try:
                    total = float(cells[2])
                    dims = [float(cells[i]) for i in range(3, 8)]
                except ValueError:
                    continue
                verdict = cells[9]
                level = ("fail" if "不达标" in verdict else
                         "warn" if "警告" in verdict else
                         "error" if "失败" in verdict else "pass")
                rows[num] = {"num": num, "title": cells[1], "level": level,
                             "total": total, "dims": dims,
                             "prev": None, "weak": [], "reused": True}
                prev[num] = total
    except OSError:
        return 0, {}, {}
    return rnd, prev, rows


def write_report(path, rnd, rows, floor, min_):
    n_fail = sum(1 for r in rows if r["level"] == "fail")
    n_warn = sum(1 for r in rows if r["level"] == "warn")
    n_err = sum(1 for r in rows if r["level"] == "error")
    n_pass = len(rows) - n_fail - n_warn - n_err
    lines = [
        f"# 墨尺检测报告（轮次：{rnd} ｜ {time.strftime('%Y-%m-%d %H:%M')}）",
        "",
        f"参数：达标线{min_*10:g}分/硬下限{floor*10:g}分（人类分=total×10，100满分） ｜ 送检 {len(rows)} 章 ｜ "
        f"通过 {n_pass} ｜ 警告 {n_warn} ｜ **不达标 {n_fail}** ｜ 失败 {n_err}",
        "",
        "| 章号 | 标题 | 总分 | 真人感 | 人味 | 代入感 | 节奏 | 句法 | 较上轮 | 结论 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        if r["level"] == "error":
            lines.append(f"| {r['num']} | {r['title']} | - | - | - | - | - | - | - | 检测失败 |")
            continue
        if r.get("reused"):
            delta_s = "上轮值"
        else:
            delta = r["total"] - r["prev"] if r["prev"] is not None else None
            delta_s = f"{delta:+.1f}" if delta is not None else "-"
        verdict = {"fail": "**不达标**", "warn": "警告", "pass": "通过"}[r["level"]]
        d = r["dims"]
        lines.append(f"| {r['num']} | {r['title']} | {r['total']:.1f} | {d[0]:.1f} | {d[1]:.1f}"
                     f" | {d[2]:.1f} | {d[3]:.1f} | {d[4]:.1f} | {delta_s} | {verdict} |")
    fix_list = [r for r in rows if r["level"] in ("fail", "warn")]
    err_list = [r for r in rows if r["level"] == "error"]
    lines.append("")
    if fix_list:
        lines.append("## 待修复清单（总分低优先；按最差指标项交《去AI味手册》8 Gate 定向改写）")
        lines.append("")
        for r in fix_list:
            weak = "、".join(r["weak"]) if r["weak"] else "（沿用上轮，重测后出短板项）"
            lines.append(f"- **第{r['num']}章 {r['title']}** total={r['total']:.1f}"
                         f"（{r['level']}{'，上轮数据' if r.get('reused') else ''}）短板：{weak}")
    if err_list:
        lines.append("## 检测失败（未测出≠不达标，排查后 --only 重测）")
        lines.append("")
        for r in err_list:
            # 失败原因一并落报告（v7.30：此前只打控制台，事后排查丢信息）
            reason = f"（原因：{r['err']}）" if r.get("err") else ""
            lines.append(f"- 第{r['num']}章 {r['title']}{reason}")
    if not fix_list and not err_list:
        lines.append("## 待修复清单")
        lines.append("")
        lines.append("无——全部章节达标，可交付。")
    lines.append("")
    lines.append("> 循环协议：修复后 `--only` 只重测未达标章；单章连续两轮涨幅<0.5分或重测满3轮 → 移交人工。")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def analyze_one(base_url, path, top, timeout):
    """读文件→送检。返回 (row, error_str)。"""
    title = os.path.basename(path)
    try:
        text = load_text(path)
    except OSError as e:
        return None, f"无法读取文件：{e}"
    try:
        lines, _ = body_lines(text)
        body = "\n".join(lines)
        n = count_chars(body)
        if n < MIN_CHARS:
            return None, f"纯正文仅 {n} 字（<{MIN_CHARS}），不足送检"
        data = call_analyze(base_url, body, title, timeout)
        chs = data.get("chapters") or []
        if not chs:
            return None, "响应无章节数据"
        sc = chs[0].get("score") if isinstance(chs[0], dict) else None
        if not isinstance(sc, dict) or not sc:
            return None, "响应缺少 score 评分数据（按检测失败处理，不判不达标）"
        try:
            raw_total = sc.get("total")
            if raw_total is None:
                return None, "响应 score 缺少 total 总分（按检测失败处理，不判不达标）"
            total = float(raw_total)
            raw_dims = [sc.get(k) for k, _ in DIMS]
            if any(x is None for x in raw_dims):
                return None, "响应 score 缺少五维键（按检测失败处理，不判不达标）"
            dims = [float(x) for x in raw_dims]
        except (TypeError, ValueError):
            return None, "响应评分不是数字（total/五维）"
        if not math.isfinite(total) or not 0 <= total <= 10:
            return None, f"响应总分超出 0-10：{total}"
        dims = [d if math.isfinite(d) and 0 <= d <= 10 else 0.0 for d in dims]
        return {
            "total": total,
            "dims": dims,
            "weak": worst_items(chs[0].get("items") or {}, top),
            "violations": len(chs[0].get("violations") or []),
        }, None
    except RuntimeError as e:
        return None, str(e)


def run_single(args):
    if not os.path.isfile(args.file):
        print(f"[✗] 文件不存在：{args.file}")
        return 2
    err = ensure_server(args.url)
    if err:
        print(f"[✗] {err}")
        return 2
    print(f"[i] 墨尺本地检测：{os.path.basename(args.file)}（0-10 分，越高越像真人）")
    row, error = analyze_one(args.url, args.file, args.top, args.timeout)
    if error:
        print(f"[✗] 检测未完成：{error}")
        print("    注意：未测出 ≠ 不达标，本结论不触发交付闸门；排查后重跑即可")
        return 2 if "不足送检" in error else 3
    lvl = evaluate(row["total"], args.floor, args.min)
    human = row["total"] * 10
    dims_s = " ｜ ".join(f"{cn} {v:.1f}" for (_, cn), v in zip(DIMS, row["dims"]))
    print(f"[i] 五维：{dims_s}")
    print(f"[i] 人类分 {human:.0f}/100（total×10）")
    if row["weak"]:
        print(f"[i] 短板指标（低分前{args.top}）：{'、'.join(row['weak'])}")
    if row["violations"]:
        print(f"[!] 合规违规 {row['violations']} 处（详见墨尺网页端）")
    print("-" * 46)
    if lvl == "fail":
        print(f"[✗] 人类分 {human:.0f} < 硬下限 {args.floor*10:g} —— 禁止交付")
        print(f"结论：墨尺检测未通过（人类分 {human:.0f} < {args.floor*10:g}）")
        print(f"摘要：墨尺人类分={human:.0f}（total={row['total']:.1f}；真人感{row['dims'][0]:.1f}"
              f"/人味{row['dims'][1]:.1f}/代入{row['dims'][2]:.1f}/节奏{row['dims'][3]:.1f}"
              f"/句法{row['dims'][4]:.1f}） —— 按短板指标定向改写后重测")
        return 1
    if lvl == "warn":
        print(f"[!] 人类分 {human:.0f}（≥硬下限 {args.floor*10:g}，<达标线 {args.min*10:g}）"
              f"—— 通过，但须按短板指标过目")
        print("结论：墨尺检测通过（带警告）✓")
        print(f"摘要：墨尺人类分={human:.0f}（total={row['total']:.1f}） —— 人工过目短板指标后可交付")
        return 0
    print(f"[✓] 人类分 {human:.0f} ≥ 达标线 {args.min*10:g}，读感达标")
    print("结论：墨尺检测通过 ✓")
    print(f"摘要：墨尺人类分={human:.0f}（total={row['total']:.1f}） —— 可交付")
    return 0


def run_book(args):
    book_dir = os.path.join(args.book, "书稿")
    if not os.path.isdir(book_dir):
        print(f"[✗] 书稿目录不存在：{book_dir}")
        return 2
    chapters = collect_chapters(book_dir)
    if not chapters:
        print(f"[✗] {book_dir} 下没有可识别的章节文件（第X章_标题.md/.txt）")
        return 2
    only = parse_only(args.only) if args.only else None
    if args.only and only is None:
        print(f"[✗] --only 格式不对：{args.only}（示例：3,7-12）")
        return 2
    if only:
        chapters = [c for c in chapters if c[0] in only]
        if not chapters:
            print(f"[✗] --only {args.only} 在书稿里没有匹配到章节")
            return 2
    err = ensure_server(args.url)
    if err:
        print(f"[✗] {err}")
        return 2

    report_path = os.path.join(args.book, REPORT_NAME)
    prev_rnd, prev_map, prev_rows = load_prev_report(report_path)
    rnd = prev_rnd + 1
    tested = {c[0] for c in chapters}
    # 已删/改号章的旧行剔除（v7.30 幽灵章：旧行被永久复用会让退出码卡住且 --only 清不掉）
    all_nums = {c[0] for c in collect_chapters(book_dir)}
    ghosts = [num for num in sorted(prev_rows) if num not in tested and num not in all_nums]
    rows = [prev_rows[num] for num in sorted(prev_rows)
            if num not in tested and num in all_nums]
    if ghosts:
        print(f"[i] 上轮报告中第 {'、'.join(str(n) for n in ghosts)} 章已不在书稿里，旧结论剔除")
    print(f"[i] 墨尺全书检测 第{rnd}轮：本轮检测 {len(chapters)} 章"
          f"（通过线{args.min:g}/硬下限{args.floor:g}，总分越高越好"
          f"{'，其余 ' + str(len(rows)) + ' 章沿用上轮' if rows else ''}）")

    for i, (num, fname, title) in enumerate(chapters):
        label = f"第{num}章 {title or ''}".strip()
        row, error = analyze_one(args.url, os.path.join(book_dir, fname), args.top, args.timeout)
        if error:
            rows.append({"num": num, "title": title or fname, "level": "error",
                         "prev": None, "weak": [], "reused": False, "err": str(error)[:80]})
            print(f"[!] {label}：检测失败——{error}")
        else:
            lvl = evaluate(row["total"], args.floor, args.min)
            mark = {"fail": "[✗]", "warn": "[!]", "pass": "[✓]"}[lvl]
            print(f"{mark} {label}：人类分={row['total']*10:.0f}（total={row['total']:.1f}；"
                  f"真人感{row['dims'][0]:.1f}/节奏{row['dims'][3]:.1f}）")
            rows.append({"num": num, "title": title or fname, "level": lvl,
                         "total": row["total"], "dims": row["dims"],
                         "prev": prev_map.get(num), "weak": row["weak"], "reused": False})
        if i < len(chapters) - 1 and args.delay > 0:
            time.sleep(args.delay)

    mind_dir = os.path.dirname(report_path)
    if mind_dir and not os.path.isdir(mind_dir):
        os.makedirs(mind_dir, exist_ok=True)
    _relevel_reused(rows, args.floor, args.min)
    rows.sort(key=lambda r: r["num"])
    write_report(report_path, rnd, rows, args.floor, args.min)

    n_fail = sum(1 for r in rows if r["level"] == "fail")
    n_warn = sum(1 for r in rows if r["level"] == "warn")
    n_err = sum(1 for r in rows if r["level"] == "error")
    print("-" * 46)
    print(f"报告已写入：{report_path}")
    if n_fail:
        print(f"结论：第{rnd}轮检测未通过——不达标 {n_fail} 章、警告 {n_warn} 章。"
              f"按报告「待修复清单」短板指标定向改写后 --only 重测。")
        return 1
    if n_err:
        print(f"结论：有 {n_err} 章检测失败（未测出≠不达标），排查后 --only 重测失败章。")
        return 3
    print(f"结论：第{rnd}轮全部通过 ✓（其中警告 {n_warn} 章需按短板指标过目）")
    return 0


def main():
    ap = argparse.ArgumentParser(
        description=f"墨尺本地AI味检测 v{SKILL_VERSION}（0-10分越高越像真人；朱雀额度用尽的本地兜底）",
        epilog="服务：默认 127.0.0.1:8765；先 python scripts/mochi_setup.py 一键安装"
               "（持久化路径，免环境变量）。退出码 0=通过 / 1=不达标禁止交付 / 2=输入或配置错误 / 3=分析失败。")
    ap.add_argument("file", nargs="?", help="章节文件（.md/.txt）；与 --book 二选一")
    ap.add_argument("--book", default="", metavar="项目根",
                    help="全书模式：扫 <项目根>/书稿/ 逐章检测，报告落盘 mind/墨尺检测报告.md")
    ap.add_argument("--only", default="", help="全书模式重测指定章（示例：3,7-12）")
    ap.add_argument("--min", type=_score_arg, default=DEFAULT_MOCHI_MIN, help=f"总分通过线0-10（默认{DEFAULT_MOCHI_MIN}=人类分90，真源=常量表·六）")
    ap.add_argument("--floor", type=_score_arg, default=DEFAULT_MOCHI_FLOOR, help=f"总分硬下限0-10（默认{DEFAULT_MOCHI_FLOOR}=人类分80，低于禁止交付）")
    ap.add_argument("--top", type=int, default=5, help="展示最差指标项个数（默认5）")
    ap.add_argument("--url", default=DEFAULT_URL, help="墨尺服务地址（默认 127.0.0.1:8765）")
    ap.add_argument("--delay", type=float, default=0, help="全书模式章节间隔秒数（本地默认0）")
    ap.add_argument("--timeout", type=int, default=60, help="单章分析超时秒数（默认60）")
    args = ap.parse_args()

    if not args.book and not args.file:
        ap.error("需要章节文件路径，或 --book <项目根> 进入全书模式")
    if args.floor > args.min:
        ap.error("--floor 不能大于 --min")
    if args.book:
        sys.exit(run_book(args))
    sys.exit(run_single(args))


if __name__ == "__main__":
    main()
