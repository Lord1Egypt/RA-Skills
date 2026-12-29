# -*- coding: utf-8 -*-
"""Decrypt WeChat 3.x .dat images (single-byte XOR) into PNG/JPG files.

用法：
  python wx_dat_decrypt.py --src <微信Image目录> --dst <输出目录> [--since YYYYMMDD] [--make-sheets]

示例：
  python wx_dat_decrypt.py --src "D:\\WeChat2\\WeChat Files\\wxid_xxx\\FileStorage\\Image\\2026-11" --dst D:\\tmp\\wx_dec --since 20261124 --make-sheets

说明：
  - 微信 3.x 图片缓存为单字节 XOR 加密，密钥可用常见图片魔数（JPEG/PNG/GIF/BMP）自动推导。
  - 微信 4.x / 加密数据库不适用本脚本。
  - --make-sheets 会把解密结果按日期分批拼成缩略大图（sheet_NN.jpg），便于 AI 批量识图筛查作业图片。
"""
import os, sys, glob, argparse, datetime

MAGICS = [
    (b"\xff\xd8\xff", ".jpg"),
    (b"\x89PNG", ".png"),
    (b"GIF8", ".gif"),
    (b"BM", ".bmp"),
]

def derive_key(head: bytes):
    """Try common magic headers to derive the XOR key."""
    cands = []
    for magic, ext in MAGICS:
        key = head[0] ^ magic[0]
        ok = True
        for i, m in enumerate(magic):
            if (head[i] ^ key) != m:
                ok = False
                break
        if ok:
            cands.append((key, ext))
    return cands

def make_sheets(dst_dir, per_sheet=30):
    """Group decrypted images into contact sheets for fast visual triage."""
    try:
        from PIL import Image
    except ImportError:
        print("make-sheets skipped: Pillow not installed")
        return
    files = sorted(glob.glob(os.path.join(dst_dir, "*.jpg")) + glob.glob(os.path.join(dst_dir, "*.png")))
    cols, thumb_w = 6, 240
    for si in range(0, len(files), per_sheet):
        batch = files[si:si + per_sheet]
        thumbs = []
        for f in batch:
            try:
                im = Image.open(f).convert("RGB")
                im.thumbnail((thumb_w, thumb_w * 2))
                thumbs.append((os.path.basename(f), im))
            except Exception:
                pass
        if not thumbs:
            continue
        rows = (len(thumbs) + cols - 1) // cols
        cw = thumb_w + 10
        ch = max(im.size[1] for _, im in thumbs) + 28
        sheet = Image.new("RGB", (cols * cw, rows * ch), (240, 240, 240))
        from PIL import ImageDraw
        d = ImageDraw.Draw(sheet)
        for i, (name, im) in enumerate(thumbs):
            x, y = (i % cols) * cw + 5, (i // cols) * ch + 22
            d.text(((i % cols) * cw + 6, (i // cols) * ch + 4), name[:20], fill=(0, 0, 0))
            sheet.paste(im, (x, y))
        out = os.path.join(dst_dir, "..", f"sheet_{si // per_sheet + 1:02d}.jpg")
        sheet.save(out, quality=82)
        print("sheet:", os.path.abspath(out))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help=r"微信 FileStorage\Image\YYYY-MM 目录")
    ap.add_argument("--dst", required=True, help="解密输出目录")
    ap.add_argument("--since", default="00000101", help="只处理修改日期 >= YYYYMMDD 的文件")
    ap.add_argument("--make-sheets", action="store_true", help="生成缩略拼图便于筛查")
    a = ap.parse_args()
    os.makedirs(a.dst, exist_ok=True)
    files = []
    for f in glob.glob(os.path.join(a.src, "*.dat")):
        mt = datetime.datetime.fromtimestamp(os.path.getmtime(f))
        if mt.strftime("%Y%m%d") >= a.since:
            files.append((mt, f))
    files.sort()
    ok_n = fail_n = 0
    for mt, f in files:
        with open(f, "rb") as fh:
            head = fh.read(16)
        cands = derive_key(head)
        if not cands:
            print("SKIP", os.path.basename(f), head[:4].hex())
            fail_n += 1
            continue
        key, ext = cands[0]
        data = bytearray(open(f, "rb").read())
        for i in range(len(data)):
            data[i] ^= key
        outname = mt.strftime("%m%d_%H%M") + "_" + os.path.basename(f)[:8] + ext
        with open(os.path.join(a.dst, outname), "wb") as fh:
            fh.write(data)
        ok_n += 1
    print(f"done ok={ok_n} fail={fail_n}")
    if a.make_sheets:
        make_sheets(a.dst)

if __name__ == "__main__":
    main()
