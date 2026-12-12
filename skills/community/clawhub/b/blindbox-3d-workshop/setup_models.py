# -*- coding: utf-8 -*-
"""模型一键部署脚本：全部走国内可达源，无人值守。

下载清单（默认到 models/，可用 BLINDBOX_MODELS_DIR 环境变量覆盖，
建议指向 D 盘等大空间分区）：

| 模型 | 大小 | 来源 | 用途 |
|---|---|---|---|
| Hunyuan3D-2mini | ~6GB | 魔搭 Tencent-Hunyuan/Hunyuan3D-2mini | 3D 生成（含 hy3dgen 代码包与权重）|
| kokoro-v1.1-zh.onnx | ~330MB | kokoro-onnx 发布件 / hf-mirror | TTS 语音合成 |
| voices-v1.1-zh.bin | ~1MB | 同上 | 音色向量库 |
| u2netp.onnx | ~4.7MB | rembg 发布件 | 草图模式主体分割 |

用法：python setup_models.py [--models-dir D:\\models] [--skip-3d] [--skip-tts] [--skip-seg]
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MODELS_DIR = os.environ.get("BLINDBOX_MODELS_DIR", os.path.join(ROOT, "models"))

# kokoro-onnx 官方发布件（GitHub）与 hf-mirror 双源
KOKORO_SOURCES = [
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files/{name}",
    "https://hf-mirror.com/thewh1teagle/kokoro-onnx/resolve/main/{name}",
]
KOKORO_FILES = ["kokoro-v1.1-zh.onnx", "voices-v1.1-zh.bin"]

U2NETP_SOURCES = [
    "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx",
    "https://hf-mirror.com/Indentum/u2netp-onnx/resolve/main/u2netp.onnx",
]


def log(msg: str):
    print(f"[setup] {msg}", flush=True)


def download(url: str, dest: str, retries: int = 3) -> bool:
    """断点续传下载（Range 续传），失败自动换下一个源由调用方处理。"""
    import urllib.request

    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".part"
    for attempt in range(1, retries + 1):
        try:
            existing = os.path.getsize(tmp) if os.path.isfile(tmp) else 0
            headers = {"User-Agent": "blindbox-3d-workshop/0.1"}
            if existing:
                headers["Range"] = f"bytes={existing}-"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "ab") as f:
                total = r.headers.get("Content-Length")
                total = int(total) + existing if total else None
                done = existing
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
                    done += len(chunk)
                    if total:
                        pct = done * 100 // total
                        print(f"\r[setup]   {os.path.basename(dest)} {pct}% "
                              f"({done//1048576}MB/{total//1048576}MB)", end="", flush=True)
            print()
            if os.path.getsize(tmp) > 0:
                os.replace(tmp, dest)
                return True
        except Exception as e:  # noqa: BLE001
            print(f"\n[setup]   attempt {attempt} failed: {e}", flush=True)
            # 416 Range Not Satisfiable：文件其实已完整
            if "416" in str(e) and os.path.isfile(tmp):
                os.replace(tmp, dest)
                return True
    return False


def download_multi(sources: list[str], dest: str) -> bool:
    for src in sources:
        url = src.format(name=os.path.basename(dest)) if "{name}" in src else src
        log(f"下载 {os.path.basename(dest)} <- {url}")
        if download(url, dest):
            return True
        log("  当前源失败，切换下一个源...")
    return False


def setup_3d(models_dir: str) -> bool:
    dest = os.path.join(models_dir, "Hunyuan3D-2mini")
    if os.path.isdir(dest) and os.listdir(dest):
        log(f"Hunyuan3D-2mini 已存在，跳过（{dest}）")
    else:
        log("从魔搭下载 Hunyuan3D-2mini（约 6GB，含 hy3dgen 代码与权重，请耐心等待）...")
        try:
            from modelscope import snapshot_download
            snapshot_download("Tencent-Hunyuan/Hunyuan3D-2mini", local_dir=dest)
        except Exception as e:  # noqa: BLE001
            log(f"魔搭下载失败: {e}")
            return False

    # 安装 hy3dgen 依赖（torch 已在 requirements.txt 装过，此处补齐其余）
    req = os.path.join(dest, "requirements.txt")
    if os.path.isfile(req):
        log("安装 hy3dgen 依赖（若报错请参考仓库 README 手动安装）...")
        os.system(f'"{sys.executable}" -m pip install -r "{req}" -q')
    return True


def setup_tts(models_dir: str) -> bool:
    dest_dir = os.path.join(models_dir, "kokoro")
    ok = True
    for name in KOKORO_FILES:
        dest = os.path.join(dest_dir, name)
        if os.path.isfile(dest) and os.path.getsize(dest) > 1_000_000:
            log(f"{name} 已存在，跳过")
            continue
        if not download_multi(KOKORO_SOURCES, dest):
            log(f"{name} 下载失败，请手动下载到 {dest}")
            ok = False
    return ok


def setup_seg(models_dir: str) -> bool:
    dest = os.path.join(models_dir, "u2net", "u2netp.onnx")
    if os.path.isfile(dest) and os.path.getsize(dest) > 1_000_000:
        log("u2netp.onnx 已存在，跳过")
        return True
    return download_multi(U2NETP_SOURCES, dest)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models-dir", default=DEFAULT_MODELS_DIR)
    ap.add_argument("--skip-3d", action="store_true")
    ap.add_argument("--skip-tts", action="store_true")
    ap.add_argument("--skip-seg", action="store_true")
    args = ap.parse_args()

    log(f"模型目录: {args.models_dir}")
    os.makedirs(args.models_dir, exist_ok=True)

    results = {}
    if not args.skip_3d:
        results["hunyuan3d"] = setup_3d(args.models_dir)
    if not args.skip_tts:
        results["kokoro"] = setup_tts(args.models_dir)
    if not args.skip_seg:
        results["u2netp"] = setup_seg(args.models_dir)

    print()
    log("==== 部署结果 ====")
    for k, v in results.items():
        log(f"  {k}: {'OK' if v else 'FAILED'}")
    if all(results.values()):
        log("全部就绪！现在可以开盒了：run.ps1 -Command open -Theme cyberpunk")


if __name__ == "__main__":
    main()
