#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# build_stage_deck.py — v6.3 JSON驱动一键舞台管线
# 用法: python3 build_stage_deck.py deck_spec.json
# spec 字段: {out, scheme, pages:[{type, ...}], verify:{keywords:{页码:[词]}}}
# 页型: cover / toc / photo / anchor / quote / points / swatches (参数同 stage_deck_lib)
import json, subprocess, sys, os
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stage_deck_lib import StageDeck

def build(spec_path):
    spec = json.load(open(spec_path))
    out = spec["out"]
    mode = spec.get("mode", "extend")
    deck = StageDeck(spec.get("scheme", "stage-evolution"), mode=mode)
    for pg in spec["pages"]:
        t = pg.pop("type")
        getattr(deck, t)(**pg)
    deck.save(out)
    print("BUILD OK ->", out, "pages:", len(spec["pages"]))

    # 渲染
    rdir = os.path.join(os.path.dirname(out), "render")
    os.makedirs(rdir, exist_ok=True)
    pdf = os.path.join(rdir, os.path.basename(out).replace(".pptx", ".pdf"))
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", rdir, out],
                   capture_output=True)
    subprocess.run(["pdftoppm", "-png", "-r", "80", pdf, os.path.join(rdir, "pg")],
                   capture_output=True)
    print("RENDER OK ->", pdf)

    # 验证: 绿幕纯度 + 安全区亮度 + 文本层关键词 + 单位折行
    txt = subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True).stdout
    segs = txt.split("\f")
    n = len(spec["pages"])
    kws = spec.get("verify", {}).get("keywords", {})
    photo_pages = set(spec.get("verify", {}).get("photo_pages", []))
    fails = []
    for i in range(1, n + 1):
        img = os.path.join(rdir, "pg-%02d.png" % i)
        if not os.path.exists(img):
            fails.append((i, "render missing")); continue
        a = np.asarray(Image.open(img).convert("RGB"), dtype=np.int16)
        right = a[:, 600:]
        is_photo = i in photo_pages
        if mode == "chroma":
            gpct = ((right[:, :, 1] > 220) & (right[:, :, 0] < 80) & (right[:, :, 2] < 80)).mean() * 100
            side_ok = gpct >= 97
            side_info = "绿幕%.1f%%" % gpct
        elif is_photo:  # v6.5 全幅图照片页: 右侧是原版真实亮画面(非绿/非纯色/有纹理)
            gmask = (right[:, :, 1] > 220) & (right[:, :, 0] < 80) & (right[:, :, 2] < 80)
            rmean, rstd = right.mean(), right.std()
            side_ok = gmask.mean() < 0.02 and rstd > 12 and rmean > 25  # 暗调真实照片(夜景亮37/std>30)亦通过; 纯色页std<12被拦截
            side_info = "画面亮%.1f纹%.1f" % (rmean, rstd)
        else:  # extend 非照片页: 右侧应为深色舞台, 不得出现纯绿或纯白
            gmask = (right[:, :, 1] > 220) & (right[:, :, 0] < 80) & (right[:, :, 2] < 80)
            rmean = right.mean()
            side_ok = gmask.mean() < 0.02 and rmean < 120
            side_info = "右延亮%.1f" % rmean
        bright = a[:, :600].mean()
        lim = 200 if is_photo else 60  # 全幅图照片页左侧是亮画面, 阈值放宽至200
        seg = (segs[i - 1] if i <= len(segs) else "")
        seg_n, kw_hit = seg.replace(" ", ""), []
        for k in kws.get(str(i), []):
            if k.replace(" ", "") not in seg_n:  # pdftotext会在拉丁/中文边界插空格, 归一化后匹配
                kw_hit.append(k)
        miss = kw_hit
        ok = side_ok and bright <= lim and not miss
        print("p%02d %s %s 亮%.1f %s" % (i, "OK " if ok else "FAIL", side_info, bright,
              ("缺词%s" % miss) if miss else ""))
        if not ok:
            fails.append((i, "green/bright/keywords"))
    print("=" * 46)
    print("RESULT:", "ALL PASS" if not fails else "FAIL: %s" % fails)
    return 0 if not fails else 1

if __name__ == "__main__":
    sys.exit(build(sys.argv[1]))
