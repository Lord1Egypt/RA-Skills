#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Print local runtime capabilities in a machine-readable form."""
import argparse
import importlib.util
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ocr_engine  # noqa: E402


def _installed(module):
    return importlib.util.find_spec(module) is not None


def main():
    parser = argparse.ArgumentParser(description="local-doc-desensitize 环境诊断")
    parser.add_argument("--probe", action="store_true", help="实际初始化并调用 OCR")
    parser.add_argument(
        "--backend", choices=["auto", "openvino", "onnx", "none"],
        default=ocr_engine.DEFAULT_OCR_BACKEND,
    )
    parser.add_argument(
        "--device", choices=list(ocr_engine.DEVICE_CHOICES),
        default=ocr_engine.DEFAULT_OCR_DEVICE,
        help="OpenVINO 推理设备：auto=AUTO 优先 NPU/GPU；仅 OpenVINO 后端生效",
    )
    args = parser.parse_args()
    packages = {
        name: _installed(name)
        for name in (
            "docx", "pptx", "pymupdf", "PIL", "rapidocr",
            "openvino", "onnxruntime", "rapidocr_openvino",
            "rapidocr_onnxruntime",
        )
    }
    probe = None
    if args.probe:
        # Tiny valid PNG; no text is expected, but model initialization is real.
        from apply_mask import make_black_png
        result = ocr_engine.ocr_image(
            make_black_png(), ocr_url="", backend=args.backend,
            device=args.device)
        probe = {
            "call_completed": result is not None,
            "recognized_lines": len(result or []),
            "engine": ocr_engine.get_backend_info(),
        }
    output = {
        "skill": "local-doc-desensitize",
        "python": sys.version.split()[0],
        "packages": packages,
        "profiles": {
            "openvino_ready": packages["rapidocr"] and packages["openvino"],
            "onnx_fallback_ready": packages["rapidocr"] and packages["onnxruntime"],
            "text_only_ready": True,
        },
        "openvino_devices": ocr_engine.openvino_devices(),
        "device_requested": args.device,
        "probe": probe,
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
