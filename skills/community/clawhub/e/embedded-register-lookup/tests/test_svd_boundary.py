# -*- coding: utf-8 -*-
"""SVD 能力边界声明回归：JSON/text/md 三格式都必须带边界，查询结果不丢。"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, "scripts", "lookup.py")


def run(*args):
    r = subprocess.run([sys.executable, SCRIPT] + list(args), cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=60)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def test_json_envelope_carries_capability_limits():
    rc, out = run("lookup", "GPIOA.MODER", "--demo", "--format", "json")
    assert rc == 0, out
    env = json.loads(out)
    assert env["ok"] is True
    assert env["results"], "查询结果不能为空"
    cl = env.get("capabilityLimits")
    assert isinstance(cl, dict), "缺少 capabilityLimits"
    ids = {x["id"] for x in cl["notIncluded"]}
    assert ids == {"errata", "unlock_sequence", "crc_exclusion_rules",
                   "dynamic_address_timing", "read_write_alias_semantics"}
    assert "15" in cl["errorRateNote"] and "20" in cl["errorRateNote"]
    assert all(x.get("action") for x in cl["notIncluded"])


def test_text_and_md_append_boundary_footer():
    for fmt in ("text", "md"):
        rc, out = run("lookup", "GPIOA.MODER", "--demo", "--format", fmt)
        assert rc == 0, out
        assert "SVD 能力边界" in out
        assert "勘误" in out and "解锁" in out and "CRC" in out
        assert "15%–20%" in out or "15%" in out
        assert "MODER" in out, "追加边界不能吞掉原查询结果"


def test_error_path_still_carries_capability_limits():
    rc, out = run("lookup", "NO_SUCH_PERIPH_XYZ.CR1", "--demo", "--format", "json")
    assert rc == 1, out
    env = json.loads(out)
    assert env["ok"] is False and env["errors"]
    assert "capabilityLimits" in env
