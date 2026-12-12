#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify that a desensitized document no longer exposes applied values.

The verifier re-extracts the text layer and, when images are present, re-runs
the same local OCR fallback chain. A result can be ``pass``, ``fail`` or
``incomplete``; lack of an OCR backend is never silently reported as success.
"""
import argparse
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import detect_sensitive  # noqa: E402
import ocr_engine  # noqa: E402


def _unique(values):
    return list(dict.fromkeys(value for value in values if value))


def verify_document(
    output_path,
    detection,
    applied_text_values=None,
    applied_image_values=None,
    ocr_url="",
    ocr_backend="auto",
    ocr_min_score=0.70,
    allow_remote=False,
    device="auto",
):
    text_values = _unique(applied_text_values or [])
    image_values = _unique(applied_image_values or [])
    warnings = []
    text_residuals = []
    image_residuals = []

    text, _, fmt = detect_sensitive.read_text(output_path)
    for value in text_values:
        if value in text:
            text_residuals.append({"value": value, "reason": "原值仍存在于文本层"})

    images_present = bool(detection.get("images"))
    image_ocr_used = False
    if images_present and fmt in ("docx", "pptx", "pdf"):
        with tempfile.TemporaryDirectory(prefix="local-doc-desensitize-verify-") as img_dir:
            try:
                if fmt == "pdf":
                    images = detect_sensitive.collect_images_pdf(output_path, img_dir)
                elif fmt == "pptx":
                    images = detect_sensitive.collect_images_pptx(output_path, img_dir)
                else:
                    images = detect_sensitive.collect_images_docx(output_path, img_dir)
                _, _, lines, image_ocr_used = detect_sensitive.scan_images(
                    images,
                    ocr_url,
                    ocr_backend=ocr_backend,
                    min_score=ocr_min_score,
                    allow_remote=allow_remote,
                    device=device,
                )
            except Exception as exception:
                lines = []
                warnings.append("图片复检失败: %s" % exception)
        if not image_ocr_used:
            warnings.append("输出包含图片，但没有可用 OCR，图片复检不完整")
        else:
            seen = set()
            for line in lines:
                for value in image_values:
                    if value in line["text"]:
                        key = (value, line["img_id"])
                        if key not in seen:
                            seen.add(key)
                            image_residuals.append({
                                "value": value,
                                "image": line["img_id"],
                                "reason": "原值仍可从图片 OCR 识别",
                            })
                # Also catch any remaining deterministic high-confidence PII.
                for item in detect_sensitive.rule_scan(line["text"]):
                    key = (item["value"], line["img_id"])
                    if key not in seen:
                        seen.add(key)
                        image_residuals.append({
                            "value": item["value"],
                            "category": item["category"],
                            "image": line["img_id"],
                            "reason": "输出图片仍命中高置信规则",
                        })

    if text_residuals or image_residuals:
        status = "fail"
    elif warnings:
        status = "incomplete"
    else:
        status = "pass"
    return {
        "status": status,
        "output": os.path.abspath(output_path),
        "text_residuals": text_residuals,
        "image_residuals": image_residuals,
        "image_ocr_used": image_ocr_used,
        "ocr_engine": ocr_engine.get_backend_info(),
        "warnings": warnings,
    }


def main():
    parser = argparse.ArgumentParser(description="脱敏输出自动复检")
    parser.add_argument("output", help="脱敏后的输出文档")
    parser.add_argument("detection", help="原 detection.json")
    parser.add_argument("--include", default="", help="已处理的存疑项 ID 或 all")
    parser.add_argument("--ocr-url", default=ocr_engine.DEFAULT_OCR_URL)
    parser.add_argument(
        "--ocr-backend", choices=["auto", "openvino", "onnx", "none"],
        default=ocr_engine.DEFAULT_OCR_BACKEND,
    )
    parser.add_argument(
        "--device", choices=list(ocr_engine.DEVICE_CHOICES),
        default=ocr_engine.DEFAULT_OCR_DEVICE,
        help="OpenVINO 推理设备（auto=AUTO 优先 NPU/GPU）；仅 OpenVINO 后端生效",
    )
    parser.add_argument("--ocr-min-score", type=float, default=0.70)
    parser.add_argument("--allow-remote", action="store_true")
    parser.add_argument("-o", "--json-output")
    args = parser.parse_args()

    with open(args.detection, "r", encoding="utf-8") as file_obj:
        detection = json.load(file_obj)
    include = {item.strip() for item in args.include.split(",") if item.strip()}
    selected = list(detection.get("high_confidence", []))
    selected += [
        item for item in detection.get("uncertain", [])
        if "all" in include or item.get("id") in include
    ]
    result = verify_document(
        args.output,
        detection,
        applied_text_values=[item["value"] for item in selected if "image" not in item],
        applied_image_values=[item["value"] for item in selected if "image" in item],
        ocr_url=args.ocr_url,
        ocr_backend=args.ocr_backend,
        ocr_min_score=args.ocr_min_score,
        allow_remote=args.allow_remote,
        device=args.device,
    )
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.json_output:
        with open(args.json_output, "w", encoding="utf-8") as file_obj:
            file_obj.write(rendered + "\n")
    print(rendered)
    if result["status"] == "fail":
        raise SystemExit(1)
    if result["status"] == "incomplete":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
