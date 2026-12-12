# Third-party notices

## RapidOCR / PP-OCRv4

The bundled `wheels/rapidocr_openvino-1.4.4-py3-none-any.whl` and the extracted `vendor/rapidocr_openvino` package are from RapidAI/RapidOCR and include PP-OCRv4 detection, recognition, and classification ONNX models.

- Source: https://github.com/RapidAI/RapidOCR
- Package: `rapidocr-openvino` 1.4.4
- License: Apache-2.0
- Local modification: `vendor/rapidocr_openvino/utils/infer_engine.py` uses the OpenVINO `AUTO` device and reports execution devices, with CPU fallback.

## Runtime dependencies

The skill installs OpenVINO 2025.4.1, OpenCV, Pillow, PyMuPDF, NumPy, Shapely, PyYAML, pyclipper, tqdm, six, and regex according to `requirements.txt`. Each dependency retains its upstream license.
