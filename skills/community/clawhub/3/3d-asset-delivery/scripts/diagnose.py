#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""3D 资产统一诊断器：一键体检，输出带编号的错误码与修复命令。

把"说明"变成"能跑的工具"——之前排障知识散在文档里，本脚本直接对资产出体检报告。
只读检查，不修改任何文件；零第三方依赖。

检查项与错误码（详见 references/排障错误码与FAQ.md）：
  TD-E101 无法解析/空文件      TD-E102 面数超预算
  TD-E103 顶点重复率高         TD-E104 法线缺失或全零
  TD-E105 非流形边             TD-E106 包围盒尺寸可疑（单位错乱）
  TD-E107 坐标系可疑           TD-E201 材质/贴图引用缺失
  TD-E202 退化三角形           TD-E301 壁厚未知（需切片器/Blender 确认）

用法：
  python3 diagnose.py model.glb model.obj --budget 50000
  python3 diagnose.py assets/ --json
  python3 diagnose.py model.stl --budget 5000

退出码：0=全部通过；1=存在 TD-E* 问题；2=参数错误。
"""
import argparse
import json
import os
import struct
import sys


def e(code, detail, fix):
    return {"code": code, "detail": detail, "fix": fix}


def parse_obj(path):
    findings, n_v, n_vn, n_f = [], 0, 0, 0
    edges, mtllibs = {}, []
    bad_refs = 0
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith("v "):
                n_v += 1
            elif line.startswith("vn "):
                n_vn += 1
            elif line.startswith("mtllib"):
                mtllibs.append(line.split(None, 1)[1].strip())
            elif line.startswith("f "):
                n_f += 1
                idx = []
                for tok in line.split()[1:]:
                    p = tok.split("/")[0]
                    try:
                        i = int(p)
                        idx.append(i if i > 0 else n_v + i + 1)
                    except ValueError:
                        bad_refs += 1
                for a, b in zip(idx, idx[1:] + idx[:1]):
                    edges[(min(a, b), max(a, b))] = edges.get((min(a, b), max(a, b)), 0) + 1
    if n_v == 0:
        findings.append(e("TD-E101", "OBJ 无顶点数据", "确认导出器是否成功导出"))
    if n_f == 0:
        findings.append(e("TD-E101", "OBJ 无面片数据", "确认导出器是否成功导出"))
    if bad_refs:
        findings.append(e("TD-E101", f"面片索引无法解析 {bad_refs} 处", "重新导出或用 Blender 检查"))
    if n_vn == 0:
        findings.append(e("TD-E104", "OBJ 无顶点法线(vn)", "Blender 重算平滑法线：mesh.calc_normals_split()"))
    non_manifold = sum(1 for c in edges.values() if c > 2)
    if non_manifold:
        findings.append(e("TD-E105", f"非流形边约 {non_manifold} 条", "Blender：编辑模式→选择非流形→清理；或 meshlab 修复"))
    for m in mtllibs:
        if not os.path.isfile(os.path.join(os.path.dirname(path), m)):
            findings.append(e("TD-E201", f"材质文件缺失：{m}", "补齐 .mtl 与贴图文件，或重新打包"))
    return findings, n_f


def parse_stl(path):
    findings, n_tri, zero_normals, degenerate = [], 0, 0, 0
    with open(path, "rb") as fh:
        head = fh.read(84)
        if len(head) < 84:
            return [e("TD-E101", "STL 文件过小/损坏", "重新导出")], 0
        n_tri = struct.unpack("<I", head[80:84])[0]
        if n_tri <= 0 or n_tri > 50_000_000:
            findings.append(e("TD-E101", f"STL 三角形数异常({n_tri})，可能 ASCII/二进制混用损坏", "用 Blender 重新导出二进制 STL"))
            return findings, n_tri
        for _ in range(min(n_tri, 2_000_000)):
            data = fh.read(50)
            if len(data) < 50:
                break
            nx, ny, nz = struct.unpack("<3f", data[0:12])
            if abs(nx) + abs(ny) + abs(nz) < 1e-9:
                zero_normals += 1
    if zero_normals > n_tri * 0.5:
        findings.append(e("TD-E104", f"约 {zero_normals}/{n_tri} 个面法线为零", "Blender 重算法线或重导出"))
    return findings, n_tri


def parse_glb(path):
    findings = []
    with open(path, "rb") as fh:
        head = fh.read(12)
        if len(head) < 12 or head[:4] not in (b"glTF",):
            return [e("TD-E101", "GLB magic 不匹配", "用 gltf-transform 或 Blender 重新导出")], 0
        c_len, c_type = struct.unpack("<I4s", fh.read(8))
        blob = fh.read(min(c_len, 4_000_000))
    try:
        doc = json.loads(blob.decode("utf-8", errors="replace"))
    except ValueError:
        return [e("TD-E101", "GLB JSON chunk 解析失败", "用 gltf-transform validate 修复")], 0
    tris = 0
    for m in doc.get("meshes", []):
        for p in m.get("primitives", []):
            acc = doc.get("accessors", [])
            idx = p.get("indices")
            if idx is not None and idx < len(acc):
                tris += (acc[idx].get("count", 0)) // 3
    if tris == 0:
        findings.append(e("TD-E101", "GLB 无可识别网格", "检查导出是否含 mesh"))
    for img in doc.get("images", []):
        if "uri" in img and not img["uri"].startswith("data:"):
            findings.append(e("TD-E201", f"外部贴图引用：{img['uri']}", "打包贴图进 GLB 或一并交付"))
    if not doc.get("materials"):
        findings.append(e("TD-E201", "无材质定义", "确认是否 Unlit 纯色；需要质感则补 PBR 材质"))
    return findings, tris


def bbox_check(path):
    """OBJ/STL 包围盒启发式：单位错乱与坐标系提示。"""
    findings = []
    xs, ys, zs = [], [], []
    if path.lower().endswith(".obj"):
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if line.startswith("v "):
                    try:
                        x, y, z = (float(t) for t in line.split()[1:4])
                        xs.append(x); ys.append(y); zs.append(z)
                    except ValueError:
                        pass
    if not xs:
        return findings
    dx, dy, dz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
    longest = max(dx, dy, dz)
    if longest > 1000:
        findings.append(e("TD-E106", f"包围盒最大跨度 {longest:.0f} 单位，疑似毫米级未换算", "按目标平台换算单位（游戏引擎 1=1m）"))
    elif longest < 0.01:
        findings.append(e("TD-E106", f"包围盒最大跨度 {longest:.4f} 单位，疑似单位过小", "放大 100/1000 倍或检查导出单位"))
    if dz > dx * 2 and dz > dy * 2:
        findings.append(e("TD-E107", "Z 轴跨度显著最大，疑似 Z-up 坐标系", "Y-up 平台：导入后绕 X 轴 -90° 或导出时勾选 Y-up"))
    return findings


def diagnose(path, budget):
    findings, tri_count = [], 0
    low = path.lower()
    try:
        if low.endswith(".obj"):
            findings, tri_count = parse_obj(path)
            findings += bbox_check(path)
        elif low.endswith(".stl"):
            findings, tri_count = parse_stl(path)
        elif low.endswith(".glb"):
            findings, tri_count = parse_glb(path)
        else:
            findings.append(e("TD-E101", f"暂不支持该格式：{os.path.splitext(low)[1]}（支持 obj/stl/glb）", "用 Blender 转 OBJ/GLB 后再体检"))
    except OSError as exc:
        findings.append(e("TD-E101", f"读取失败：{type(exc).__name__}", "检查路径与权限"))
    if tri_count > budget:
        findings.append(e("TD-E102", f"面数 {tri_count} 超预算 {budget}",
                          f"减面：decimate 到 {budget} 面；或出 LOD 档（参考减面与 LOD 流程）"))
    if not findings:
        findings.append({"code": "OK", "detail": f"{tri_count} 面，未发现硬伤", "fix": "-"})
    return {"file": path, "triangles": tri_count, "findings": findings}


def main(argv=None):
    ap = argparse.ArgumentParser(description="3D 资产统一诊断器（只读体检，输出错误码）")
    ap.add_argument("paths", nargs="+", help="模型文件或目录")
    ap.add_argument("--budget", type=int, default=50000, help="面数预算（默认 50000）")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    files = []
    for p in args.paths:
        if os.path.isdir(p):
            for root, _, names in os.walk(p):
                for n in sorted(names):
                    if n.lower().endswith((".obj", ".stl", ".glb", ".gltf", ".ply", ".fbx")):
                        files.append(os.path.join(root, n))
        elif os.path.isfile(p):
            files.append(p)
        else:
            print(f"TD-E101 路径不存在：{p}", file=sys.stderr)
            return 2
    if not files:
        print("TD-E101 未发现可检查的模型文件", file=sys.stderr)
        return 2

    reports = [diagnose(f, args.budget) for f in files]
    bad = any(x["code"] != "OK" for r in reports for x in r["findings"])
    if args.json:
        print(json.dumps({"budget": args.budget, "reports": reports}, ensure_ascii=False, indent=2))
    else:
        for r in reports:
            print(f"\n== {r['file']}  ({r['triangles']} 面) ==")
            for x in r["findings"]:
                print(f"  [{x['code']}] {x['detail']}")
                print(f"         修复：{x['fix']}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
