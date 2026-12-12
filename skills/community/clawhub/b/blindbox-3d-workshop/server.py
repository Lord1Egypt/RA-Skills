# -*- coding: utf-8 -*-
"""blindbox-3d-workshop 模型服务（Server 端）。

职责：
1. 常驻进程，懒加载三个本地模型（Hunyuan3D-2mini / Kokoro / U2Netp），
   状态机管理 LOADING/READY/BUSY/DEGRADED；
2. 通过 Windows 命名管道接收 Agent 宿主（WorkBuddy / Qoder / TRAE Work）指令；
3. 协议为纯 JSON，天然宿主无关。

开盒流水线（open）：
  基因引擎抽卡 -> 角色 DNA -> [草图模式: U2Net 抠图] ->
  Hunyuan3D-2mini 生 GLB -> Kokoro 合成自我介绍 ->
  渲染 showcase.html -> 收藏架落库
"""

from __future__ import annotations

import datetime
import json
import os
import sys
import threading
import time
import traceback
from multiprocessing.connection import Listener

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from forge import PIPE_NAME, AUTH_KEY, __version__  # noqa: E402
from forge import gene_engine, dna, report  # noqa: E402
from forge.collection import Collection  # noqa: E402

MODELS_DIR = os.environ.get("BLINDBOX_MODELS_DIR", os.path.join(ROOT, "models"))
OUTPUT_DIR = os.environ.get("BLINDBOX_OUTPUT_DIR", os.path.join(ROOT, "output"))
COLLECTION_PATH = os.path.join(OUTPUT_DIR, "collection.json")


class _LazyEngines:
    """三个引擎全部懒加载：不开盒不占内存。"""

    def __init__(self):
        from forge.hunyuan3d import Hunyuan3DEngine
        from forge.tts import KokoroOpenVINOEngine
        from forge.segment import U2NetSegmenter
        self.hunyuan = Hunyuan3DEngine(
            repo_dir=os.path.join(MODELS_DIR, "Hunyuan3D-2mini"),
            model_dir=os.path.join(MODELS_DIR, "Hunyuan3D-2mini"),
        )
        self.tts = KokoroOpenVINOEngine(model_dir=os.path.join(MODELS_DIR, "kokoro"))
        self.segment = U2NetSegmenter(
            model_path=os.path.join(MODELS_DIR, "u2net", "u2netp.onnx"))

    def ready_hint(self) -> str:
        missing = []
        if not os.path.isdir(os.path.join(MODELS_DIR, "Hunyuan3D-2mini")):
            missing.append("Hunyuan3D-2mini")
        if not os.path.isfile(os.path.join(MODELS_DIR, "kokoro", "kokoro-v1.1-zh.onnx")):
            missing.append("Kokoro-82M")
        return "、".join(missing)


ENGINES = None  # 首条指令到达时初始化（避免 import torch 拖慢启动）
_collection: Collection | None = None


def collection() -> Collection:
    global _collection
    if _collection is None:
        _collection = Collection(COLLECTION_PATH)
    return _collection


class ServerState:
    def __init__(self):
        self.lock = threading.Lock()
        self.state = "ready"  # 模型全部懒加载，模块就绪即可服务（loading 仅在 BUSY 切换时出现）

    def set(self, s: str):
        with self.lock:
            self.state = s

    def get(self) -> str:
        with self.lock:
            return self.state


STATE = ServerState()


def _engines():
    global ENGINES
    if ENGINES is None:
        ENGINES = _LazyEngines()
    return ENGINES


def handle_status() -> dict:
    try:
        eng = _engines()
        missing = eng.ready_hint()
    except Exception as e:  # noqa: BLE001
        return {"ok": True, "version": __version__, "state": "ready",
                "models": {"error": str(e)}, "pipe": PIPE_NAME}
    return {
        "ok": True,
        "version": __version__,
        "state": STATE.get(),
        "models": {
            "hunyuan3d": eng.hunyuan.state(),
            "tts": eng.tts.state(),
            "segment": eng.segment.state(),
        },
        "models_missing": missing if missing else "none（全部就绪）",
        "themes": {k: v["label"] for k, v in gene_engine.THEMES.items()},
        "output_dir": OUTPUT_DIR,
        "pipe": PIPE_NAME,
    }


def _new_box_dir(theme_label: str, name: str) -> str:
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    safe = "".join(c for c in f"{theme_label}-{name}" if c.isalnum() or c in "-_")[:40]
    d = os.path.join(OUTPUT_DIR, f"{stamp}-{safe}")
    os.makedirs(d, exist_ok=True)
    return d


