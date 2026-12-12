#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ocr_server.py — 本地 OCR Client/Server 服务（比赛推荐部署方式）

用法：
    python ocr_server.py [--host 127.0.0.1] [--port 8300]

启动后，检测脚本通过环境变量接入：
    set DESENSITIZE_OCR_URL=http://localhost:8300
    python detect_sensitive.py <文档> ...

协议（仅标准库实现，无第三方 HTTP 依赖）：
    POST 任意路径，multipart/form-data，字段名 file（图片二进制）
    响应 JSON：{"results": [{"text": "...", "box": [x0,y0,x1,y1], "score": 0.9}]}

OCR 引擎仍走 ocr_engine 的本地降级链（OpenVINO 优先，ONNX 回退），
服务与推理全部运行在本机，不出网。
"""
import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import ocr_engine


class Handler(BaseHTTPRequestHandler):

    max_request_bytes = 20 * 1024 * 1024
    ocr_backend = "auto"
    ocr_device = "auto"

    def do_GET(self):
        # 健康检查，便于 Agent 工具探活
        self._send(200, {
            "status": "ok", "service": "ocr",
            "configured_backend": self.ocr_backend,
            "configured_device": self.ocr_device,
            "openvino_devices": ocr_engine.openvino_devices(),
            "engine": ocr_engine.get_backend_info(),
        })

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = 0
        if length <= 0 or length > self.max_request_bytes:
            self._send(413, {
                "error": "请求大小无效或超过限制",
                "max_bytes": self.max_request_bytes,
            })
            return
        body = self.rfile.read(length)
        img = self._extract_file(body, self.headers.get("Content-Type", ""))
        if img is None:
            self._send(400, {"error": "缺少 multipart 文件字段 file"})
            return
        results = ocr_engine.ocr_image(
            img, ocr_url="", backend=self.ocr_backend,
            device=self.ocr_device)  # 服务端强制走本地引擎
        if results is None:
            self._send(503, {"error": "本机未安装 OCR 引擎（rapidocr_openvino / rapidocr_onnxruntime）"})
            return
        self._send(200, {
            "results": results,
            "engine": ocr_engine.get_backend_info(),
        })

    @staticmethod
    def _extract_file(body, content_type):
        if "boundary=" not in content_type:
            return None
        boundary = content_type.split("boundary=", 1)[1].strip().strip('"')
        for part in body.split(b"--" + boundary.encode("ascii")):
            if b"filename=" not in part:
                continue
            sep = part.find(b"\r\n\r\n")
            if sep < 0:
                continue
            payload = part[sep + 4:]
            if payload.endswith(b"\r\n"):
                payload = payload[:-2]
            return payload
        return None

    def _send(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        sys.stderr.write("[ocr_server] %s\n" % (fmt % args))


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="本地 OCR Client/Server 服务")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8300)
    ap.add_argument(
        "--backend", choices=["auto", "openvino", "onnx", "none"],
        default=ocr_engine.DEFAULT_OCR_BACKEND,
        help="auto/openvino 优先 OpenVINO 并回退；onnx 优先通用 CPU",
    )
    ap.add_argument(
        "--device", choices=list(ocr_engine.DEVICE_CHOICES),
        default=ocr_engine.DEFAULT_OCR_DEVICE,
        help="OpenVINO 推理设备：auto=AUTO（优先 NPU/GPU 再回退 CPU）；"
             "仅 OpenVINO 后端生效，失败自动回退默认设备",
    )
    ap.add_argument(
        "--max-request-mb", type=int, default=20,
        help="单张图片请求大小上限（MB）",
    )
    args = ap.parse_args()

    Handler.ocr_backend = args.backend
    Handler.ocr_device = args.device
    Handler.max_request_bytes = max(1, args.max_request_mb) * 1024 * 1024

    # 模型懒加载：首次请求时才初始化引擎，启动与探活保持轻快
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print("OCR 服务已启动: http://%s:%d （Client/Server 模式，后端偏好: %s，设备: %s）"
          % (args.host, args.port, args.backend, args.device))
    devices = ocr_engine.openvino_devices()
    if devices:
        print("OpenVINO 可用设备: %s" % ", ".join(devices))
    print("客户端接入: set DESENSITIZE_OCR_URL=http://%s:%d" % (args.host, args.port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
