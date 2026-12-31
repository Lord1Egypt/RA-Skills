# -*- coding: utf-8 -*-
"""CI 门禁脚本回归：基线只吸收已知问题，新增问题必须拦。"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CI = os.path.join(ROOT, "scripts", "ci_scan.py")

MAIN = """DMA_HandleTypeDef a;
DMA_HandleTypeDef b;
void f(void) {
  a.Instance = DMA2_Stream0;
  a.Init.Channel = DMA_CHANNEL_0;
  b.Instance = DMA2_Stream0;
  b.Init.Channel = DMA_CHANNEL_0;
}
"""


def run(fix, *args):
    cmd = [sys.executable, CI, "--dir", str(fix)] + list(args)
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def test_ci_fails_on_new_then_passes_with_baseline(tmp_path):
    (tmp_path / "main.c").write_text(MAIN, encoding="utf-8")
    base = tmp_path / "baseline.json"

    r1 = run(tmp_path, "--fail-on", "medium")
    assert r1.returncode == 1, r1.stdout + r1.stderr
    assert "DMA-CONFLICT-001" in r1.stdout

    r2 = run(tmp_path, "--baseline", str(base), "--update-baseline")
    assert r2.returncode == 0, r2.stdout + r2.stderr

    r3 = run(tmp_path, "--baseline", str(base))
    assert r3.returncode == 0, r3.stdout + r3.stderr
    assert "新增 0" in r3.stdout


def test_ci_catches_second_new_conflict(tmp_path):
    (tmp_path / "main.c").write_text(MAIN, encoding="utf-8")
    base = tmp_path / "baseline.json"
    run(tmp_path, "--baseline", str(base), "--update-baseline")

    (tmp_path / "more.c").write_text(
        "DMA_HandleTypeDef c;\n"
        "DMA_HandleTypeDef d;\n"
        "void g(void) {\n"
        "  c.Instance = DMA1_Stream1;\n"
        "  c.Init.Channel = DMA_CHANNEL_1;\n"
        "  d.Instance = DMA1_Stream1;\n"
        "  d.Init.Channel = DMA_CHANNEL_1;\n"
        "}\n", encoding="utf-8")
    r = run(tmp_path, "--baseline", str(base))
    assert r.returncode == 1, r.stdout + r.stderr
    assert "more.c" in r.stdout


def test_ci_match_file_ignores_line_shift(tmp_path):
    (tmp_path / "main.c").write_text(MAIN, encoding="utf-8")
    base = tmp_path / "baseline.json"
    run(tmp_path, "--baseline", str(base), "--update-baseline", "--match", "file")

    # 前面加空行，行号变化但规则/文件不变
    (tmp_path / "main.c").write_text("\n\n\n" + MAIN, encoding="utf-8")
    r = run(tmp_path, "--baseline", str(base), "--match", "file")
    assert r.returncode == 0, r.stdout + r.stderr


def test_ci_default_scope_is_nvic_dma_only(tmp_path):
    """默认只看 NVIC/DMA 项目级；逐文件通用规则用 --all-rules 才拦。"""
    (tmp_path / "main.c").write_text(
        "int buf[4];\nvoid f(void) { buf[10] = 1; }\n", encoding="utf-8")
    r0 = run(tmp_path)
    assert r0.returncode == 0, r0.stdout + r0.stderr
    assert "NVIC/DMA 项目级" in r0.stdout
    r1 = run(tmp_path, "--all-rules")
    assert r1.returncode == 1, r1.stdout + r1.stderr
    assert "全部规则" in r1.stdout


def test_ci_missing_baseline_is_usage_error(tmp_path):
    (tmp_path / "main.c").write_text(MAIN, encoding="utf-8")
    r = run(tmp_path, "--baseline", str(tmp_path / "nope.json"))
    assert r.returncode == 2, r.stdout + r.stderr
    assert "基线文件不存在" in r.stderr


def test_ci_baseline_match_mismatch_is_usage_error(tmp_path):
    (tmp_path / "main.c").write_text(MAIN, encoding="utf-8")
    base = tmp_path / "baseline.json"
    run(tmp_path, "--baseline", str(base), "--update-baseline", "--match", "file")
    r = run(tmp_path, "--baseline", str(base), "--match", "line")
    assert r.returncode == 2, r.stdout + r.stderr
    assert "请重建基线" in r.stderr


def test_ci_strict_root_blocks_mismatched_baseline(tmp_path):
    a = tmp_path / "projA"
    a.mkdir()
    (a / "main.c").write_text(MAIN, encoding="utf-8")
    base = tmp_path / "baseline.json"
    run(a, "--baseline", str(base), "--update-baseline")

    b = tmp_path / "projB"
    b.mkdir()
    (b / "main.c").write_text(MAIN, encoding="utf-8")
    r = run(b, "--baseline", str(base), "--strict-root")
    assert r.returncode == 2, r.stdout + r.stderr
    assert "root=" in r.stderr
    # 非 strict 只提示，不影响通过
    r2 = run(b, "--baseline", str(base))
    assert r2.returncode == 0, r2.stdout + r2.stderr

def test_ci_match_file_flags_extra_same_rule_finding(tmp_path):
    """file 基线只豁免已收录条数：同文件同规则多出一条新命中仍须拦截。"""
    (tmp_path / "main.c").write_text(MAIN, encoding="utf-8")
    base = tmp_path / "baseline.json"
    r0 = run(tmp_path, "--baseline", str(base), "--update-baseline", "--match", "file")
    assert r0.returncode == 0, r0.stdout + r0.stderr
    # 同文件再加一组同规则冲突（相同 rule_id + 相同文件 → 同 key）
    extra = (
        "DMA_HandleTypeDef e;\n"
        "DMA_HandleTypeDef f;\n"
        "void h(void) {\n"
        "  e.Instance = DMA1_Stream2;\n"
        "  e.Init.Channel = DMA_CHANNEL_2;\n"
        "  f.Instance = DMA1_Stream2;\n"
        "  f.Init.Channel = DMA_CHANNEL_2;\n"
        "}\n"
    )
    (tmp_path / "main.c").write_text(MAIN + "\n" + extra, encoding="utf-8")
    r = run(tmp_path, "--baseline", str(base), "--match", "file")
    assert r.returncode == 1, r.stdout + r.stderr
    assert "新增" in r.stdout and "0 条" not in r.stdout.split("新增")[1].split("\n")[0]