def handle_open(req: dict) -> dict:
    theme = str(req.get("theme", "pet"))
    rarity = req.get("rarity") or None
    seed = req.get("seed")
    if isinstance(seed, str) and seed.isdigit():
        seed = int(seed)
    sketch = req.get("sketch") or None

    # ---- 1. 抽卡：基因引擎 ----
    genes = gene_engine.draw_genes(theme, seed=seed, rarity=rarity)
    character = dna.generate_dna(genes)
    params = gene_engine.generation_params(genes.rarity)

    box_dir = _new_box_dir(genes.theme_label, character["name"])
    glb_name, audio_name = "model.glb", "intro.wav"
    record = {
        **character,
        "theme": genes.theme,
        "theme_label": genes.theme_label,
        "prompt": genes.prompt,
        "seed": genes.seed,
        "subject": genes.subject,
        "sketch_mode": bool(sketch),
        "gen_params": params,
        "box_dir": box_dir,
        "glb_name": glb_name,
        "audio_name": audio_name,
        "elapsed_text": "-",
    }

    # ---- 2. preview 模式：只抽卡不开模型（秒回，供测试/预览）----
    if req.get("preview"):
        record["preview_only"] = True
        html_path = report.render_showcase(record, os.path.join(box_dir, "showcase.html"))
        collection().add({k: v for k, v in record.items() if k != "story"})
        return {"ok": True, "preview": True, "character": record, "showcase_html": html_path}

    STATE.set("busy")
    t0 = time.time()
    try:
        eng = _engines()
        missing = eng.ready_hint()
        if missing:
            return {"ok": False, "error": f"模型未就绪（缺 {missing}），请先执行 setup 命令下载模型",
                    "hint": "run.ps1 -Command setup"}

        # ---- 3. 草图模式：U2Net 抠图预处理 ----
        image_for_3d = None
        if sketch:
            if not os.path.isfile(sketch):
                return {"ok": False, "error": f"草图文件不存在: {sketch}"}
            cutout = os.path.join(box_dir, "sketch-cutout.png")
            eng.segment.remove_background(sketch, cutout)
            image_for_3d = cutout
            record["sketch_cutout"] = "sketch-cutout.png"

        # ---- 4. Hunyuan3D-2mini 生成 GLB ----
        glb_path = os.path.join(box_dir, glb_name)
        eng.hunyuan.generate(
            prompt=genes.prompt if not image_for_3d else None,
            image=image_for_3d,
            steps=params["steps"],
            octree_resolution=params["octree"],
            texture=params["texture"],
            out_glb=glb_path,
        )

        # ---- 5. Kokoro 合成自我介绍 ----
        audio_path, duration = eng.tts.synthesize(
            character["intro"], voice=character["voice"],
            out_wav=os.path.join(box_dir, audio_name))
        record["audio_seconds"] = round(duration, 1)

        # ---- 6. 渲染 showcase + 收藏落库 ----
        elapsed = time.time() - t0
        record["elapsed_text"] = f"{elapsed:.0f}s（3D {params['steps']} 步" \
            f"{' + 纹理' if params['texture'] else ''} + TTS）"
        html_path = report.render_showcase(record, os.path.join(box_dir, "showcase.html"))
        collection().add({k: v for k, v in record.items() if k != "story"})

        return {
            "ok": True,
            "character": record,
            "glb": glb_path,
            "audio": audio_path,
            "showcase_html": html_path,
            "elapsed_sec": round(elapsed, 1),
            "collection": collection().summary(),
        }
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        return {"ok": False, "error": str(e),
                "character": record}
    finally:
        STATE.set("ready")


def handle_collection() -> dict:
    return {"ok": True, "collection": collection().summary(),
            "items": collection().items()[-50:]}


def dispatch(req: dict) -> dict:
    action = str(req.get("action", "")).lower()
    if action == "status":
        return handle_status()
    if action == "open":
        return handle_open(req)
    if action == "collection":
        return handle_collection()
    if action == "shutdown":
        return {"ok": True, "bye": True}
    return {"ok": False, "error": f"unknown action: {action}"}


def main():
    print(f"[blindbox-server] v{__version__} pipe={PIPE_NAME}", flush=True)
    print(f"[blindbox-server] models_dir={MODELS_DIR}", flush=True)
    print(f"[blindbox-server] output_dir={OUTPUT_DIR}", flush=True)

    listener = Listener(PIPE_NAME, authkey=AUTH_KEY)
    STATE.set("ready")
    print("[blindbox-server] READY（模型懒加载，首次开盒时加载），等待宿主指令...", flush=True)
    while True:
        conn = listener.accept()
        try:
            req = conn.recv()
            resp = dispatch(req)
            conn.send(resp)
            if req.get("action") == "shutdown":
                print("[blindbox-server] shutdown", flush=True)
                break
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            try:
                conn.send({"ok": False, "error": "internal error, see server log"})
            except Exception:  # noqa: BLE001
                pass
        finally:
            conn.close()


if __name__ == "__main__":
    main()
