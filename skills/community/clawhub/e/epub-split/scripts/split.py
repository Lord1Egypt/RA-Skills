#!/usr/bin/env python3
r"""按 YAML 配置拆分 EPUB —— 规避 bash 命令行正则转义坑。

正则参数写进 YAML（用 Write 工具落盘，字符串原样保留），本脚本把配置
翻译成参数列表直接交给 epub_forge CLI 执行——不经过任何 shell 字符串层，
与命令行行为完全一致（同一套校验、碎章保护、字数核对）。

用法：
    python3 scripts/split.py split.yaml

split.yaml 示例（套装书按册拆）：
    epub: ~/Downloads/套装书.epub
    out: ~/Downloads/套装书-分册
    mode: pattern            # chapter | level | size | pattern
    split_on: "^目录$"
    name_pattern: "（原书第\\d+版）"   # 卷名提取（册名常在 0 字扉页）
    volume_pattern: "（原书第\\d+版）"  # 册名页归位
    merge_below: 500          # 拆前合并 <N 字的碎章
    keep_level: false         # true=保留原目录层级，false=拍平 L1
    dry_run: true             # 先预览，确认后改 false 正式拆
    # 以下可选：
    # split_above: 30000      # 拆前切分 >N 字的巨章
    # redetect: false         # 拆前重新识别章节标题
    # patterns: ["^第.+章"]   # redetect / split_above 使用的标题正则
    # fix_levels: false       # 修复「章被嵌成上一章子级」的错乱层级
    # level: 1                # mode=level 时的层级
    # max_chars: 30000        # mode=size 时每卷目标字数

YAML 正则写法：双引号内 \\d 才是正则 \d；也可以用单引号 '（原书第\d+版）'
（单引号内反斜杠不转义，最不容易写错）。
"""
import os
import sys

_LIB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib")
sys.path.insert(0, _LIB_DIR)

try:
    import yaml
    from epub_forge.cli import main as cli_main
except ModuleNotFoundError as e:
    sys.stderr.write(f"缺少依赖: {e.name}。请先执行：python3 -m pip install beautifulsoup4 pyyaml lxml\n")
    raise SystemExit(3)

_FLAGS = {"dry_run": "--dry-run", "keep_level": "--keep-level",
          "redetect": "--redetect", "fix_levels": "--fix-levels"}
_VALUES = {"mode": "--mode", "split_on": "--split-on", "name_pattern": "--name-pattern",
           "volume_pattern": "--volume-pattern", "merge_below": "--merge-below",
           "split_above": "--split-above", "level": "--level", "max_chars": "--max-chars",
           "pattern_file": "--pattern-file"}
_ALLOWED = {"epub", "out", "patterns"} | set(_FLAGS) | set(_VALUES)


def build_argv(cfg: dict) -> list[str]:
    cfg = {str(k).replace("-", "_"): v for k, v in (cfg or {}).items()}
    unknown = sorted(set(cfg) - _ALLOWED)
    if unknown:
        raise ValueError(f"未知配置项 {unknown}；可用：{sorted(_ALLOWED)}")
    if not cfg.get("epub"):
        raise ValueError("配置缺少必填项 epub（要拆分的 .epub 路径）")
    if cfg.get("mode") == "pattern" and not cfg.get("split_on"):
        raise ValueError("mode=pattern 需要 split_on（切点正则），如 split_on: '^目录$'")

    argv = ["split", os.path.expanduser(str(cfg["epub"]))]
    if not cfg.get("dry_run"):
        argv.append(f"--outdir={os.path.expanduser(str(cfg.get('out') or 'out/分册'))}")
    for k, flag in _VALUES.items():
        v = cfg.get(k)
        if v is not None and v != "" and v is not False:
            argv.append(f"{flag}={v}")       # 用 --x=值 形式：值以 - 开头也不会被当成选项
    for k, flag in _FLAGS.items():
        if cfg.get(k):
            argv.append(flag)
    pats = cfg.get("patterns") or []
    if isinstance(pats, str):
        pats = [pats]
    argv += [f"--pattern={p}" for p in pats]
    return argv


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    try:
        with open(os.path.expanduser(sys.argv[1]), encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        if not isinstance(cfg, dict):
            raise ValueError("配置文件内容应为键值对（YAML 映射）")
        argv = build_argv(cfg)
    except (OSError, ValueError, yaml.YAMLError) as e:
        print(f"配置错误: {e}")
        return 2
    return cli_main(argv)


if __name__ == "__main__":
    sys.exit(main())
