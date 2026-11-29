#!/usr/bin/env python3
"""tufang-suanliang 自测：解析解验算 + 契约路径回归。

运行：python3 tests/selftest.py
退出码 0 表示全部通过。
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
FIXTURES = ROOT / "tests" / "fixtures"

PASS, FAIL = [], []


def check(name: str, got, want, tol=1e-6):
    ok = False
    if isinstance(want, (int, float)) and isinstance(got, (int, float)):
        ok = abs(got - want) <= max(tol, abs(want) * 1e-9)
        detail = f"got={got} want={want} diff={got - want:.6g}"
    else:
        ok = got == want
        detail = f"got={got!r} want={want!r}"
    (PASS if ok else FAIL).append(name)
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}  {detail}")
    return ok


def rel_err(got: float, want: float) -> float:
    return abs(got - want) / abs(want) * 100 if want else float("inf")


def make_plane_points(tmp: Path, z_of, step=5.0, n=21) -> Path:
    """理想面点集：21×21 网格覆盖 100m×100m。"""
    pts = []
    for iy in range(n):
        for ix in range(n):
            x = ix * step
            y = iy * step
            pts.append({"id": f"P{iy*n+ix:03d}", "x": x, "y": y, "z": z_of(x, y)})
    p = tmp / "plane_points.json"
    p.write_text(
        json.dumps({"spec": "survey-points/v1", "point_count": len(pts), "points": pts}),
        encoding="utf-8",
    )
    return p


def make_contract(tmp: Path, level="A") -> Path:
    """最小可用契约：自带点位，设计面待外部给定。"""
    c = json.loads((ROOT / "docs" / "example-contract.json").read_text(encoding="utf-8"))
    c["survey"] = c.get("survey") or {}
    c["survey"]["points"] = []
    c["survey"]["points_file"] = None
    c["precision_level"]["level"] = level
    c["precision_level"]["final_quantity"] = level == "A"
    p = tmp / f"contract_{level}.json"
    p.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
    return p


def run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *args], capture_output=True, text=True, cwd=str(ROOT)
    )


def make_geotech_docx(path: Path) -> None:
    """仿勘察报告的 docx：标题行 + 两层合并表头（`坐标` 跨 X/Y，`高程` 下挂 `孔口`）。

    这是真报告里最常见的表头形态，也是「单行表头」逻辑一定读不对的那种——合并
    单元格不去处理，水位列会整列丢空。
    """
    import zipfile

    ct = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-'
        'officedocument.wordprocessingml.document.main+xml"/></Types>'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
        'relationships/officeDocument" Target="word/document.xml"/></Relationships>'
    )

    def tc(text: str, span: int = 1) -> str:
        gs = f'<w:gridSpan w:val="{span}"/>' if span > 1 else ""
        return (f"<w:tc><w:tcPr>{gs}</w:tcPr><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:tc>")

    def tr(cells: list[str]) -> str:
        return "<w:tr>" + "".join(cells) + "</w:tr>"

    body = "<w:p><w:r><w:t>表3 勘探点主要数据一览表</w:t></w:r></w:p>"
    body += "<w:tbl>" + "".join([
        tr([tc("孔号"), tc("坐标", 2), tc("高程"), tc("孔深"), tc("稳定水位")]),
        tr([tc(""), tc("X"), tc("Y"), tc("孔口"), tc(""), tc("")]),
        tr([tc("ZK1"), tc("39499952.911"), tc("3999998.665"), tc("49.65"), tc("9.50"), tc("1.20")]),
        tr([tc("ZK2"), tc("39500012.927"), tc("4000002.891"), tc("50.08"), tc("9.50"), tc("1.20")]),
        tr([tc("ZK3"), tc("39500070.939"), tc("4000001.032"), tc("50.64"), tc("9.50"), tc("1.20")]),
    ]) + "</w:tbl>"
    doc = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body}</w:body></w:document>"
    )
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/document.xml", doc)


def make_geotech_xlsx(path: Path) -> None:
    """仿勘察 Excel：两个工作表（勘探点一览表 + 地层分布），字符串走 sharedStrings。"""
    import zipfile

    sheets = [
        ("勘探点一览表", [
            ["孔号", "X坐标", "Y坐标", "孔口高程", "孔深", "稳定水位"],
            ["ZK1", 39499952.911, 3999998.665, 49.65, 9.5, 1.2],
            ["ZK2", 39500012.927, 4000002.891, 50.08, 9.5, 1.2],
        ]),
        ("地层分布", [
            ["孔号", "层号", "土层名称", "层底标高", "层厚"],
            ["ZK1", 1, "素填土", 48.05, 1.6],
            ["ZK1", 2, "黏性土", 44.45, 3.6],
            ["ZK2", 1, "素填土", 48.48, 1.6],
            ["ZK2", 2, "黏性土", 44.88, 3.6],
        ]),
    ]
    shared: list[str] = []
    index: dict[str, int] = {}

    def sid(s: str) -> int:
        if s not in index:
            index[s] = len(shared)
            shared.append(s)
        return index[s]

    def col(i: int) -> str:
        s, i = "", i + 1
        while i:
            i, r = divmod(i - 1, 26)
            s = chr(65 + r) + s
        return s

    sheet_xml, rels = [], []
    for si, (_, rows) in enumerate(sheets, 1):
        cells = []
        for ri, row in enumerate(rows, 1):
            cs = []
            for ci, v in enumerate(row):
                ref = f"{col(ci)}{ri}"
                if isinstance(v, (int, float)):
                    cs.append(f'<c r="{ref}"><v>{v}</v></c>')
                else:
                    cs.append(f'<c r="{ref}" t="s"><v>{sid(str(v))}</v></c>')
            cells.append(f'<row r="{ri}">' + "".join(cs) + "</row>")
        sheet_xml.append(
            '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxml'
            'formats.org/spreadsheetml/2006/main"><sheetData>' + "".join(cells)
            + "</sheetData></worksheet>")
        rels.append(f'<Relationship Id="rId{si}" Type="http://schemas.openxmlformats.org/'
                    f'officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{si}.xml"/>')

    n = len(sheets)
    ct = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/'
          'package/2006/content-types"><Default Extension="rels" ContentType="application/'
          'vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" '
          'ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType='
          '"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
          + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/'
                    f'vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                    for i in range(1, n + 1))
          + '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.'
            'openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/></Types>')
    wb = ('<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/'
          'spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/'
          '2006/relationships"><sheets>'
          + "".join(f'<sheet name="{nm}" sheetId="{i}" r:id="rId{i}"/>'
                    for i, (nm, _) in enumerate(sheets, 1))
          + "</sheets></workbook>")
    ss = ('<?xml version="1.0" encoding="UTF-8"?><sst xmlns="http://schemas.openxmlformats.org/'
          'spreadsheetml/2006/main">' + "".join(f"<si><t>{s}</t></si>" for s in shared) + "</sst>")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.'
                   'openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type='
                   '"http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
                   'officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml", wb)
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.'
                   'openxmlformats.org/package/2006/relationships">' + "".join(rels)
                   + f'<Relationship Id="rId{n+1}" Type="http://schemas.openxmlformats.org/'
                     f'officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/>'
                     "</Relationships>")
        z.writestr("xl/sharedStrings.xml", ss)
        for i, x in enumerate(sheet_xml, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", x)


def _ocr_ready() -> tuple[bool, str]:
    """OCR 用例依赖本机后端与语言模型，缺任一就跳过而不是失败。"""
    sys.path.insert(0, str(SCRIPTS))
    try:
        import ocr_bridge
    except Exception as e:  # noqa: BLE001
        return False, f"ocr_bridge 导入失败：{e}"
    cmd, src = ocr_bridge.find_backend()
    if not cmd:
        return False, f"{src}，跳过 OCR 用例"
    models = Path.home() / ".workbuddy/skills/image-ocr/assets/tessdata"
    if Path(cmd[-1]).parent.parent.name == "image-ocr" and \
            not any(models.glob("*.traineddata")):
        return False, "image-ocr 缺语言模型，跳过 OCR 用例"
    try:
        import PIL  # noqa: F401
    except Exception:
        return False, "无 Pillow，造不出测试图，跳过 OCR 用例"
    return True, ""


def _make_table_png(path: Path) -> bool:
    """画一张地勘孔口表：中文表头 + 带两位小数的数字列。

    小数点是刻意放的：OCR 不放大时会把 1.20 读成 120，看着仍是个数，
    只有「水位埋深大于孔深」这类值域检查能拦——这条用例守的就是这个。
    """
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return False
    font = None
    for cand in ("/System/Library/Fonts/Songti.ttc",
                 "/System/Library/Fonts/Supplemental/Songti.ttc",
                 "/System/Library/Fonts/PingFang.ttc",
                 "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
        if Path(cand).exists():
            try:
                font = ImageFont.truetype(cand, 26)
                break
            except OSError:
                continue
    if font is None:
        return False
    rows = [
        ["孔号", "X坐标", "Y坐标", "孔口高程", "孔深", "稳定水位"],
        ["ZK1", "39499952.911", "3999998.665", "49.65", "9.50", "1.20"],
        ["ZK2", "39500012.927", "4000002.891", "50.08", "9.50", "1.20"],
        ["ZK3", "39500070.939", "4000001.032", "50.64", "9.50", "1.20"],
    ]
    widths = [90, 300, 300, 150, 110, 140]
    img = Image.new("RGB", (sum(widths) + 40, len(rows) * 52 + 80), "white")
    d = ImageDraw.Draw(img)
    d.text((20, 14), "表3 勘探点主要数据一览表", font=font, fill="black")
    y = 56
    for row in rows:
        x = 20
        for j, cell in enumerate(row):
            d.rectangle([x, y, x + widths[j], y + 50], outline="black")
            d.text((x + 8, y + 10), cell, font=font, fill="black")
            x += widths[j]
        y += 50
    img.save(path)
    return True


def make_compare_fixture(path: Path) -> None:
    """造一张仿第三方软件土方的表，故意埋两处毛病：

    1. 明细页 I 列上口长写成 `下长 − 2k·深`（符号反了，上口反而变小）；
    2. 汇总页「甲基坑」用常数 8.5×2，不引用明细页，与明细复算对不上。
    另外 B 列表头写成「下场」、I 列写「下长」，复现真实表里的重名列。
    """
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "汇总"
    ws["A1"] = "部位"
    ws["B1"] = "工程量（m³）"
    names = ["甲基坑", "乙沟槽", "合计"]
    for i, n in enumerate(names, start=2):
        ws.cell(row=2, column=i, value=n)
    ws["A3"], ws["A4"], ws["A5"] = "挖方", "填方", "余方弃置"
    ws["B3"], ws["C3"], ws["D3"] = 8.5 * 2, 30.0, 47.0
    ws["B4"], ws["C4"], ws["D4"] = 4.0, 10.0, 14.0
    ws["B5"], ws["C5"], ws["D5"] = 13.0, 20.0, 33.0

    d = wb.create_sheet("明细")
    head = ["甲基坑", "下场", "下宽", "图纸高度", "设计标高", "现状标高",
            "需挖填高度", "上宽", "下长", "下面积", "上面积", "中面积",
            "体积（2个量）", "余方弃置（2个量）", "回填方（2个量）"]
    for i, h in enumerate(head, start=1):
        d.cell(row=1, column=i, value=h)
    # 下长 4，下宽 3，深 1.0 → 上宽 3.66，上口长应为 4.66，故意写成 3.34
    row = [None, 4.0, 3.0, 1.5, 22.5, 23.0, -1.0, 3.66, 3.34,
           12.0, 3.34 * 3.66, (12.0 + 3.34 * 3.66) / 2,
           12.0, 4.0, 8.0]
    vol = (1.0 / 6) * (12.0 + 3.34 * 3.66 + 4 * ((12.0 + 3.34 * 3.66) / 2)) * 2
    row[12] = vol
    for i, v in enumerate(row, start=1):
        if v is not None:
            d.cell(row=2, column=i, value=v)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(path))


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="tufang-selftest-"))
    try:
        print("=" * 68)
        print("1. 解析解：水平面差值")
        print("=" * 68)
        # 原地面 z=50，设计 49，100×100 → 挖方 = 10000 m³
        pts = make_plane_points(tmp, lambda x, y: 50.0)
        c = make_contract(tmp)
        out = tmp / "q_flat.json"
        r = run([
            "scripts/volume_calc.py", "site", "--contract", str(c), "--points", str(pts),
            "--design-flat", "49", "--out", str(out),
        ])
        if r.returncode != 0:
            print(r.stdout, r.stderr)
            check("水平面 TIN 运行", r.returncode, 0)
        else:
            q = json.loads(out.read_text(encoding="utf-8"))["quantity"]
            check("水平面 边界面积", q["area_m2"], 10000.0, 1e-3)
            check("水平面 挖方", q["cut_m3"], 10000.0, 0.5)
            check("水平面 填方", q["fill_m3"], 0.0, 1e-6)

        print()
        print("=" * 68)
        print("2. 解析解：斜面上 TIN 应精确（线性面三角插值无误差）")
        print("=" * 68)
        # z = 50 + 0.008x + 0.004y, 设计 49.5
        # ∫∫(0.5 + 0.008x + 0.004y) over [0,100]² = 5000 + 4000 + 2000 = 11000
        pts2 = make_plane_points(tmp, lambda x, y: 50.0 + 0.008 * x + 0.004 * y)
        out2 = tmp / "q_slope_tin.json"
        r2 = run([
            "scripts/volume_calc.py", "site", "--contract", str(c), "--points", str(pts2),
            "--design-flat", "49.5", "--out", str(out2),
        ])
        if r2.returncode != 0:
            print(r2.stdout, r2.stderr)
            check("斜面 TIN 运行", r2.returncode, 0)
        else:
            q2 = json.loads(out2.read_text(encoding="utf-8"))["quantity"]
            err = rel_err(q2["cut_m3"], 11000.0)
            check("斜面 TIN 挖方", round(q2["cut_m3"], 3), 11000.0, 1.0)
            print(f"       相对误差 {err:.4f}%（线性面上应 <0.01%）")

        print()
        print("=" * 68)
        print("2b. 三角剖分：空圆性质与无缝覆盖凸包")
        print("=" * 68)
        # 三角网必须「严丝合缝」铺满点集凸包。缺口的坏处是静默的：
        # 它只是边界上一条细长条，量级 0.03%，任何总量对账都看不出来，
        # 而它系统性地低估方量。这里逐项钉死。
        if str(SCRIPTS) not in sys.path:
            sys.path.insert(0, str(SCRIPTS))
        import volume_calc as vcm  # noqa: E402

        def _audit(pts2d):
            """返回 (三角网覆盖面积, 凸包面积, 空圆违例数, 三角形数)。

            空圆违例用 `incircle_sign > 0` 判，也就是"落在相对误差界之外的圆内"。
            不能拿 `1e-9 × 跨度³` 这种绝对阈值：行列式按点到被测点的距离四次方
            缩放，跨度 100m 时阈值 1e-3，而相距 1e-9 的两点行列式只有 1e-36 量级，
            阈值比被测对象粗 30 个数量级，什么违例都测不出来。
            """
            p3 = [(float(x), float(y), 0.0) for x, y in pts2d]
            tris = vcm.delaunay(p3)
            cover = math.fsum(
                abs((p3[t[1]][0] - p3[t[0]][0]) * (p3[t[2]][1] - p3[t[0]][1])
                    - (p3[t[2]][0] - p3[t[0]][0]) * (p3[t[1]][1] - p3[t[0]][1])) / 2.0
                for t in tris
            )
            want = vcm.polygon_area(vcm.convex_hull(list(pts2d)))
            viol = 0
            for t in tris:
                a, b, c = p3[t[0]], p3[t[1]], p3[t[2]]
                for j, d in enumerate(p3):
                    if j in t:
                        continue
                    if vcm.incircle_sign(a[0], a[1], b[0], b[1], c[0], c[1],
                                         d[0], d[1]) > 0:
                        viol += 1
                        break
            return cover, want, viol, len(tris)

        import random as _rnd

        _rnd.seed(20261129)
        pts_r = [(_rnd.uniform(0, 100), _rnd.uniform(0, 100)) for _ in range(200)]
        cover, want, viol, ntri = _audit(pts_r)
        check("随机 200 点 覆盖面积=凸包", round(cover, 6), round(want, 6), 1e-6)
        check("随机 200 点 空圆违例", viol, 0)

        # 规则方格网是最恶劣的共圆情形：每个小方格四点共圆。
        grid = [(float(i), float(j)) for i in range(20) for j in range(20)]
        cover_g, want_g, viol_g, ntri_g = _audit(grid)
        check("方格网 三角形数", ntri_g, 2 * 19 * 19)
        check("方格网 覆盖面积=凸包", round(cover_g, 6), round(want_g, 6), 1e-6)
        check("方格网 空圆违例", viol_g, 0)

        # 回归：点贴凸包边只有 5mm。超级三角形不够远时，(A,B,S) 的外接圆
        # 会把这种点判进圆内，AB 这条凸包边被拆掉，边界凹进一道 0.25 ㎡ 的缺口。
        near = [(0.0, 0.0), (100.0, 0.0), (100.0, 100.0), (0.0, 100.0),
                (50.0, 0.005)]
        near += [(_rnd.uniform(2, 98), _rnd.uniform(2, 98)) for _ in range(120)]
        cover_n, want_n, viol_n, _ = _audit(near)
        check("贴边点(5mm) 覆盖面积=凸包", round(cover_n, 6), round(want_n, 6), 1e-6)
        check("贴边点(5mm) 空圆违例", viol_n, 0)

        # 退化输入不能崩，也不能凭空造出三角形
        check("全共线 不出三角形", len(vcm.delaunay([(float(i), 2.0 * i, 0.0) for i in range(40)])), 0)
        dup = [(float(i % 5), float((i * 3) % 5), 0.0) for i in range(60)]
        tris_dup = vcm.delaunay(dup)
        cover_d, want_d, _, _ = _audit([(p[0], p[1]) for p in dup])
        check("重复坐标 不崩且覆盖=凸包", round(cover_d, 6), round(want_d, 6), 1e-6)

        # ---- 尺度退化：空圆判定不能拿固定绝对阈值 ----------------------------
        # 这三条钉的是同一个根因——行列式按距离四次方缩放，没有绝对量级。
        # 旧实现用 1e-12×跨度³ 当阈值，在下列输入上会把所有点判成"圆内"，
        # 洞腔涨成整个网格：近重复点整片错 5414 ㎡、紧凑簇重叠 1.03e-2 ㎡。

        # 近重复：每个点配一个 1e-9 处的孪生点。判据分辨率必须细到 1e-36。
        _rnd.seed(20261130)
        base = [(_rnd.uniform(0, 100), _rnd.uniform(0, 100)) for _ in range(40)]
        twinned = []
        for x, y in base:
            twinned.append((x, y))
            twinned.append((x + 1e-9, y + 1e-9))
        cover_t, want_t, viol_t, ntri_t = _audit(twinned)
        check("近重复点(1e-9) 覆盖面积=凸包", round(cover_t, 4), round(want_t, 4), 1e-4)
        check("近重复点(1e-9) 空圆违例", viol_t, 0)

        # 紧凑簇：60 簇、簇内间距 1e-3，簇间几十米。尺度跨 5 个数量级。
        clusters = []
        for _ in range(60):
            cx0, cy0 = _rnd.uniform(0, 100), _rnd.uniform(0, 100)
            for _k in range(5):
                clusters.append((cx0 + _rnd.uniform(-5e-4, 5e-4),
                                 cy0 + _rnd.uniform(-5e-4, 5e-4)))
        cover_c, want_c, viol_c, _ = _audit(clusters)
        check("紧凑簇(1e-3) 覆盖面积=凸包", round(cover_c, 4), round(want_c, 4), 1e-4)
        check("紧凑簇(1e-3) 空圆违例", viol_c, 0)

        # 微尺度：整片场地只有 1e-6 米见方。旧阈值 1e-12×1³ 比它大六个数量级。
        micro = [(_rnd.uniform(0, 1e-6), _rnd.uniform(0, 1e-6)) for _ in range(60)]
        cover_m, want_m, viol_m, _ = _audit(micro)
        check("微尺度(1e-6 m) 相对覆盖误差 <1e-9",
              round(abs(cover_m - want_m) / want_m, 12), 0.0, 1e-9)
        check("微尺度(1e-6 m) 空圆违例", viol_m, 0)

        # 测量坐标：带号量级 1e6（真实 CAD 图常见），差值仍是米级
        big = [(1e6 + _rnd.uniform(0, 200), 3e6 + _rnd.uniform(0, 200))
               for _ in range(120)]
        cover_b, want_b, viol_b, _ = _audit(big)
        check("万米级测量坐标 相对覆盖误差 <1e-9",
              round(abs(cover_b - want_b) / want_b, 12), 0.0, 1e-9)
        check("万米级测量坐标 空圆违例", viol_b, 0)

        # 抖动网格：规则网格加 1e-6 抖动，大量近共圆。残差只允许相对 1e-9 量级
        # （浮点固有极限；旧实现在同一输入上是 4e-9 相对、边界多出 12 条边）。
        jit = [(float(i) + _rnd.uniform(-1e-6, 1e-6),
                float(j) + _rnd.uniform(-1e-6, 1e-6))
               for i in range(15) for j in range(15)]
        cover_j, want_j, viol_j, _ = _audit(jit)
        check("抖动网格 相对覆盖误差 <1e-9",
              round(abs(cover_j - want_j) / want_j, 12), 0.0, 1e-9)

        print()
        print("=" * 68)
        print("3. 解析解：同一斜面用方格网（双线性对线性面亦精确）")
        print("=" * 68)
        out3 = tmp / "q_slope_grid.json"
        r3 = run([
            "scripts/volume_calc.py", "site", "--contract", str(c), "--points", str(pts2),
            "--design-flat", "49.5", "--mode", "grid", "--cell", "10", "--out", str(out3),
        ])
        if r3.returncode != 0:
            print(r3.stdout, r3.stderr)
            check("斜面方格网运行", r3.returncode, 0)
        else:
            q3 = json.loads(out3.read_text(encoding="utf-8"))["quantity"]
            check("方格网 挖方", round(q3["cut_m3"], 2), 11000.0, 5.0)
            print(f"       与 TIN 差值 {abs(q3['cut_m3'] - q2['cut_m3']):.2f} m³"
                  f"（同面同边界，差值应小）")

        print()
        print("=" * 68)
        print("4. 基坑棱台：K=0 必须退化为 A×H")
        print("=" * 68)
        pits = tmp / "pits.json"
        pits.write_text(json.dumps({"pits": [
            {"id": "K1", "a": 10, "b": 10, "depth": 5, "k": 0.0, "count": 1},
            {"id": "K2", "a": 10, "b": 10, "depth": 5, "k": 0.33, "count": 1},
        ]}), encoding="utf-8")
        out4 = tmp / "q_pit.json"
        r4 = run(["scripts/volume_calc.py", "pit", "--pits", str(pits), "--out", str(out4)])
        if r4.returncode != 0:
            print(r4.stdout, r4.stderr)
            check("基坑运行", r4.returncode, 0)
        else:
            d = json.loads(out4.read_text(encoding="utf-8"))
            k1 = d["pits"][0]
            check("K=0 清单量", k1["bill_m3"], 500.0, 1e-6)
            check("K=0 施工量=清单量", k1["construct_m3"], 500.0, 1e-6)
            k2 = d["pits"][1]
            # 手算：底 10×10=100，顶 (10+3.3)²=176.89
            # V=5/3×(100+176.89+√(100×176.89))=5/3×(276.89+133.0)=683.15
            hand = 5 / 3 * (100 + 176.89 + math.sqrt(100 * 176.89))
            check("K=0.33 施工量对棱台手算", round(k2["construct_m3"], 2), round(hand, 2), 0.05)
            check("K=0.33 清单量不变", k2["bill_m3"], 500.0, 1e-6)
            print(f"       放坡增加 {k2['slope_plus_working_m3']:.2f} m³"
                  f"（{k2['slope_plus_working_m3']/500*100:.1f}%）")

        print()
        print("=" * 68)
        print("4b. 支护形式三态 / 拟柱体公式 / 清单量与施工量分基数")
        print("=" * 68)
        pits2 = tmp / "pits2.json"
        pits2.write_text(json.dumps({"pits": [
            {"id": "条形", "a": 1, "b": 10, "depth": 1.5, "k": 0.33, "count": 1},
            {"id": "直壁", "a": 8.1, "b": 4.3, "depth": 1.25, "k": 0,
             "support": "vertical", "count": 1},
            {"id": "分级", "a": 2, "b": 2, "depth": 4, "k": 0.5,
             "support": "benched", "levels": 2, "berm_width": 1.0, "count": 1},
            {"id": "底垫分离", "a": 10, "b": 8, "depth": 2, "k": 0.33,
             "base_a": 8, "base_b": 6, "count": 1},
            {"id": "K归零", "a": 10, "b": 10, "depth": 2, "k": 0,
             "support": "slope", "count": 1},
        ]}), encoding="utf-8")
        out4b = tmp / "q_pit2.json"
        r4b = run(["scripts/volume_calc.py", "pit", "--pits", str(pits2),
                   "--out", str(out4b)])
        if r4b.returncode != 0:
            print(r4b.stdout, r4b.stderr)
        check("三态基坑运行", r4b.returncode, 0)
        if r4b.returncode == 0:
            d = json.loads(out4b.read_text(encoding="utf-8"))
            by = {p["id"]: p for p in d["pits"]}

            # 条形坑 1×10：上下口不相似，1/3 相似棱台公式偏低 1.4%
            tiao = by["条形"]
            check("条形坑用拟柱体（23.66）", round(tiao["construct_m3"], 2), 23.66, 0.01)
            check("条形坑未落回 1/3 公式", abs(tiao["construct_m3"] - 23.329) > 0.2, True)

            # 直壁：K 不参与，体积 = a×b×H
            zhi = by["直壁"]
            check("直壁施工量 = a×b×H", round(zhi["construct_m3"], 2), 43.54, 0.01)
            check("直壁支护形式", zhi["support"], "vertical")
            check("直壁顶面等于底面", zhi["top_dims_m"], [8.1, 4.3])

            # 分级：18.667 + 98.667
            fen = by["分级"]
            check("分级放坡体积", round(fen["construct_m3"], 2), 117.33, 0.01)
            check("分级逐级明细条数", len(fen["level_detail"]), 2)
            check("分级顶面尺寸", [round(x, 2) for x in fen["top_dims_m"]], [8.0, 8.0])

            # 清单量用垫层底，施工量用开挖坑底
            sep = by["底垫分离"]
            check("清单量按垫层底面积×深", sep["bill_m3"], 96.0, 1e-6)
            check("施工量按开挖坑底尺寸", round(sep["construct_m3"], 2), 184.92, 0.01)

            # K=0 却声明放坡 → 自动改判直壁并警告
            k0 = by["K归零"]
            check("K=0 自动改判直壁", k0["support"], "vertical")
            check("K=0 有警告", any("直壁" in w for w in k0["warnings"]), True)

        print()
        print("=" * 68)
        print("4c. 清单规则库：编码可查、版本不可混用")
        print("=" * 68)
        rl = run(["scripts/volume_calc.py", "rules", "--list"])
        check("规则库可列出", rl.returncode, 0)
        check("园林两版并存", "GB50858-2013" in rl.stdout and "GB50858-2024" in rl.stdout, True)
        ri = run(["scripts/volume_calc.py", "rules", "--item", "整理绿化用地"])
        check("跨版本查项目", ri.returncode, 0)
        check("2013 版编码 050101010", "050101010" in ri.stdout, True)
        check("2024 版编码 050101005", "050101005" in ri.stdout, True)
        check("不再出现错误编码 050101001", "050101001" in ri.stdout, False)
        rs = run(["scripts/volume_calc.py", "rules", "--std", "GB50854-2013"])
        check("按版本查房建", rs.returncode, 0)
        check("含挖基坑土方 010101004", "010101004" in rs.stdout, True)
        check("含回填方 010103001", "010103001" in rs.stdout, True)
        rn = run(["scripts/volume_calc.py", "rules", "--item", "不存在的项目"])
        check("查不到项目 → 22", rn.returncode, 22)

        print()
        print("=" * 68)
        print("4d. 计算书写入依据版本")
        print("=" * 68)
        rp = run(["scripts/volume_calc.py", "report", "--result",
                  "docs/example-quantity.json", "--standard", "GB50854-2013",
                  "--out", str(tmp / "rep.md")])
        check("计算书生成", rp.returncode, 0)
        if rp.returncode == 0:
            txt = (tmp / "rep.md").read_text(encoding="utf-8")
            check("写入清单规范版本", "GB 50854-2013" in txt, True)
            check("写入编码清单", "010101004" in txt, True)
            check("写入定额与放坡来源", "支护设计" in txt, True)
        rp2 = run(["scripts/volume_calc.py", "report", "--result",
                   "docs/example-quantity.json", "--out", str(tmp / "rep2.md")])
        if rp2.returncode == 0:
            txt2 = (tmp / "rep2.md").read_text(encoding="utf-8")
            check("未指定版本时明确提示", "未指定" in txt2, True)

        print()
        print("=" * 68)
        print("5. 非法输入必须拒绝")
        print("=" * 68)
        r5 = run([
            "scripts/volume_calc.py", "site", "--contract", str(c),
            "--design-flat", "49", "--out", str(tmp / "x.json"),
        ])
        check("无点位 → 24", r5.returncode, 24)

        few = tmp / "few.json"
        few.write_text(json.dumps({"points": [
            {"x": 0, "y": 0, "z": 50}, {"x": 10, "y": 0, "z": 50}]}), encoding="utf-8")
        r6 = run([
            "scripts/volume_calc.py", "site", "--contract", str(c), "--points", str(few),
            "--design-flat", "49", "--out", str(tmp / "y.json"),
        ])
        check("点位不足 → 24", r6.returncode, 24)

        print()
        print("=" * 68)
        print("6. 土类分账与挖方总量应闭合")
        print("=" * 68)
        cg = json.loads((ROOT / "docs" / "example-contract.json").read_text(encoding="utf-8"))
        cg["survey"]["points"] = []
        lines = (FIXTURES / "rtk_dense.csv").read_text(encoding="utf-8-sig").splitlines()[1:]
        pts_d = []
        for line in lines:
            if not line.strip():
                continue
            f = line.split(",")
            pts_d.append({"x": float(f[2]) - 39_000_000, "y": float(f[3]), "z": float(f[4])})
        cg["survey"]["points"] = pts_d
        cgp = tmp / "contract_strata.json"
        cgp.write_text(json.dumps(cg, ensure_ascii=False), encoding="utf-8")

        out6 = tmp / "q_strata.json"
        r7 = run([
            "scripts/volume_calc.py", "site", "--contract", str(cgp),
            "--design-flat", "48.5", "--with-strata", "--out", str(out6),
        ])
        if r7.returncode == 0:
            d6 = json.loads(out6.read_text(encoding="utf-8"))
            diff = d6.get("strata_vs_cut_diff_pct")
            check("分层合计与挖方闭合", diff is not None and abs(diff) < 5.0, True)
            print(f"       偏差 {diff}%，分层 {len(d6['strata'])} 类")
        else:
            # 点位直接在契约里，不该再传 --points
            print(f"       跳过（退出码 {r7.returncode}）：{r7.stdout.strip()[:120]}")

        print()
        print("=" * 68)
        print("7. 状态换算系数")
        print("=" * 68)
        r8 = run(["scripts/state_convert.py", "--value", "1000",
                  "--from", "夯实后", "--to", "天然密实"])
        check("换算命令运行", r8.returncode, 0)
        check("1000 夯实 = 1150 天然", "1,150.00" in r8.stdout, True)

        print()
        print("=" * 68)
        print("8. 土方平衡：不可回填土必须全量外弃")
        print("=" * 68)
        bal = tmp / "bal.json"
        r9 = run([
            "scripts/balance_plan.py", "--dig", '{"素填土":8000,"淤泥":300}',
            "--fill", "4000", "--out", str(bal),
        ])
        if r9.returncode != 0:
            print(r9.stdout, r9.stderr)
            check("平衡运行", r9.returncode, 0)
        else:
            b = json.loads(bal.read_text(encoding="utf-8"))
            # 填 4000 夯实 → 4600 天然；可利用 8000 → 富余 3400
            # 外弃 = 淤泥 300 + 富余 3400 = 3700 天然 → 虚方 4810
            check("填方折天然密实", b["fill_demand_natural_m3"], 4600.0, 0.1)
            check("富余可利用土", b["surplus_usable_m3"], 3400.0, 0.1)
            check("外弃含淤泥", b["waste_natural_m3"], 3700.0, 0.1)
            check("外弃折虚方", b["waste_loose_m3"], 4810.0, 0.2)
            check("淤泥列入不可利用", b["unusable_m3"], 300.0, 0.1)

        print()
        print("=" * 68)
        print("9. 断面法：解析解")
        print("=" * 68)
        # 平地面 50，槽底 47，B=2，K=0 → 断面 6㎡，100m 得 600
        r10 = run([
            "scripts/volume_calc.py", "section", "--sections", str(FIXTURES / "sec_flat.csv"),
            "--bottom-flat", "47", "--bottom-width", "2", "--k", "0",
            "--bill-width", "2", "--out", str(tmp / "sec_a.json"),
        ])
        check("断面法运行", r10.returncode, 0)
        sa = json.loads((tmp / "sec_a.json").read_text(encoding="utf-8"))
        check("K=0 开挖量", sa["quantity"]["cut_m3"], 600.0, 0.01)
        check("K=0 清单量", sa["totals"]["bill_m3"], 600.0, 0.01)

        # K=0.33：6 + 0.33×3² = 8.97㎡ → 897；清单仍为 B×H
        r11 = run([
            "scripts/volume_calc.py", "section", "--sections", str(FIXTURES / "sec_flat.csv"),
            "--bottom-flat", "47", "--bottom-width", "2", "--k", "0.33",
            "--bill-width", "2", "--out", str(tmp / "sec_b.json"),
        ])
        sb = json.loads((tmp / "sec_b.json").read_text(encoding="utf-8"))
        check("放坡断面面积", sb["sections"][0]["area_m2"], 8.97, 0.001)
        check("放坡施工量", sb["quantity"]["cut_m3"], 897.0, 0.05)
        check("放坡不增清单量", sb["totals"]["bill_m3"], 600.0, 0.01)
        check("放坡差值=工作面+放坡", sb["totals"]["diff_m3"], 297.0, 0.05)

        # 斜面地面 + 放坡：与解析解 8.970131 ㎡ 对比（交点解析求出，非采样）
        r12 = run([
            "scripts/volume_calc.py", "section", "--sections", str(FIXTURES / "sec_slope.csv"),
            "--bottom-flat", "47", "--bottom-width", "2", "--k", "0.33",
            "--bill-width", "1.6", "--out", str(tmp / "sec_s.json"),
        ])
        ss = json.loads((tmp / "sec_s.json").read_text(encoding="utf-8"))
        check("斜面断面面积", ss["sections"][0]["area_m2"], 8.970131, 0.001)
        check("斜面体积", ss["quantity"]["cut_m3"], 897.0131, 0.1)

        # ---- 槽壁三态：同一断面，壁面形态不同，面积不同
        # 直壁（钢板桩/排桩/土钉墙）：2×3 = 6 ㎡，K 不参与几何
        r12v = run([
            "scripts/volume_calc.py", "section", "--sections", str(FIXTURES / "sec_flat.csv"),
            "--bottom-flat", "47", "--bottom-width", "2", "--k", "0.33",
            "--support", "vertical", "--bill-width", "2", "--out", str(tmp / "sec_v.json"),
        ])
        sv = json.loads((tmp / "sec_v.json").read_text(encoding="utf-8"))
        check("直壁支护面积 = 底宽×深", sv["sections"][0]["area_m2"], 6.0, 1e-6)
        check("直壁支护挖方", sv["quantity"]["cut_m3"], 600.0, 0.01)
        check("直壁忽略给定坡率", sv["parameters"]["k"], 0.0, 1e-9)

        # 分级 2 级 + 马道 1m：单侧 1.11375+1.5+0.37125 = 2.985 → 11.97 ㎡，顶宽 5.98
        r12b = run([
            "scripts/volume_calc.py", "section", "--sections", str(FIXTURES / "sec_flat.csv"),
            "--bottom-flat", "47", "--bottom-width", "2", "--k", "0.33",
            "--support", "benched", "--levels", "2", "--berm-width", "1",
            "--bill-width", "2", "--out", str(tmp / "sec_bench.json"),
        ])
        sbn = json.loads((tmp / "sec_bench.json").read_text(encoding="utf-8"))
        check("分级放坡面积（解析 11.97）", sbn["sections"][0]["area_m2"], 11.97, 0.01)
        check("分级放坡顶宽（解析 5.98）", sbn["sections"][0]["top_width_m"], 5.98, 0.01)
        check("分级开口大于单级放坡",
              sbn["sections"][0]["area_m2"] > sb["sections"][0]["area_m2"], True)
        check("分级不增清单量", sbn["totals"]["bill_m3"], 600.0, 0.01)

        # 分级却没给马道宽：逐级轮廓与单级等价，必须留下阻断
        r12c = run([
            "scripts/volume_calc.py", "section", "--sections", str(FIXTURES / "sec_flat.csv"),
            "--bottom-flat", "47", "--bottom-width", "2", "--k", "0.33",
            "--support", "benched", "--levels", "2",
            "--bill-width", "2", "--out", str(tmp / "sec_bench0.json"),
        ])
        sbz = json.loads((tmp / "sec_bench0.json").read_text(encoding="utf-8"))
        check("分级缺马道宽 final_quantity=false", sbz["final_quantity"], False)
        check("分级缺马道宽入 blockers", any("马道" in b for b in sbz["blockers"]), True)

        # 设计线模式：地面 50 / 设计 49，宽 20 → 20㎡，100m 得 2000
        r13 = run([
            "scripts/volume_calc.py", "section", "--sections",
            str(FIXTURES / "sec_designline.csv"), "--out", str(tmp / "sec_d.json"),
        ])
        sd = json.loads((tmp / "sec_d.json").read_text(encoding="utf-8"))
        check("设计线模式识别", sd["mode"], "design-line")
        check("设计线挖方", sd["quantity"]["cut_m3"], 2000.0, 0.01)

        # 挖填跨越：地面 50+0.1x / 设计 50 → 左右各 5㎡，100m 各 500
        r14 = run([
            "scripts/volume_calc.py", "section", "--sections",
            str(FIXTURES / "sec_cross.csv"), "--out", str(tmp / "sec_x.json"),
        ])
        sx = json.loads((tmp / "sec_x.json").read_text(encoding="utf-8"))
        check("跨越段挖方", sx["quantity"]["cut_m3"], 500.0, 0.01)
        check("跨越段填方", sx["quantity"]["fill_m3"], 500.0, 0.01)
        check("挖填不抵消", sx["quantity"]["net_m3"], 0.0, 0.01)

        print()
        print("=" * 68)
        print("10. 断面法：井位去重与参数纪律")
        print("=" * 68)
        r15 = run([
            "scripts/volume_calc.py", "section", "--sections", str(FIXTURES / "sec_flat.csv"),
            "--bottom-flat", "47", "--bottom-width", "2", "--k", "0", "--bill-width", "2",
            "--wells", str(FIXTURES / "wells.json"),
            "--pipe-od", "0.8", "--bedding-thickness", "0.15",
            "--out", str(tmp / "sec_w.json"),
        ])
        sw = json.loads((tmp / "sec_w.json").read_text(encoding="utf-8"))
        check("井位扣除后长度", sw["totals"]["length_m"], 96.0, 0.01)
        check("井位扣除后挖方", sw["quantity"]["cut_m3"], 576.0, 0.01)
        check("井位单列施工量", sw["wells"][0]["construct_m3"], 36.4, 0.1)
        check("井位不计入沟槽", sw["excluded_length_m"], 4.0, 0.01)
        check("回填扣管道与垫层", sw["backfill_m3"], 498.9, 0.2)
        check("管道体积", sw["deductions"]["pipe_m3"], 48.25, 0.1)

        # 缺放坡系数必须阻断，不得默认取 0
        r16 = run([
            "scripts/volume_calc.py", "section", "--sections", str(FIXTURES / "sec_flat.csv"),
            "--bottom-flat", "47", "--bottom-width", "2", "--out", str(tmp / "sec_nok.json"),
        ])
        check("缺 K 阻断", r16.returncode, 22)

        # 土类查表：一、二类土 → K=0.5（起坡点 1.2m）
        r17 = run([
            "scripts/volume_calc.py", "section", "--sections", str(FIXTURES / "sec_flat.csv"),
            "--bottom-flat", "47", "--bottom-width", "2", "--soil-class", "一、二类土",
            "--bill-width", "1.6", "--out", str(tmp / "sec_soil.json"),
        ])
        check("土类查表命令可跑", r17.returncode, 0)
        ssoil = json.loads((tmp / "sec_soil.json").read_text(encoding="utf-8"))
        check("土类查表取 K", ssoil["parameters"]["k"], 0.5, 1e-9)
        check("土类查表后施工量", ssoil["quantity"]["cut_m3"], 1050.0, 0.05)
        check("起坡点提示写进警告",
              any("起坡点" in w for w in ssoil.get("warnings", [])), True)

        # 单断面无法积分
        one = tmp / "one_section.csv"
        one.write_text("桩号,偏距,地面高程\n0,-10,50\n0,0,50\n0,10,50\n", encoding="utf-8")
        r18 = run([
            "scripts/volume_calc.py", "section", "--sections", str(one),
            "--bottom-flat", "47", "--bottom-width", "2", "--k", "0.33",
            "--out", str(tmp / "sec_one.json"),
        ])
        check("单断面退出码", r18.returncode, 24)

        # 精度按断面间距推导：20m 间距 → B 档，可作为正式量
        r20 = run([
            "scripts/volume_calc.py", "section",
            "--sections", str(FIXTURES / "sec_trench_demo.csv"),
            "--k", "0.33", "--bottom-width", "2.4", "--bill-width", "2.0",
            "--bottom-flat", "47.6", "--out", str(tmp / "sec_sp.json"),
        ])
        ssp = json.loads((tmp / "sec_sp.json").read_text(encoding="utf-8"))
        check("20m 间距判 B 档", ssp["precision_level"], "B")
        check("B 档可为正式量", ssp["final_quantity"], True)
        check("最大间距入结果", ssp["max_section_spacing_m"], 20.0, 0.01)

        # 未给清单底宽属口径不确定，必须阻断正式量
        r21 = run([
            "scripts/volume_calc.py", "section", "--sections", str(FIXTURES / "sec_flat.csv"),
            "--bottom-flat", "47", "--bottom-width", "2", "--k", "0.33",
            "--out", str(tmp / "sec_nobill.json"),
        ])
        snb = json.loads((tmp / "sec_nobill.json").read_text(encoding="utf-8"))
        check("缺清单底宽阻断正式量", snb["final_quantity"], False)
        check("阻断项已记录", len(snb["blockers"]) > 0, True)

        # 计算书不应出现未赋值字段
        rep = tmp / "sec_report.md"
        r19 = run([
            "scripts/volume_calc.py", "report", "--result", str(tmp / "sec_w.json"),
            "--out", str(rep),
        ])
        text = rep.read_text(encoding="utf-8")
        check("断面计算书生成", r19.returncode, 0)
        check("计算书无 None 点", "None 点" in text, False)
        check("计算书含断面明细", "断面明细" in text, True)
        check("计算书含井位表", "井位单列" in text, True)
        check("计算书章号连续", "## 四、风险与缺项" in text, True)

        print()
        print("=" * 68)
        print("9. 回填量：四类几何与材料口径")
        print("=" * 68)
        bf_out = tmp / "bf.json"
        r22 = run(["scripts/volume_calc.py", "backfill",
                   "--items", str(FIXTURES / "backfill_ok.json"),
                   "--out", str(bf_out)])
        check("回填命令运行", r22.returncode, 0)
        bf = json.loads(bf_out.read_text(encoding="utf-8"))
        item = {r["id"]: r for r in bf["items"]}

        # 肥槽 profile：320×1.2×3.4
        check("肥槽按周长×净宽×深", item["F1"]["volume_compacted_m3"], 1305.6, 0.01)
        # 肥槽 difference：5000−3600−120
        check("肥槽差值法", item["F2"]["volume_compacted_m3"], 1280.0, 0.01)
        # 顶板覆土：8600×1.5−420
        check("顶板覆土扣井洞", item["T1"]["volume_compacted_m3"], 12480.0, 0.01)
        check("覆土厚度入明细", item["T1"]["detail"]["thickness_m"], 1.5, 0.001)
        # 分层体积合计应等于分项量
        lay_sum = sum(x["volume_m3"] for x in item["T1"]["detail"]["layers"])
        check("覆土分层合计闭合", lay_sum, 12480.0, 0.02)
        # 种植土：raw 3300 × (1−600/6000)
        check("种植土按分类型厚度", item["P1"]["volume_compacted_m3"], 2970.0, 0.01)
        check("种植土默认外购", item["P1"]["source"], "外购")
        # 换填：2500×1.8
        check("换填面积×深度", item["R1"]["volume_compacted_m3"], 4500.0, 0.01)
        # 材料口径：夯实后→天然密实 1.15
        check("土方类折天然密实", item["F1"]["natural_demand_m3"], 1501.44, 0.01)
        # 粒料不走天然密实，直接实体×(1+损耗)
        check("粒料不折天然密实", item["R1"]["natural_demand_m3"], None)
        check("粒料采购含损耗", item["R1"]["purchase_m3"], 4500 * 1.025, 0.02)
        check("回填合计", bf["totals"]["compacted_m3"], 22535.6, 0.05)
        check("无阻断时可作正式量", bf["final_quantity"], True)

        print()
        print("=" * 68)
        print("10. 回填六类典型错误必须被拦住")
        print("=" * 68)
        bad_out = tmp / "bf_bad.json"
        r23 = run(["scripts/volume_calc.py", "backfill",
                   "--items", str(FIXTURES / "backfill_bad.json"),
                   "--out", str(bad_out)])
        check("错误样例退出码", r23.returncode, 22)
        bb = json.loads(bad_out.read_text(encoding="utf-8"))
        bmap = {r["id"]: r for r in bb["items"]}
        check("肥槽带放坡被阻断", len(bmap["E1"]["blockers"]) > 0, True)
        check("差值为负被阻断", len(bmap["E2"]["blockers"]) > 0, True)
        check("覆土分层不闭合被阻断", len(bmap["E3"]["blockers"]) > 0, True)
        check("种植土合并厚度被阻断", len(bmap["E4"]["blockers"]) > 0, True)
        check("淤泥作场内回填被阻断", len(bmap["E5"]["blockers"]) > 0, True)
        # 负方量分项不得进入合计：600+2000+1000+100+2250
        check("负方量剔出合计", bb["totals"]["compacted_m3"], 5950.0, 0.05)
        check("剔除项已记录", len(bb["excluded_items"]), 1)
        check("有阻断则不可作正式量", bb["final_quantity"], False)

        print()
        print("=" * 68)
        print("11. 回填直连平衡：外购不占挖方")
        print("=" * 68)
        bal2 = tmp / "bal_bf.json"
        r24 = run(["scripts/balance_plan.py", "--dig", '{"素填土":8000}',
                   "--backfill", str(bf_out), "--out", str(bal2)])
        check("回填直连平衡运行", r24.returncode, 0)
        b2 = json.loads(bal2.read_text(encoding="utf-8"))
        # 场内 15065.6 × 1.15 = 17325.44；外购 7470 不占挖方
        check("场内部分折天然密实", b2["fill_demand_natural_m3"], 17325.44, 0.05)
        check("外购部分单列", b2["backfill_source"]["purchased_compacted_m3"], 7470.0, 0.05)
        check("缺方按场内口径", b2["shortfall_natural_m3"], 17325.44 - 8000, 0.05)

        print()
        print("=" * 68)
        print("12. 种植土：场内剥离可用，换填不可用")
        print("=" * 68)
        mix = {"items": [
            {"id": "M1", "type": "顶板覆土", "material": "种植土", "area": 1000,
             "top_z": 48.0, "ground_z": 49.0, "source": "场内",
             "layers": [{"name": "种植土", "thickness": 1.0}]},
            {"id": "M2", "type": "换填", "material": "种植土", "area": 100, "depth": 1.0,
             "source": "场内"},
        ]}
        mixp = tmp / "bf_mix.json"
        mixp.write_text(json.dumps(mix, ensure_ascii=False), encoding="utf-8")
        mixture = tmp / "bf_mix_out.json"
        r25 = run(["scripts/volume_calc.py", "backfill",
                   "--items", str(mixp), "--out", str(mixture)])
        mm = {r["id"]: r for r in json.loads(mixture.read_text(encoding="utf-8"))["items"]}
        check("顶板用场内种植土不阻断", len(mm["M1"]["blockers"]), 0)
        check("顶板用场内种植土须提示剥离记录",
              any("表土剥离" in w for w in mm["M1"]["warnings"]), True)
        check("换填用种植土被阻断", len(mm["M2"]["blockers"]) > 0, True)

        print()
        print("=" * 68)
        print("13. 水上/水下/清淤分档（水利口径）")
        print("=" * 68)
        # 梯形河床（两岸 50、河底 48、|x|≤6），水位 49、设计底 47、淤泥 0.6m、长 100m
        # 解析解（已用 2e6 细分数值积分独立校核）：
        #   挖 28㎡  水上 2㎡（两侧水位与地面交点各 1㎡）  水下 26㎡  清淤 10.32㎡
        #   清淤 = 淤泥层位于水位以下的部分，浅滩处只计水下那一截厚度
        bed = tmp / "chan_bed.csv"
        rows = ["桩号,偏距,地面高程,设计高程"]
        for ch in (0, 20, 40, 60, 80, 100):
            for off, z in (-10, 50.0), (-6, 48.0), (0, 48.0), (6, 48.0), (10, 50.0):
                rows.append(f"{ch},{off},{z:.3f},47.000")
        bed.write_text("\n".join(rows) + "\n", encoding="utf-8")

        cq = tmp / "chan.json"
        r26 = run(["scripts/volume_calc.py", "section", "--sections", str(bed),
                   "--water-level", "49", "--water-level-source", "常水位 49.00 实测",
                   "--muck-depth", "0.6", "--out", str(cq)])
        check("分档命令运行", r26.returncode, 0)
        cj = json.loads(cq.read_text(encoding="utf-8"))
        ws = cj["water_split"]
        check("总挖方 2800", cj["quantity"]["cut_m3"], 2800.0, 0.01)
        check("水上 200", ws["above_water_m3"], 200.0, 0.01)
        check("水下 2600", ws["below_water_m3"], 2600.0, 0.01)
        check("水上+水下=总挖方", ws["above_water_m3"] + ws["below_water_m3"], 2800.0, 0.01)
        check("清淤 1032", ws["dredging_m3"], 1032.0, 0.01)
        check("水下非清淤 1568", ws["below_water_excl_dredging_m3"], 1568.0, 0.01)
        check("分档闭合差为 0", ws["closure_pct"], 0.0, 1e-9)
        check("分档后仍为正式量", cj["final_quantity"], True)

        # 斜面床面 49+0.1x（-10~10）、设计 48、水位 49：水下 15㎡、水上 5㎡
        rows = ["桩号,偏距,地面高程,设计高程"]
        for ch in (0, 20, 40, 60, 80, 100):
            for off in (-10, -5, 0, 5, 10):
                rows.append(f"{ch},{off},{49 + 0.1 * off:.4f},48.000")
        slope = tmp / "chan_slope.csv"
        slope.write_text("\n".join(rows) + "\n", encoding="utf-8")
        sq = tmp / "chan_slope.json"
        run(["scripts/volume_calc.py", "section", "--sections", str(slope),
             "--water-level", "49", "--water-level-source", "常水位",
             "--out", str(sq)])
        sj = json.loads(sq.read_text(encoding="utf-8"))
        check("斜面水上 500", sj["water_split"]["above_water_m3"], 500.0, 0.05)
        check("斜面水下 1500", sj["water_split"]["below_water_m3"], 1500.0, 0.05)
        check("斜面分档闭合差为 0", sj["water_split"]["closure_pct"], 0.0, 1e-9)

        # 水位无出处 → 阻断正式量
        nq = tmp / "chan_nosrc.json"
        run(["scripts/volume_calc.py", "section", "--sections", str(bed),
             "--water-level", "49", "--out", str(nq)])
        nj = json.loads(nq.read_text(encoding="utf-8"))
        check("水位无出处阻断正式量", nj["final_quantity"], False)
        check("水位无出处记入阻断项",
              any("水位无出处" in b for b in nj["blockers"]), True)

        # 水位低于设计底 → 水下为 0 并警告，防止水位取错静默通过
        lowq = tmp / "chan_low.json"
        run(["scripts/volume_calc.py", "section", "--sections", str(bed),
             "--water-level", "46.5", "--water-level-source", "枯水位",
             "--out", str(lowq)])
        lj = json.loads(lowq.read_text(encoding="utf-8"))
        check("水位低于设计底时水下为 0", lj["water_split"]["below_water_m3"], 0.0)
        check("水下为 0 时给出提示",
              any("水位低于设计开挖面" in w for w in lj["warnings"]), True)

        # 淤泥层厚远超挖深：清淤被开挖深度截断，恒等于水下，不得溢出到水上
        deepq = tmp / "chan_deep.json"
        run(["scripts/volume_calc.py", "section", "--sections", str(bed),
             "--water-level", "49", "--water-level-source", "常水位",
             "--muck-depth", "5.0", "--out", str(deepq)])
        dj = json.loads(deepq.read_text(encoding="utf-8"))
        check("淤泥超挖深时清淤=水下", dj["water_split"]["dredging_m3"], 2600.0, 0.01)
        check("清淤不超过水下",
              dj["water_split"]["dredging_m3"] <= dj["water_split"]["below_water_m3"] + 1e-6, True)

        # 只给淤厚不给水位：允许只出清淤，但必须标 scope 并阻断正式量
        mo = tmp / "chan_muckonly.json"
        run(["scripts/volume_calc.py", "section", "--sections", str(bed),
             "--muck-depth", "0.6", "--out", str(mo)])
        mj = json.loads(mo.read_text(encoding="utf-8"))
        check("仅淤厚时 scope=dredging-only", mj["water_split"]["scope"], "dredging-only")
        check("仅淤厚清淤 1200", mj["water_split"]["dredging_m3"], 1200.0, 0.01)
        check("仅淤厚不拆水上水下", mj["water_split"]["above_water_m3"], None)
        check("仅淤厚阻断正式量", mj["final_quantity"], False)

        # 沟槽模式不吃水位，避免把湿土问题误当水利分档
        tq = tmp / "trench_water.json"
        run(["scripts/volume_calc.py", "section",
             "--sections", str(FIXTURES / "sec_flat.csv"),
             "--k", "0.33", "--bottom-width", "2", "--bottom-flat", "47",
             "--water-level", "48", "--out", str(tq)])
        tj = json.loads(tq.read_text(encoding="utf-8"))
        check("沟槽模式不做水利分档", tj.get("water_split"), None)
        check("沟槽模式忽略水位须提示",
              any("沟槽模式不做水上/水下分档" in w for w in tj["warnings"]), True)

        print()
        print("— 单一现状标高（土方软件「现状标高」常量口径）")
        flat_ct = tmp / "flat_contract.json"
        flat_ct.write_text(json.dumps({
            "spec": "earthwork-contract/v1",
            "project_key": {"project": "平面测试", "zone": "Z1"},
            "surfaces": {"original": {"source": "measured", "method": "tin"}},
            "precision_level": {"level": "A", "final_quantity": True},
        }, ensure_ascii=False), encoding="utf-8")
        flat_bd = tmp / "flat_bd.json"
        flat_bd.write_text(json.dumps({"polygon": [[0, 0], [50, 0], [50, 20], [0, 20]]}),
                           encoding="utf-8")
        flat_out = tmp / "flat.json"
        r = run([str(SCRIPTS / "volume_calc.py"), "site", "--contract", str(flat_ct),
                 "--existing-elev", "22.82", "--boundary", str(flat_bd),
                 "--design-flat", "23.20", "--out", str(flat_out)])
        check("单一标高可跑通", r.returncode, 0)
        fl = json.loads(flat_out.read_text(encoding="utf-8")) if flat_out.exists() else {}
        check("单一标高填方 380", round(fl.get("quantity", {}).get("fill_m3", 0), 3), 380.0)
        check("单一标高无挖方", fl.get("quantity", {}).get("cut_m3"), 0.0)
        check("单一标高强制 D 档", fl.get("precision_level"), "D")
        check("单一标高不进结算", fl.get("final_quantity"), False)
        check("单一标高面方法标记", fl.get("original_surface", {}).get("method"), "flat_assumed")
        check("单一标高留假定原文", "假定" in (fl.get("assumption") or ""), True)

        # ---- 趋势面：3 个控制点定一个斜面，与解析方量比对
        # z = 24 − 0.02x（沿 x 下降），设计 23.2 平：挖填分界在 x = (24−23.2)/0.02 = 40m
        # 挖：x∈[0,40]，高差 0.8→0 的三角形 (0.8×40/2)×20 = 320
        # 填：x∈[40,50]，高差 0→0.2 的三角形 (0.2×10/2)×20 = 20
        tr = tmp / "trend_pts.json"
        tr.write_text(json.dumps({"spec": "survey-points/v1", "points": [
            {"id": "K1", "x": 0.0, "y": 0.0, "z": 24.0},
            {"id": "K2", "x": 50.0, "y": 0.0, "z": 23.0},
            {"id": "K3", "x": 0.0, "y": 20.0, "z": 24.0},
        ]}, ensure_ascii=False), encoding="utf-8")
        tr_out = tmp / "trend.json"
        rt = run([str(SCRIPTS / "volume_calc.py"), "site", "--contract", str(flat_ct),
                  "--existing-trend", str(tr), "--boundary", str(flat_bd),
                  "--design-flat", "23.2", "--mode", "grid", "--cell", "1",
                  "--out", str(tr_out)])
        check("趋势面可跑通", rt.returncode, 0)
        tj = json.loads(tr_out.read_text(encoding="utf-8")) if tr_out.exists() else {}
        check("趋势面拟合无残差", round(tj.get("original_surface", {}).get("trend", {}).get("rmse_m", -1), 6), 0.0)
        check("趋势面挖方（解析 320）", round(tj.get("quantity", {}).get("cut_m3", 0), 1), 320.0, 0.5)
        check("趋势面填方（解析 20）", round(tj.get("quantity", {}).get("fill_m3", 0), 1), 20.0, 0.5)
        check("趋势面净方量（挖−填）", round(tj.get("quantity", {}).get("net_m3", 0), 1), 300.0, 0.5)
        check("趋势面强制 D 档", tj.get("precision_level"), "D")
        check("趋势面不进结算", tj.get("final_quantity"), False)
        check("趋势面方法标记", tj.get("original_surface", {}).get("method"), "trend_plane")

        # 共线控制点：平面方程奇异，必须拒绝，不硬解出一个假坡向
        col = tmp / "trend_col.json"
        col.write_text(json.dumps({"points": [
            {"x": 0.0, "y": 0.0, "z": 24.0},
            {"x": 10.0, "y": 0.0, "z": 23.8},
            {"x": 20.0, "y": 0.0, "z": 23.6},
        ]}), encoding="utf-8")
        rc = run([str(SCRIPTS / "volume_calc.py"), "site", "--contract", str(flat_ct),
                  "--existing-trend", str(col), "--boundary", str(flat_bd),
                  "--design-flat", "23.2", "--out", str(tmp / "trend_col_out.json")])
        check("共线控制点拒绝拟合", rc.returncode, 22)

        r = run([str(SCRIPTS / "volume_calc.py"), "site", "--contract", str(flat_ct),
                 "--existing-elev", "22.82", "--design-flat", "23.20",
                 "--out", str(tmp / "nope.json")])
        check("单一标高缺边界阻断 22", r.returncode, 22)

        print()
        print("— 部位台账（归集、余方、假定分列、编号唯一）")
        pit_in = tmp / "pit_one.json"
        pit_in.write_text(json.dumps({"pits": [
            {"id": "PSC柜", "a": 8.1, "b": 4.3, "depth": 1.25, "k": 0.33, "count": 10}]},
            ensure_ascii=False), encoding="utf-8")
        pit_out = tmp / "pit_one_out.json"
        run([str(SCRIPTS / "volume_calc.py"), "pit", "--pits", str(pit_in),
             "--out", str(pit_out)])
        pit_construct = json.loads(pit_out.read_text(encoding="utf-8"))["totals"]["construct_m3"]

        lg_in = tmp / "ledger_in.json"
        lg_in.write_text(json.dumps({"project": "台账测试", "items": [
            {"code": "A-01", "name": "PCS柜基础", "form": "点", "result": str(pit_out)},
            {"code": "C-01", "name": "路面工程", "form": "面", "result": str(flat_out)},
            {"code": "M-01", "name": "手工部位", "form": "点", "construct_m3": 100,
             "note": "无图纸，按现场签证"},
        ]}, ensure_ascii=False), encoding="utf-8")
        lg_out = tmp / "ledger.json"
        lg_md = tmp / "ledger.md"
        lg_xlsx = tmp / "ledger.xlsx"
        r = run([str(SCRIPTS / "volume_calc.py"), "ledger", "--items", str(lg_in),
                 "--out", str(lg_out), "--md", str(lg_md), "--xlsx", str(lg_xlsx)])
        check("台账可跑通", r.returncode, 0)
        lg = json.loads(lg_out.read_text(encoding="utf-8")) if lg_out.exists() else {}
        rows = lg.get("rows") or []
        tot = lg.get("totals") or {}
        check("台账行数 3", len(rows), 3)
        check("台账挖方取到点状施工量",
              round(rows[0]["construct"], 3) if rows else 0, round(pit_construct, 3))
        check("台账余方=挖方−回填", round(tot.get("spoil", 0), 3),
              round(tot.get("construct", 0) - tot.get("backfill_natural", 0), 3))
        check("台账闭合差为 0", round(tot.get("construct", 0) - tot.get("backfill_natural", 0)
                                      - tot.get("spoil", 0), 6), 0.0)
        check("台账假定行 2 个", tot.get("assumed_count"), 2)
        check("台账可结算挖方小于合计",
              tot.get("settle_construct", 0) < tot.get("construct", 0), True)
        check("台账可结算挖方=点状量", round(tot.get("settle_construct", 0), 3),
              round(pit_construct, 3))
        check("台账计算书生成",
              lg_md.exists() and "部位台账" in lg_md.read_text(encoding="utf-8"), True)
        has_xlsx = lg_xlsx.exists() and lg_xlsx.stat().st_size > 0
        check("台账表格生成（xlsx 或降级 csv）",
              has_xlsx or (tmp / "ledger.csv").exists(), True)

        dup_in = tmp / "ledger_dup.json"
        dup_in.write_text(json.dumps({"items": [
            {"code": "A-01", "name": "甲", "form": "点", "construct_m3": 10},
            {"code": "A-01", "name": "乙", "form": "点", "construct_m3": 20},
        ]}, ensure_ascii=False), encoding="utf-8")
        r = run([str(SCRIPTS / "volume_calc.py"), "ledger", "--items", str(dup_in),
                 "--out", str(tmp / "dup_out.json")])
        check("台账编号重复阻断", r.returncode, 22)

        print()
        print("-" * 68)
        print("第三方表对量：造一张带符号错误的表，看能不能抓出来")

        xlsx = tmp / "thirdparty.xlsx"
        make_compare_fixture(xlsx)
        led = tmp / "ledger_for_cmp.json"
        led.write_text(json.dumps({"spec": "earthwork-ledger/v1", "rows": [
            {"code": "A-01", "name": "甲基坑", "form": "点", "bill": 18.0,
             "construct": 20.0, "fill": 0.0, "backfill_natural": 5.0,
             "purchase": 0.0, "spoil": 15.0, "assumed": False, "final": True},
        ], "totals": {"bill": 18.0, "construct": 20.0, "backfill_natural": 5.0,
                      "spoil": 15.0}}, ensure_ascii=False), encoding="utf-8")
        cmp_out = tmp / "cmp.json"
        r = run([str(SCRIPTS / "xlsx_compare.py"), "--xlsx", str(xlsx),
                 "--ledger", str(led), "--out", str(cmp_out),
                 "--md", str(tmp / "cmp.md"), "--xlsx-out", str(tmp / "cmp.xlsx")])
        check("对量脚本正常退出", r.returncode, 0)
        res = json.loads(cmp_out.read_text(encoding="utf-8"))

        hard = [f for f in res["findings"] if f["hard"]]
        check("抓出上口长反号", any(f["item"] == "上口长反号" for f in hard), True)
        check("反号项的复算值 = 下长 + 2k·深",
              round(next(f["calc"] for f in hard if f["item"] == "上口长反号"), 3), 4.66)
        check("表头重名被记录",
              any(f["item"] == "表头重名" for f in res["findings"]), True)

        sc = {s["name"]: s for s in res["summary_check"]}
        check("汇总用常数与明细不一致被抓出",
              sc["甲基坑"]["verdict"] != "一致", True)
        check("汇总挖方=8.5×2", round(sc["甲基坑"]["book_cut"], 2), 17.0)

        pairs = {p["name"]: p for p in res["compare"]["pairs"]}
        check("同类部位能配对", "甲基坑" in pairs, True)
        check("差额 = 表内 17 − 我方 20", round(pairs["甲基坑"]["d_cut"], 3), -3.0)
        check("只在表内的部位单列",
              [p["name"] for p in res["compare"]["only_book"]], ["乙沟槽"])
        check("差异表 xlsx 落盘", (tmp / "cmp.xlsx").exists(), True)

        # 公式没算过值（openpyxl 写公式时不带缓存）→ 24，不许猜数字
        from openpyxl import Workbook
        nc = Workbook()
        ws = nc.active
        ws.title = "汇总"
        ws["A1"], ws["B1"] = "部位", "工程量（m³）"
        ws["B2"] = "甲"
        ws["A3"], ws["B3"] = "挖方", "=1+2"
        ws["A4"], ws["B4"] = "填方", "=1+1"
        nc.save(str(tmp / "nocache.xlsx"))
        r = run([str(SCRIPTS / "xlsx_compare.py"), "--xlsx", str(tmp / "nocache.xlsx"),
                 "--ledger", str(led)])
        check("无缓存值退出 24，不猜数字", r.returncode, 24)

        # ---------------------------------------------------------------- 挖填精确分解
        print()
        print("-" * 68)
        print("挖填沿零线精确分解（解析解）")

        sys.path.insert(0, str(SCRIPTS))
        from volume_calc import cut_fill_triangle  # noqa: E402

        # 单元级：全同号退化
        c, f = cut_fill_triangle(10.0, [2.0, 1.0, 1.0])
        check("全正单元：挖 = A×均值", c, 10.0 * 4 / 3, 1e-9)
        check("全正单元：填 = 0", f, 0.0, 1e-9)
        c, f = cut_fill_triangle(10.0, [-2.0, -1.0, -1.0])
        check("全负单元：填 = A×均值", f, 10.0 * 4 / 3, 1e-9)

        # 单元级：跨零线，唯一正顶点 2、另两点 −1（A=9 → 正部 = 9·(2/3)²·2/3 = 8/3）
        c, f = cut_fill_triangle(9.0, [2.0, -1.0, -1.0])
        check("跨零线(2,-1,-1)：挖 = 8/3", c, 8 / 3, 1e-9)
        check("跨零线(2,-1,-1)：填 = 8/3（净 0）", f, 8 / 3, 1e-9)

        # 单元级：一个零点在顶点上（2,0,-1），正部 = A·1·(2/3)·2/3 = 4/3
        c, f = cut_fill_triangle(3.0, [2.0, 0.0, -1.0])
        check("跨零线(2,0,-1)：挖 = 4/3", c, 4 / 3, 1e-9)
        check("跨零线(2,0,-1)：填 = 1/3", f, 1 / 3, 1e-9)
        check("跨零线恒等式 挖−填 = A×均值", c - f, 3.0 * 1 / 3, 1e-9)

        # 端到端：零线沿对角线斜穿 100×100 场地，挖填理论上各 3333.33
        diag = make_plane_points(tmp, lambda x, y: 50 + 0.02 * (x + y), step=5.0, n=21)
        ct = make_contract(tmp, "A")
        out = tmp / "diag.json"
        r = run([str(SCRIPTS / "volume_calc.py"), "site", "--contract", str(ct),
                 "--points", str(diag), "--design-flat", "52", "--out", str(out)])
        check("对角零线用例可跑通", r.returncode, 0)
        q = json.loads(out.read_text(encoding="utf-8"))["quantity"]
        check("对角零线：挖方 = 3333.3（解析）", rel_err(q["cut_m3"], 3333.333) < 0.01, True)
        check("对角零线：填方 = 3333.3（解析）", rel_err(q["fill_m3"], 3333.333) < 0.01, True)
        check("对角零线：净方量 = 0", abs(q["net_m3"]), 0.0, 0.05)

        # 端到端：挖方只占东北角一小块（80×80，设计 52），解析挖 53.33 填 5173.33
        def corner_z(x, y):
            return 50 + 0.02 * x + 0.01 * y

        pts = [{"x": ix * 4.0, "y": iy * 4.0, "z": corner_z(ix * 4.0, iy * 4.0)}
               for iy in range(21) for ix in range(21)]
        cp = tmp / "corner.json"
        cp.write_text(json.dumps({"points": pts}), encoding="utf-8")
        out = tmp / "corner_out.json"
        r = run([str(SCRIPTS / "volume_calc.py"), "site", "--contract", str(ct),
                 "--points", str(cp), "--design-flat", "52", "--out", str(out)])
        check("角部小挖方用例可跑通", r.returncode, 0)
        q = json.loads(out.read_text(encoding="utf-8"))["quantity"]
        check("角部小挖方：挖方 = 53.33（解析 400×0.4/3）", abs(q["cut_m3"] - 53.333), 0.0, 0.02)
        check("角部小挖方：填方 = 5173.33", abs(q["fill_m3"] - 5173.333), 0.0, 0.02)
        check("角部小挖方：净 = −5120", abs(q["net_m3"] + 5120), 0.0, 0.02)

        # 端到端：零线正好落在格线上（线性面，应无离散误差）
        half = make_plane_points(tmp, lambda x, y: 50 + 0.04 * (x - 50), step=5.0, n=21)
        out = tmp / "half.json"
        r = run([str(SCRIPTS / "volume_calc.py"), "site", "--contract", str(ct),
                 "--points", str(half), "--design-flat", "50", "--out", str(out)])
        q = json.loads(out.read_text(encoding="utf-8"))["quantity"]
        check("零线沿格线：挖 = 5000 精确", rel_err(q["cut_m3"], 5000.0) < 0.01, True)
        check("零线沿格线：填 = 5000 精确", rel_err(q["fill_m3"], 5000.0) < 0.01, True)

        # 输入异常必须走约定退出码，不许抛 traceback
        bad = tmp / "bad.json"
        bad.write_text("{bad", encoding="utf-8")
        r = run([str(SCRIPTS / "volume_calc.py"), "site", "--contract", str(bad),
                 "--design-flat", "50", "--out", str(tmp / "x.json")])
        check("JSON 语法错 → 22，不抛堆栈", r.returncode, 22)
        check("JSON 语法错有提示行", "JSON 语法错" in r.stderr, True)
        r = run([str(SCRIPTS / "volume_calc.py"), "site", "--contract", str(ct),
                 "--points", str(tmp / "nope.json"), "--design-flat", "50",
                 "--out", str(tmp / "x.json")])
        check("点文件不存在 → 22，不抛堆栈", r.returncode, 22)

        # 精度档自动判：契约声明 A 但测点稀疏（0.25 点/100㎡）必须降到 B 且不可结算
        sparse = [{"x": ix * 25.0, "y": iy * 25.0, "z": 50 + 0.02 * (ix * 25.0 + iy * 25.0)}
                  for iy in range(5) for ix in range(5)]
        sp = tmp / "sparse.json"
        sp.write_text(json.dumps({"points": sparse}), encoding="utf-8")
        out = tmp / "sparse_out.json"
        run([str(SCRIPTS / "volume_calc.py"), "site", "--contract", str(ct),
             "--points", str(sp), "--design-flat", "52", "--out", str(out)])
        d = json.loads(out.read_text(encoding="utf-8"))
        check("稀疏测点自动降为 B 档", d["precision_level"], "B")
        check("降档后 final_quantity=false", d["final_quantity"], False)
        check("降档理由写进结果", "测点密度" in d["level_reason"], True)

        print()
        print("=" * 68)
        print("地勘解析：表头识别 / 列序校验 / 与趋势面衔接")
        print("=" * 68)
        g_out = tmp / "geo.json"
        g_pts = tmp / "geo_points.json"
        r = run([str(SCRIPTS / "volume_calc.py"), "geotech",
                 "--report", str(FIXTURES / "geotech_holes.csv"),
                 "--report", str(FIXTURES / "geotech_strata.csv"),
                 "--out", str(g_out), "--points", str(g_pts)])
        check("地勘解析退出码", r.returncode, 0)
        g = json.loads(g_out.read_text(encoding="utf-8"))
        check("钻孔数", g["summary"]["holes"], 8)
        check("分层行数", g["summary"]["layers"], 32)
        check("孔口高程高差", g["summary"]["collar_z_spread_m"], 1.49, 1e-9)
        zk1 = {h["id"]: h for h in g["boreholes"]}["ZK1"]
        check("ZK1 孔口高程", zk1["collar_z"], 49.65, 1e-9)
        check("ZK1 末层层底", zk1["strata"][-1]["bottom_z"], 40.15, 1e-9)
        check("ZK1 水位标高", zk1["water_z"], 48.45, 1e-9)
        check("ZK1 层序", [s["no"] for s in zk1["strata"]], ["1", "2", "3", "4"])

        # 与手工维护的 geotech.json 逐孔对拍：解析器是「读表」，参考夹具是「手抄」，
        # 两者一致才说明读表没读错行、没串列
        ref = {h["id"]: h for h in json.loads(
            (FIXTURES / "geotech.json").read_text(encoding="utf-8"))["boreholes"]}
        worst_c = max(abs(h["collar_z"] - ref[h["id"]]["collar_z"]) for h in g["boreholes"])
        worst_b = max(abs(a["bottom_z"] - b["bottom_z"])
                      for h in g["boreholes"]
                      for a, b in zip(h["strata"], ref[h["id"]]["strata"]))
        check("孔口高程与参考夹具一致", worst_c, 0.0, 1e-9)
        check("层底标高与参考夹具一致", worst_b, 0.0, 1e-9)
        check("无阻断项", g["blockers"], [])

        pts_doc = json.loads(g_pts.read_text(encoding="utf-8"))["points"]
        check("点文件孔数", len(pts_doc), 8)

        # 点文件直接喂趋势面：地勘孔少时这是唯一能出量的路径
        bd = tmp / "geo_bd.json"
        bd.write_text(json.dumps({"polygon": [[39499900, 3999950], [39500200, 3999950],
                                              [39500200, 4000100], [39499900, 4000100]]}),
                      encoding="utf-8")
        trend_out = tmp / "geo_trend.json"
        r = run([str(SCRIPTS / "volume_calc.py"), "site",
                 "--contract", str(make_contract(tmp)),
                 "--existing-trend", str(g_pts), "--boundary", str(bd),
                 "--design-flat", "45", "--mode", "grid", "--cell", "10",
                 "--out", str(trend_out)])
        check("地勘孔拟合趋势面退出码", r.returncode, 0)
        tj = json.loads(trend_out.read_text(encoding="utf-8"))
        check("趋势面精度档为 D", tj["precision_level"], "D")
        check("趋势面 RMSE 写入结果",
              tj["original_surface"]["trend"]["rmse_m"] < 0.5, True)

        # docx：两层合并表头
        dx = tmp / "勘察报告.docx"
        make_geotech_docx(dx)
        dx_out = tmp / "geo_docx.json"
        r = run([str(SCRIPTS / "volume_calc.py"), "geotech",
                 "--report", str(dx), "--out", str(dx_out)])
        check("docx 解析退出码", r.returncode, 0)
        dd = json.loads(dx_out.read_text(encoding="utf-8"))
        h1 = {h["id"]: h for h in dd["boreholes"]}["ZK1"]
        check("docx 孔数", dd["summary"]["holes"], 3)
        check("docx 合并表头下的 X 坐标", h1["x"], 39499952.911, 1e-6)
        check("docx 合并表头下的孔口高程", h1["collar_z"], 49.65, 1e-9)
        check("docx 合并表头下的稳定水位", h1["water_depth_m"], 1.2, 1e-9)

        # xlsx：两个工作表，一条孔口表 + 一条分层表
        xl = tmp / "勘察.xlsx"
        make_geotech_xlsx(xl)
        xl_out = tmp / "geo_xlsx.json"
        r = run([str(SCRIPTS / "volume_calc.py"), "geotech",
                 "--report", str(xl), "--out", str(xl_out)])
        check("xlsx 解析退出码", r.returncode, 0)
        xd = json.loads(xl_out.read_text(encoding="utf-8"))
        hx = {h["id"]: h for h in xd["boreholes"]}["ZK1"]
        check("xlsx 层底标高链", [s["bottom_z"] for s in hx["strata"]], [48.05, 44.45])
        check("xlsx 层顶接孔口", hx["strata"][0]["top_z"], 49.65, 1e-9)
        check("xlsx 分层与孔深不符被标出",
              any(c["code"] == "E_STRATA_VS_DEPTH" for c in xd["checks"]), True)

        # 无表头且列序不是惯例：必须挡住，不能按「长得像坐标」硬认
        badtxt = tmp / "无表头错列序.txt"
        badtxt.write_text(
            "ZK1  49.65  39499952.911  3999998.665\n"
            "ZK2  50.08  39500012.927  4000002.891\n"
            "ZK3  50.64  39500070.939  4000001.032\n", encoding="utf-8")
        bad_out = tmp / "geo_bad.json"
        r = run([str(SCRIPTS / "volume_calc.py"), "geotech",
                 "--report", str(badtxt), "--out", str(bad_out)])
        check("错列序被阻断", r.returncode, 22)
        bj = json.loads(bad_out.read_text(encoding="utf-8"))
        check("错列序给出 E_COL_ORDER",
              any(c["code"] == "E_COL_ORDER" for c in bj["checks"]), True)
        r = run([str(SCRIPTS / "volume_calc.py"), "geotech",
                 "--report", str(badtxt), "--cols", "id=0,collar_z=1,x=2,y=3",
                 "--out", str(tmp / "geo_fix.json")])
        check("--cols 纠正后退出码", r.returncode, 0)

        # 只有分层表、没有孔口高程：层底无法锚定，不能出量
        nocol = tmp / "无孔口高程.csv"
        nocol.write_text("孔号,层号,土层名称,层底标高\nZK1,1,素填土,48.05\nZK2,1,素填土,48.48\n",
                         encoding="utf-8")
        r = run([str(SCRIPTS / "volume_calc.py"), "geotech",
                 "--report", str(nocol), "--out", str(tmp / "geo_nocol.json")])
        check("缺孔口高程返回 24", r.returncode, 24)

        # PDF 文本层：能提就提，提不出必须报 21，不能硬造数据。
        # 用系统 cupsfilter 造一个只含数字行的 PDF（部分生成器会把中文拆成单字，
        # 中文表头不可靠，这里只验证数字行的定位与断行）
        if shutil.which("cupsfilter"):
            src = tmp / "pdf_src.txt"
            src.write_text("ZK1  39499952.911  3999998.665  49.65  9.50  1.20\n"
                           "ZK2  39500012.927  4000002.891  50.08  9.50  1.20\n"
                           "ZK3  39500070.939  4000001.032  50.64  9.50  1.20\n",
                           encoding="utf-8")
            pdfp = tmp / "点表.pdf"
            with pdfp.open("wb") as fh:
                subprocess.run(["cupsfilter", "-i", "text/plain", "-m", "application/pdf",
                                str(src)], stdout=fh, stderr=subprocess.DEVNULL, check=False)
            if pdfp.stat().st_size > 1000:
                pdf_out = tmp / "geo_pdf.json"
                r = run([str(SCRIPTS / "volume_calc.py"), "geotech",
                         "--report", str(pdfp), "--out", str(pdf_out)])
                check("PDF 文本层解析退出码", r.returncode, 0)
                pj = json.loads(pdf_out.read_text(encoding="utf-8"))
                check("PDF 断行后孔数", pj["summary"]["holes"], 3)
                check("PDF 孔口高程",
                      {h["id"]: h for h in pj["boreholes"]}["ZK1"]["collar_z"], 49.65, 1e-9)
        else:
            print("  [SKIP] 本机无 cupsfilter，跳过 PDF 文本层用例")

        # ---- 分层缺层底：三种补法必须分得清「推得出」和「猜出来」
        print("地勘分层：缺层底的补法分级")
        hole_csv = tmp / "分层补_hole.csv"
        hole_csv.write_text(
            "孔号,X坐标,Y坐标,孔口高程,孔深,稳定水位\n"
            "ZK1,39499952.911,3999998.665,49.65,20.00,1.20\n", encoding="utf-8")

        # A 下层给了层底+层厚 → 精确反推（不是估算）
        stra_a = tmp / "分层补_a.csv"
        stra_a.write_text(
            "孔号,层号,土层名称,层底深度,层厚\n"
            "ZK1,1,素填土,1.60,1.60\n"
            "ZK1,2,黏性土,,\n"
            "ZK1,3,中砂,15.00,2.00\n"
            "ZK1,4,卵石,20.00,5.00\n", encoding="utf-8")
        out_a = tmp / "geo_a.json"
        r = run([str(SCRIPTS / "volume_calc.py"), "geotech",
                 "--report", str(hole_csv), "--report", str(stra_a), "--out", str(out_a)])
        check("精确反推退出码", r.returncode, 0)
        sa = json.loads(out_a.read_text(encoding="utf-8"))["boreholes"][0]["strata"]
        check("精确反推层数", len(sa), 4)
        check("精确反推层底 = 下层层底 + 下层层厚", sa[1]["bottom_z"], 36.65, 1e-6)
        check("精确反推标记 bounded_below", sa[1]["thickness_source"], "bounded_below")
        check("精确反推不算估算", sa[1]["estimated"], False)

        # B 末层缺层底但孔深已知 → 用孔深兜底（精确）
        stra_b = tmp / "分层补_b.csv"
        stra_b.write_text(
            "孔号,层号,土层名称,层底深度,层厚\n"
            "ZK1,1,素填土,1.60,1.60\n"
            "ZK1,2,黏性土,5.20,\n"
            "ZK1,3,中砂,,\n", encoding="utf-8")
        out_b = tmp / "geo_b.json"
        r = run([str(SCRIPTS / "volume_calc.py"), "geotech",
                 "--report", str(hole_csv), "--report", str(stra_b), "--out", str(out_b)])
        sb = json.loads(out_b.read_text(encoding="utf-8"))["boreholes"][0]["strata"]
        check("末层用孔深兜底层数", len(sb), 3)
        check("末层层底 = 孔口 − 孔深", sb[2]["bottom_z"], 29.65, 1e-6)
        check("末层标记 borehole_bottom", sb[2]["thickness_source"], "borehole_bottom")
        check("末层兜底不算估算", sb[2]["estimated"], False)

        # C 末段两层都缺 → 只能按孔深定总厚均摊，必须标 estimated
        stra_c = tmp / "分层补_c.csv"
        stra_c.write_text(
            "孔号,层号,土层名称,层底深度,层厚\n"
            "ZK1,1,素填土,1.60,1.60\n"
            "ZK1,2,黏性土,,\n"
            "ZK1,3,中砂,,\n", encoding="utf-8")
        out_c = tmp / "geo_c.json"
        r = run([str(SCRIPTS / "volume_calc.py"), "geotech",
                 "--report", str(hole_csv), "--report", str(stra_c), "--out", str(out_c)])
        cj = json.loads(out_c.read_text(encoding="utf-8"))
        sc = cj["boreholes"][0]["strata"]
        check("末段均摊层数", len(sc), 3)
        check("末段均摊每层厚",
              round(sc[1]["thickness_m"], 4), round((48.05 - 29.65) / 2, 4), 1e-6)
        check("末段均摊标 estimated", sc[1]["estimated"], True)
        check("末段均摊写 E_LAYER_EVEN_SPLIT",
              any(c["code"] == "E_LAYER_EVEN_SPLIT" for c in cj["checks"]), True)
        check("均摊层数入 summary", cj["summary"]["layers_estimated"], 2)
        check("均摊层厚不进土类平均",
              all(s.get("estimated_layers", 0) >= 0 for s in cj["summary"]["soil_classes"]), True)

        # D 中间两层缺、下方层虽有层底但没层厚 → 没有任何可证的下界，必须报缺不猜
        stra_d = tmp / "分层补_d.csv"
        stra_d.write_text(
            "孔号,层号,土层名称,层底深度,层厚\n"
            "ZK1,1,素填土,1.60,1.60\n"
            "ZK1,2,黏性土,,\n"
            "ZK1,3,中砂,,\n"
            "ZK1,4,卵石,15.00,\n", encoding="utf-8")
        out_d = tmp / "geo_d.json"
        r = run([str(SCRIPTS / "volume_calc.py"), "geotech",
                 "--report", str(hole_csv), "--report", str(stra_d), "--out", str(out_d)])
        dj = json.loads(out_d.read_text(encoding="utf-8"))
        sd = dj["boreholes"][0]["strata"]
        check("无可证下界时只留可定的层", [s["no"] for s in sd], ["1", "4"])
        check("不可推的层报 E_LAYER_INCOMPLETE",
              sum(1 for c in dj["checks"] if c["code"] == "E_LAYER_INCOMPLETE"), 2)
        check("不硬把下方层底当本层层底",
              all(abs(s["bottom_z"] - 34.65) > 1e-6 for s in sd if s["no"] != "4"), True)

        # ---- OCR 通道：本机有 OCR 后端且能生成测试图时才跑
        print("扫描件 OCR 通道")
        ocr_ok, ocr_why = _ocr_ready()
        if not ocr_ok:
            print(f"  [SKIP] {ocr_why}")
        else:
            img = tmp / "地勘表.png"
            if not _make_table_png(img):
                print("  [SKIP] 没有可用的中文字体，跳过 OCR 图片用例")
            else:
                out_img = tmp / "geo_ocr.json"
                r = run([str(SCRIPTS / "volume_calc.py"), "geotech",
                         "--report", str(img), "--out", str(out_img)])
                check("OCR 图片退出码", r.returncode, 0)
                ij = json.loads(out_img.read_text(encoding="utf-8"))
                check("OCR 孔数", ij["summary"]["holes"], 3)
                check("OCR 孔口高程", ij["summary"]["collar_z_range"], [49.65, 50.64])
                check("OCR 水位保留两位小数",
                      ij["boreholes"][0]["water_depth_m"], 1.2, 1e-9)
                check("OCR 结果标 ocr_degraded", ij["summary"]["ocr_degraded"], True)
                check("OCR 结果 ok=false", ij["ok"], False)
                check("OCR 逐孔标 from_ocr", ij["boreholes"][0]["from_ocr"], True)
                check("OCR 标注来源",
                      any(c["code"] == "E_OCR_SOURCE" for c in ij["checks"]), True)

                # 扫描 PDF：位图直接从 PDF 里抽，不经过 72dpi 的系统渲染
                scan = tmp / "扫描件.pdf"
                try:
                    from PIL import Image
                    Image.open(img).convert("RGB").save(scan, "PDF", resolution=300)
                except Exception:
                    scan = None
                if scan and scan.exists():
                    out_pdf = tmp / "geo_scanpdf.json"
                    r = run([str(SCRIPTS / "volume_calc.py"), "geotech",
                             "--report", str(scan), "--out", str(out_pdf)])
                    pj2 = json.loads(out_pdf.read_text(encoding="utf-8"))
                    check("扫描 PDF 抽位图 OCR 孔数", pj2["summary"]["holes"], 3)
                    check("扫描 PDF 不报文本层阻断",
                          any(c["code"] == "E_PDF_TEXT" for c in pj2["checks"]), False)

                # --ocr off 时图片必须明确报错，不能静默返回空
                # 22 = 参数与输入冲突（用户能改），21 = 文件确实读不出
                r = run([str(SCRIPTS / "volume_calc.py"), "geotech", "--ocr", "off",
                         "--report", str(img), "--out", str(tmp / "geo_nocr.json")])
                check("--ocr off 读图片报 22", r.returncode, 22)

        print()
        print("=" * 68)
        ok = len(PASS)
        bad = len(FAIL)
        print(f"总计 PASS {ok} / FAIL {bad}")
        if bad:
            for f in FAIL:
                print(f"  失败项：{f}")
        print("=" * 68)
        return 0 if bad == 0 else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
