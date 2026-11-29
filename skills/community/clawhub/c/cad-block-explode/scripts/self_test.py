#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""self_test.py — 端到端回归：造图 → 底座识图 → 契约 → 总线 → 炸开 → 校验。

刻意走完整链路，用来证明本技能确实不自己解图：
图是由 cad-file-reader 扫的，契约里每一行都来自它的 block_geometry。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL_DIR / "scripts"
ENTRY = SCRIPTS / "cad_block_explode.py"
HOME = Path.home()


def reader_scan() -> Path | None:
    for root in (HOME / ".workbuddy" / "skills", HOME / ".codex" / "skills"):
        candidate = root / "cad-file-reader" / "scripts" / "cad_scan.sh"
        if candidate.is_file():
            return candidate
    return None


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def make_fixture(path: Path) -> str:
    sys.path.insert(0, str(Path(reader_scan()).resolve().parent.parent / "vendor"))
    import ezdxf

    doc = ezdxf.new("R2010", setup=True)
    block = doc.blocks.new("UNIT")
    block.add_line((0, 0), (100, 0))
    block.add_line((0, 0), (0, 100), dxfattribs={"layer": "0", "color": 0})
    block.add_circle((50, 50), 20)
    msp = doc.modelspace()
    msp.add_blockref("UNIT", (0, 0), dxfattribs={"layer": "STEEL"})
    msp.add_blockref("UNIT", (500, 0), dxfattribs={"layer": "STEEL", "rotation": 30})

    # 动态块匿名实例：底座不记录这类实例的块名，只能靠用户给句柄
    anon = doc.blocks.new("*U9")
    anon.add_line((0, 0), (100, 0))
    anon.add_line((0, 0), (0, 100))
    dynamic = msp.add_blockref("*U9", (1000, 0))
    dynamic.set_xdata("AcDbBlockRepBTag", [(1005, "UNIT")])

    doc.layers.add("STEEL")
    doc.saveas(str(path))
    return str(dynamic.dxf.handle)


def make_cycle_fixture(path: Path) -> None:
    """循环嵌套的坏图：A 引 B、B 又引 A。--depth 0 必须靠硬上限停住。"""
    sys.path.insert(0, str(Path(reader_scan()).resolve().parent.parent / "vendor"))
    import ezdxf

    doc = ezdxf.new("R2010")
    a = doc.blocks.new("CYA")
    b = doc.blocks.new("CYB")
    a.add_line((0, 0), (10, 0))
    a.add_blockref("CYB", (0, 5))
    b.add_line((0, 0), (10, 10))
    b.add_blockref("CYA", (0, 10))
    doc.modelspace().add_blockref("CYA", (0, 0))
    doc.saveas(str(path))


