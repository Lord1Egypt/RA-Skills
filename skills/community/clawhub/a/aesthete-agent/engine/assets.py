#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine/assets.py — 素材管线(0.64)。

四件事,全部确定性、可离线测试:

1. 版权门:只收 Public Domain / CC0;其它许可一律拒绝(避免署名之外的使用义务)。
2. 焦点裁切:crop_box() 给定源尺寸、目标比例与焦点(0..1),算出不放大、不越界的裁切框。
3. 取色:palette_from_image() 用中位切分取主色(按频次),再用 OKLCH 彩度选一个强调候选。
4. 署名:credit_line() 统一为「作者. 作品, 年代. 材质. 机构, 许可.」。

另含:
- verify_assets():扫描素材目录的 meta.json,查文件/尺寸/sha256/许可/署名;
- fetch_met() / _met_to_asset():大都会 Open Access 检索与字段映射(纯函数可测,网络只在 CLI 触发)。

用法:
  python engine/assets.py --verify docs/demo/assets
  python engine/assets.py --crop 1000 800 16 9 0.5 0.5
  python engine/assets.py --search "Hokusai" --limit 3
"""
import argparse
import hashlib
import json
import os
import sys
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

try:
    from palette_forge import oklch_from_hex  # noqa: E402
except Exception:  # pragma: no cover - 只在脚本目录缺失时兜底
    def oklch_from_hex(_hex):
        return (0.5, 0.0, 0.0)

ALLOWED = {"public domain", "pd", "cc0", "cc0 1.0", "public-domain"}
MET = "The Metropolitan Museum of Art"


@dataclass
class Asset:
    file: str
    title: str
    artist: str = ""
    date: str = ""
    medium: str = ""
    provider: str = MET
    license: str = "Public Domain"
    source: str = ""
    credit: str = ""
    width: int = 0
    height: int = 0
    sha256: str = ""
    focus: tuple = (0.5, 0.5)
    palette: list = field(default_factory=list)

    def as_dict(self):
        d = dict(self.__dict__)
        d["focus"] = list(self.focus)
        return d


def _sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def license_ok(name):
    return (name or "").strip().lower() in ALLOWED


def credit_line(a, provider=None, license_name=None):
    """统一署名:作者. 作品, 年代. 材质. 机构, 许可."""
    parts = []
    if a.artist:
        parts.append(a.artist.strip().rstrip("."))
    title = (a.title or "").strip().rstrip(".")
    if a.date:
        title = f"{title}, {a.date.strip()}" if title else a.date.strip()
    if title:
        parts.append(title)
    if a.medium:
        parts.append(a.medium.strip().rstrip("."))
    tail = f"{(provider or a.provider).strip().rstrip('.')}, {(license_name or a.license).strip()}"
    return ". ".join(parts + [tail]) + "."


def crop_box(w, h, ratio, focus=(0.5, 0.5)):
    """返回不放大、不越界的裁切框 (left, top, right, bottom)。

    ratio = 目标宽/高;focus=(x,y) 为 0..1 的焦点位置,0=左/上,1=右/下。
    """
    w, h = int(w), int(h)
    if w <= 0 or h <= 0 or ratio <= 0:
        raise ValueError("尺寸与比例必须为正")
    src = w / h
    if src > ratio:          # 源更宽:裁左右
        cw, ch = int(round(h * ratio)), h
    else:                    # 源更高:裁上下
        cw, ch = w, int(round(w / ratio))
    cw, ch = max(1, min(w, cw)), max(1, min(h, ch))
    fx = min(1.0, max(0.0, float(focus[0])))
    fy = min(1.0, max(0.0, float(focus[1])))
    left = int(round((w - cw) * fx))
    top = int(round((h - ch) * fy))
    return (left, top, left + cw, top + ch)


def _hex(rgb):
    return "#%02X%02X%02X" % tuple(int(v) for v in rgb[:3])


def palette_from_meta(path):
    """meta.json 的单条记录 → Asset(不读取图片)。"""
    if isinstance(path, str):
        with open(path, encoding="utf-8") as f:
            m = json.load(f)
    else:
        m = path
    size = m.get("size") or [0, 0]
    return Asset(
        file=m.get("file", ""),
        title=m.get("title", ""),
        artist=m.get("artist", ""),
        date=m.get("date", ""),
        medium=m.get("medium", ""),
        provider=m.get("provider", MET),
        license=m.get("license", "Public Domain"),
        source=m.get("source", ""),
        credit=m.get("credit", ""),
        width=int(size[0] or 0),
        height=int(size[1] or 0),
        sha256=m.get("sha256", ""),
    )


def load_meta(path):
    """读一个素材目录的 meta.json(兼容单条 dict 与 list)。"""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else [data]


def palette_from_image(path, n=5, thumb=160):
    """主色(按频次) + 一个强调候选(OKLCH 彩度最高且不过亮/过暗)。"""
    from PIL import Image
    im = Image.open(path).convert("RGB")
    im.thumbnail((thumb, thumb))
    q = im.quantize(colors=max(1, int(n)), method=Image.Quantize.MEDIANCUT)
    counted = sorted(q.getcolors() or [], reverse=True)
    colors = [_hex(q.getpalette()[i * 3:i * 3 + 3]) for _, i in counted][:n]
    accent = colors[0] if colors else ""
    best = -1.0
    for c in colors:
        L, C, _H = oklch_from_hex(c.lstrip("#"))
        if 0.28 <= L <= 0.84 and C > best:
            best, accent = C, c
    return {"colors": colors, "accent": accent}


def verify_assets(root, strict=False, check_image=True):
    """扫描 root 下所有 meta.json;返回 {assets, errors, warnings}。"""
    errors, warnings, seen = [], [], 0
    for dirpath, _dirs, files in os.walk(root):
        if "meta.json" not in files:
            continue
        for a in (palette_from_meta(x) for x in load_meta(os.path.join(dirpath, "meta.json"))):
            seen += 1
            f = os.path.join(dirpath, a.file)
            if not a.file or not os.path.exists(f):
                errors.append(f"{a.file or '(空)'}: 文件缺失")
                continue
            if not a.title:
                errors.append(f"{a.file}: 缺标题")
            if not license_ok(a.license):
                (errors if strict else warnings).append(f"{a.file}: 许可 {a.license!r} 不在 PD/CC0 白名单")
            if a.sha256 and a.sha256 != _sha_file(f):
                errors.append(f"{a.file}: sha256 不匹配")
            if check_image and (a.width or a.height):
                try:
                    from PIL import Image
                    with Image.open(f) as im:
                        if (a.width, a.height) != im.size:
                            errors.append(f"{a.file}: 尺寸 {im.size} != meta {(a.width, a.height)}")
                except Exception as e:
                    errors.append(f"{a.file}: 图片不可读 {e}")
    return {"assets": seen, "errors": errors, "warnings": warnings}


def _met_to_asset(obj):
    """大都会 object JSON → Asset;非公有领域返回 None。"""
    if not obj or not obj.get("isPublicDomain") or not obj.get("primaryImage"):
        return None
    w = h = 0
    for m in obj.get("measurements") or []:
        em = m.get("elementMeasurements") or {}
        if em.get("Width") and em.get("Height"):
            w, h = int(em["Width"]), int(em["Height"])
            break
    return Asset(
        file="",
        title=obj.get("title", ""),
        artist=obj.get("artistDisplayName", ""),
        date=obj.get("objectDate", ""),
        medium=obj.get("medium", ""),
        provider=MET,
        license="CC0",
        source=obj.get("objectURL", ""),
        credit=obj.get("creditLine", ""),
        width=w,
        height=h,
        sha256="",
    )


def _get_json(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "aesthete-agent/0.64"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_met(query, limit=5):
    """检索大都会 Open Access;返回 Asset 列表(不下载图片)。"""
    q = urllib.parse.urlencode({"q": query, "hasImages": "true"})
    data = _get_json("https://collectionapi.metmuseum.org/public/collection/v1/search?" + q)
    out = []
    for oid in (data.get("objectIDs") or [])[: max(1, limit) * 4]:
        try:
            a = _met_to_asset(_get_json(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}"))
        except Exception:
            continue
        if a:
            a.file = str(oid)
            out.append(a)
            if len(out) >= limit:
                break
    return out


def apply_crop(src, dst, ratio, focus=(0.5, 0.5), width=None):
    """按 crop_box 裁切;width 给定时等比缩到该宽。"""
    from PIL import Image
    with Image.open(src) as im:
        box = crop_box(im.width, im.height, ratio, focus)
        out = im.crop(box)
        if width and out.width != width:
            out = out.resize((int(width), int(round(width * out.height / out.width))), Image.LANCZOS)
        out.save(dst)
        return {"box": box, "size": out.size}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", metavar="DIR")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--search", metavar="QUERY")
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--crop", nargs=2, type=int, metavar=("W", "H"))
    ap.add_argument("--ratio", type=float, default=0.0)
    ap.add_argument("--focus", nargs=2, type=float, default=(0.5, 0.5),
                    metavar=("X", "Y"))
    a = ap.parse_args()
    if a.verify:
        r = verify_assets(a.verify, strict=a.strict)
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 1 if r["errors"] else 0
    if a.search:
        for x in fetch_met(a.search, a.limit):
            print(json.dumps(x.as_dict(), ensure_ascii=False))
        return 0
    if a.crop and a.ratio > 0:
        print(crop_box(a.crop[0], a.crop[1], a.ratio, tuple(a.focus)))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