def main() -> int:
    steps: list[dict] = []
    ok = True

    def step(name: str, passed: bool, detail: str = "") -> None:
        nonlocal ok
        ok = ok and passed
        steps.append({"name": name, "ok": passed, "detail": detail})

    check = run([sys.executable, str(ENTRY), "check", "--json"])
    try:
        info = json.loads(check.stdout)
    except Exception:
        info = {}
    step("check", bool(info.get("ready")), json.dumps(
        {k: info.get(k) for k in ("reader", "bus", "ezdxf")}, ensure_ascii=False))

    # 入口闸门：与其余算量技能同一套退出码。缺依赖就停，不许自己解图。
    step("gate_check_exit0", check.returncode == 0 and info.get("exit_code") == 0,
         f"check 退出码 {check.returncode}，报告码 {info.get('exit_code')}")

    sb = Path(tempfile.mkdtemp(prefix="cadblockexplode_gate_"))
    sb_reader = sb / "cad-file-reader"
    (sb_reader / "scripts").mkdir(parents=True)
    (sb_reader / "SKILL.md").write_text("# stub", encoding="utf-8")
    # 闸门自身只要求 0.41.0，本技能门槛 0.42.3：旧底座必须在这一层被拦下，
    # 否则会静默用不收录 *U 的底座识图，--block 原名全线命中不了。
    (sb_reader / "manifest.json").write_text('{"version": "0.41.1"}', encoding="utf-8")
    p = run([sys.executable, str(ENTRY), "check"],
            env={**os.environ, "CODEX_SKILLS_ROOT": str(sb)})
    step("gate_reader_floor_20", p.returncode == 20,
         f"底座 0.41.1 → 退出码 {p.returncode}（期望 20）")

    (sb_reader / "manifest.json").write_text('{"version": "0.47.0"}', encoding="utf-8")
    p = run([sys.executable, str(ENTRY), "check"],
            env={**os.environ, "CODEX_SKILLS_ROOT": str(sb)})
    step("gate_bus_missing_21", p.returncode == 21,
         f"只有底座没有总线 → 退出码 {p.returncode}（期望 21）")

    scan = reader_scan()
    if scan is None:
        step("reader_available", False, "缺 cad-file-reader，跳过后续")
        print(json.dumps({"ok": False, "steps": steps}, ensure_ascii=False, indent=2))
        return 3

    tmp = Path(tempfile.mkdtemp(prefix="cadblockexplode_selftest_"))
    env = dict(os.environ)
    env["SKILLBUS_STATE_DIR"] = str(tmp / "bus")
    try:
        drawing = tmp / "fixture.dxf"
        dyn_handle = make_fixture(drawing)
        step("fixture", drawing.is_file(), f"{drawing}（动态块句柄 {dyn_handle}）")

        detail = tmp / "detail.json"
        proc = run([str(scan), str(drawing), "--with-geom", "--with-block-expand",
                    "--detail-json", str(detail), "--format", "json", "-o", str(tmp / "scan")])
        step("reader_scan", detail.is_file(), (proc.stderr or "")[-200:])
        if not detail.is_file():
            raise SystemExit

        contract = tmp / "contract.json"
        proc = run([sys.executable, str(ENTRY), "ingest", "--detail", str(detail),
                    "--source", str(drawing), "--out", str(contract)], env=env)
        step("ingest", contract.is_file(), (proc.stdout or proc.stderr)[-200:])
        if not contract.is_file():
            raise SystemExit

        contract_data = json.loads(contract.read_text(encoding="utf-8"))
        dyn_entry = contract_data["blocks"].get("*U9") or {}
        step("dyn_block_in_contract", bool(dyn_entry.get("dynamic_of")),
             f"*U9 的 dynamic_of={dyn_entry.get('dynamic_of')}"
             f"（底座需 ≥0.42.3 才收录 *U 匿名块）")

        # 来源闸门：手工拼的契约（无 provenance / contract_id）必须在 list 阶段就 22，
        # 不能等到炸完才发现块证据不是底座给的
        bad = tmp / "bad_contract.json"
        bad.write_text(json.dumps({
            "schema": "cad-explode-contract/v1",
            "blocks": {},
            "source": {"sha256": "a" * 64},
        }, ensure_ascii=False), encoding="utf-8")
        p = run([sys.executable, str(ENTRY), "list", "--contract", str(bad)], env=env)
        step("gate_contract_22", p.returncode == 22,
             f"无 provenance/contract_id → 退出码 {p.returncode}（期望 22）")

        # DWG 在闸门就拦：不留给 ezdxf 报错，也不假装能读
        dwg_stub = tmp / "stub.dwg"
        dwg_stub.write_bytes(b"")
        p = run([sys.executable, str(ENTRY), "explode", "--source", str(dwg_stub),
                 "--block", "UNIT", "--project", "selftest"], env=env)
        step("gate_dwg_23", p.returncode == 23,
             f"直接给 DWG → 退出码 {p.returncode}（期望 23）")

        proc = run([sys.executable, str(ENTRY), "list", "--contract", str(contract), "--json"], env=env)
        listed = json.loads(proc.stdout)
        refs = sum(len(b.get("refs") or []) for b in listed["blocks"].values())
        # 2 个直接引用的 UNIT + 1 个动态块实例 *U9（原名也是 UNIT）
        step("list", refs == 3, f"顶层引用 {refs}（期望 3）")

        proc = run([sys.executable, str(ENTRY), "list", "--contract", str(contract)], env=env)
        step("list_dynamic_hint", "动态块（*U 匿名块）可用原名直接炸" in proc.stdout,
             (proc.stdout or proc.stderr)[-120:])
        step("list_has_sha", bool(listed["source"].get("sha256")), listed["source"].get("sha256", "")[:12])

        # 契约里要记清"用哪个版本的底座识的图"：manifest 是实际代码，_meta 是发布快照。
        # 两者一致说明底座发过版且版本号对齐——这是好事，不该判成失败；
        # 快照落后时也只是记录，能力判断一律以 manifest 为准。
        reader = listed.get("reader") or {}
        same = reader.get("version") == reader.get("published_version")
        step("reader_version_recorded",
             bool(reader.get("version")) and bool(reader.get("published_version")),
             f"代码版本={reader.get('version')} 发布快照={reader.get('published_version')}"
             + ("（已对齐）" if same else "（快照落后，仅记录）"))

        # 某个块的全部实例要能列出来：用户按位置认块后靠这个拿句柄
        proc = run([sys.executable, str(ENTRY), "list", "--contract", str(contract),
                    "--refs-for", "UNIT"], env=env)
        rows = [ln for ln in proc.stdout.splitlines() if ln.strip()[:1].isdigit() and "：" not in ln]
        step("list_refs_for", proc.returncode == 0 and len(rows) >= 1 and "句柄" in proc.stdout,
             f"{len(rows)} 行实例" + ("；" + proc.stdout.splitlines()[-1][:60] if proc.stdout else ""))

        # 元功能：坐标不能用科学计数法（百万级坐标会退化成 1.00804e+06），
        # 乱码块名和天正符号要各归各类，否则 list 会把噪音当业务块推荐
        sys.path.insert(0, str(SCRIPTS))
        import cad_block_explode as cbe

        step("fmt_num_plain", cbe._fmt_num(1008041.2) == "1008041.2"
             and "e" not in cbe._fmt_num(1e7).lower(),
             f"1008041.2 -> {cbe._fmt_num(1008041.2)}；1e7 -> {cbe._fmt_num(1e7)}")
        step("classify_garbled", cbe._classify_block_name("\x01\x01\ufffdabc")[0] == "名称乱码",
             str(cbe._classify_block_name("\x01\x01\ufffdabc")))
        step("classify_addon", cbe._classify_block_name("_tsdbk") == ("软件符号", True),
             str(cbe._classify_block_name("_tsdbk")))

        out = tmp / "unit_exploded.dxf"
        proc = run([sys.executable, str(ENTRY), "explode", "--contract", str(contract),
                    "--source", str(drawing), "--block", "UNIT", "--out", str(out)], env=env)
        step("explode", out.is_file(), (proc.stdout or proc.stderr)[-240:])
        step("dynamic_covered", "不在契约覆盖内" not in proc.stdout,
             "动态块实例应已被契约覆盖，不该再提示未覆盖")
        if out.is_file():
            sys.path.insert(0, str(Path(scan).resolve().parent.parent / "vendor"))
            import ezdxf

            doc = ezdxf.readfile(str(out))
            msp = doc.modelspace()
            kinds = Counter(e.dxftype() for e in msp)
            remaining = [e.dxf.name for e in msp.query("INSERT")]
            # --block UNIT 应连动态块实例（原名也是 UNIT）一起炸：3 个实例 × 2 条线
            step("explode_no_insert", not remaining, f"剩余 INSERT {remaining}")
            step("explode_line_count", kinds.get("LINE", 0) == 6, f"LINE={kinds.get('LINE', 0)}（期望 6）")
            layers = {e.dxf.layer for e in msp if e.dxftype() == "LINE"}
            step("layer_inherit", "STEEL" in layers, f"线所在层 {sorted(layers)}")
            ledger = json.loads(out.with_suffix(".ledger.json").read_text(encoding="utf-8"))
            step("ledger", ledger["result"]["exploded"] == 3 and ledger["final_quantity"] is False,
                 f"exploded={ledger['result']['exploded']}（含 1 个动态块实例）")

            # DWG 输出：装了 ODA 才验，没装就明确跳过（不能让没装 ODA 的机器红）
            dwg_path = out.with_suffix(".dwg")
            dwg_info = (ledger.get("output") or {}).get("dwg") or {}
            if cbe.find_oda() is None:
                step("dwg_output", True, "跳过：本机没有 ODA，只出 DXF")
            else:
                step("dwg_output", dwg_path.is_file() and dwg_info.get("ok") is True,
                     f"DWG {dwg_path.name}，{dwg_info.get('bytes', 0)} 字节"
                     f"（{dwg_info.get('version')} / ODA {dwg_info.get('tool_version')}）")
                check = dwg_info.get("verify") or {}
                step("dwg_roundtrip_verified",
                     check.get("ok") is True
                     and check.get("entities") == check.get("entities_expected")
                     and not check.get("missing_layers"),
                     f"回读 {check.get('entities')}/{check.get('entities_expected')} 实体，"
                     f"{check.get('layers')}/{check.get('layers_expected')} 图层")

                # 关掉 DWG 时不该凭空多出文件
                off_out = tmp / "nodwg.dxf"
                run([sys.executable, str(ENTRY), "explode", "--contract", str(contract),
                     "--source", str(drawing), "--block", "UNIT", "--no-dwg",
                     "--out", str(off_out)], env=env)
                step("dwg_off_flag", off_out.is_file() and not off_out.with_suffix(".dwg").exists(),
                     f"加了 --no-dwg 后 DWG 是否存在：{off_out.with_suffix('.dwg').exists()}")

            # 干跑只估算，绝不落盘
            dry_out = tmp / "dry.dxf"
            proc = run([sys.executable, str(ENTRY), "explode", "--contract", str(contract),
                        "--source", str(drawing), "--block", "UNIT", "--dry-run", "--json",
                        "--out", str(dry_out)], env=env)
            try:
                payload = json.loads(proc.stdout) or {}
            except Exception:
                payload = {}
            est = payload.get("estimate") or {}
            step("dry_run",
                 payload.get("dry_run") is True and not dry_out.exists(),
                 f"目标 {est.get('target_instances')} 个，未落盘"
                 if payload else (proc.stderr or "")[-160:])
            # 净增口径：生成数 − 被替换掉的引用数，且要和真实执行的 delta 对得上。
            # 0.3.0 之前这里直接把生成数当净增，实例越多高估越多。
            net = est.get("entities_projected_added")
            gen = est.get("entities_generated")
            rem = est.get("entities_removed")
            delta = (ledger.get("result") or {}).get("entities_delta")
            step("dry_run_net_matches_ledger",
                 isinstance(net, int) and net == (gen - rem) and net == delta,
                 f"净增={net} 生成={gen} 移除={rem}，台账 delta={delta}")

            # 炸开前后包围盒必须一致（防静默丢图）
            gc = ledger["result"].get("geometry_check") or {}
            step("geometry_check", gc.get("ok") is True,
                 json.dumps(gc, ensure_ascii=False)[:90])

            ver_out = tmp / "r2000.dxf"
            run([sys.executable, str(ENTRY), "explode", "--contract", str(contract),
                 "--source", str(drawing), "--block", "UNIT", "--out", str(ver_out),
                 "--dxf-version", "R2000"], env=env)
            version = ezdxf.readfile(str(ver_out)).dxfversion if ver_out.is_file() else None
            step("dxf_version_down", version == "AC1015", f"写出 {version}（期望 AC1015）")

            # 契约外的动态块匿名实例：只能靠用户显式句柄
            hd_out = tmp / "dyn_handle.dxf"
            proc = run([sys.executable, str(ENTRY), "explode", "--contract", str(contract),
                        "--source", str(drawing), "--handle", dyn_handle,
                        "--out", str(hd_out)], env=env)
            step("user_handle_dynamic",
                 hd_out.is_file() and "动态块名翻译" in proc.stdout,
                 (proc.stdout or proc.stderr)[-200:])

        wrong = tmp / "wrong.dxf"
        shutil.copy(drawing, wrong)
        with wrong.open("ab") as fh:
            fh.write(b"\n")
        proc = run([sys.executable, str(ENTRY), "explode", "--contract", str(contract),
                    "--source", str(wrong), "--block", "UNIT", "--out", str(tmp / "y.dxf")], env=env)
        step("reject_changed_file", "指纹不一致" in (proc.stderr + proc.stdout), "")

        proc = run([sys.executable, str(ENTRY), "ingest", "--detail", str(detail),
                    "--source", str(drawing), "--out", str(tmp / "c2.json"),
                    "--push", "--project", "selftest"], env=env)
        step("bus_push", "已推送到总线" in proc.stdout, (proc.stdout or proc.stderr)[-160:])
        proc = run([sys.executable, str(ENTRY), "explode", "--project", "selftest",
                    "--source", str(drawing), "--block", "UNIT", "--out", str(tmp / "z.dxf")], env=env)
        step("bus_resolve", (tmp / "z.dxf").is_file(), (proc.stdout or proc.stderr)[-200:])

        # 循环嵌套的坏图：--depth 0 必须靠硬上限停住，不能无限下探
        cyc = tmp / "cycle.dxf"
        make_cycle_fixture(cyc)
        cyc_detail = tmp / "cyc_detail.json"
        run([str(scan), str(cyc), "--with-geom", "--with-block-expand",
             "--detail-json", str(cyc_detail), "--format", "json", "-o", str(tmp / "cyc_scan")])
        cyc_contract = tmp / "cyc_contract.json"
        run([sys.executable, str(ENTRY), "ingest", "--detail", str(cyc_detail),
             "--source", str(cyc), "--out", str(cyc_contract)], env=env)
        import time

        started = time.time()
        try:
            proc = run([sys.executable, str(ENTRY), "explode", "--contract", str(cyc_contract),
                        "--source", str(cyc), "--block", "CYA", "--depth", "0",
                        "--out", str(tmp / "cyc_out.dxf")], env=env, timeout=40)
            elapsed = time.time() - started
            step("cycle_guard", elapsed < 20 and "未收敛" in proc.stdout,
                 f"{elapsed:.1f}s，{'有' if '未收敛' in proc.stdout else '缺'}兜底警告")
        except subprocess.TimeoutExpired:
            step("cycle_guard", False, "40s 未返回 —— --depth 0 在循环块上死循环了")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print(json.dumps({"ok": ok, "steps": steps}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
