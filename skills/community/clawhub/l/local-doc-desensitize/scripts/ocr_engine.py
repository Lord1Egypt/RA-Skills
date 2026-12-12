# -*- coding: utf-8 -*-
"""Local OCR abstraction with an observable fallback chain.

Default order (``DESENSITIZE_OCR_BACKEND=auto``):

1. configured localhost Client/Server endpoint;
2. modern ``rapidocr`` with the OpenVINO engine;
3. modern ``rapidocr`` with ONNX Runtime;
4. legacy ``rapidocr_openvino`` / ``rapidocr_onnxruntime`` installations;
5. no OCR. Text-layer rule processing can still continue.

Device selection (``DESENSITIZE_OCR_DEVICE`` / ``--device``) only applies to the
OpenVINO engine. ``auto`` requests OpenVINO ``AUTO``, which lets the runtime
prefer NPU/GPU when present and silently fall back to CPU; ``cpu``/``gpu``/
``npu`` request a specific device. Unsupported device requests fail fast at
engine init and are retried once with engine defaults, so a wrong ``--device``
can never block redaction.

The selected backend is exposed through :func:`get_backend_info`, so reports
record evidence instead of merely claiming that OpenVINO was used.
"""
import io
import ipaddress
import json
import os
import socket
import sys
import threading
import urllib.parse
import urllib.request
import uuid


DEFAULT_OCR_URL = os.environ.get("DESENSITIZE_OCR_URL", "")
DEFAULT_OCR_BACKEND = os.environ.get("DESENSITIZE_OCR_BACKEND", "auto").lower()
DEFAULT_OCR_DEVICE = os.environ.get("DESENSITIZE_OCR_DEVICE", "auto").lower()
DEVICE_CHOICES = ("auto", "cpu", "gpu", "npu")

# CLI alias -> OpenVINO device name. "AUTO" lets OpenVINO pick the best
# available device (NPU/GPU before CPU) without hardcoding hardware.
_OPENVINO_DEVICE_NAMES = {"auto": "AUTO", "cpu": "CPU", "gpu": "GPU", "npu": "NPU"}

_engines = {}
_engine_errors = {}
_state_lock = threading.RLock()
_inference_lock = threading.Lock()
_DEVICES_UNSET = object()
_openvino_devices_cache = _DEVICES_UNSET
_last_backend_info = {
    "available": False,
    "backend": "none",
    "openvino": False,
    "detail": "OCR has not been initialized",
    "device_requested": DEFAULT_OCR_DEVICE,
    "device": None,
    "devices_available": None,
}


def _normalize_box(box):
    """Normalize four-point and two-point boxes to ``[x0, y0, x1, y1]``."""
    if box is None:
        return None
    try:
        if isinstance(box[0], (list, tuple)) or hasattr(box[0], "__len__"):
            xs = [float(point[0]) for point in box]
            ys = [float(point[1]) for point in box]
            return [min(xs), min(ys), max(xs), max(ys)]
        return [float(box[0]), float(box[1]), float(box[2]), float(box[3])]
    except (TypeError, ValueError, IndexError):
        return None


def _openvino_device_name(device):
    """Map a CLI device alias to an OpenVINO device name; '' keeps defaults."""
    return _OPENVINO_DEVICE_NAMES.get((device or "auto").lower(), "")


def openvino_devices():
    """List devices reported by the local OpenVINO runtime.

    Returns None when OpenVINO is not importable, so callers can distinguish
    "runtime absent" from "runtime present, list empty".
    """
    global _openvino_devices_cache
    if _openvino_devices_cache is _DEVICES_UNSET:
        try:
            from openvino import Core
            _openvino_devices_cache = list(Core().available_devices)
        except Exception:
            _openvino_devices_cache = None
    return _openvino_devices_cache


def _is_loopback_url(url):
    """Return True only for an HTTP(S) URL that resolves to loopback."""
    try:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return False
        host = parsed.hostname
        if host.lower() == "localhost":
            return True
        try:
            return ipaddress.ip_address(host).is_loopback
        except ValueError:
            addresses = socket.getaddrinfo(
                host, parsed.port or 80, type=socket.SOCK_STREAM)
            return bool(addresses) and all(
                ipaddress.ip_address(item[4][0]).is_loopback
                for item in addresses
            )
    except Exception:
        return False


def _set_backend_info(backend, available, detail="", service=False,
                      device_requested="", device_used=""):
    global _last_backend_info
    _last_backend_info = {
        "available": bool(available),
        "backend": backend,
        "openvino": "openvino" in backend.lower(),
        "service": bool(service),
        "detail": detail,
        "device_requested": device_requested or DEFAULT_OCR_DEVICE,
        "device": device_used or None,
        "devices_available": openvino_devices(),
    }


def get_backend_info():
    """Return a copy of the backend used by the latest OCR call."""
    return dict(_last_backend_info)


def _http_ocr(img_bytes, url, allow_remote=False):
    if not allow_remote and not _is_loopback_url(url):
        raise ValueError(
            "OCR URL is not localhost; pass --allow-remote only with explicit consent")
    boundary = uuid.uuid4().hex
    body = io.BytesIO()
    body.write(("--%s\r\n" % boundary).encode("utf-8"))
    body.write(
        b"Content-Disposition: form-data; name=\"file\"; filename=\"img.png\"\r\n")
    body.write(b"Content-Type: image/png\r\n\r\n")
    body.write(img_bytes)
    body.write(("\r\n--%s--\r\n" % boundary).encode("utf-8"))
    req = urllib.request.Request(
        url,
        data=body.getvalue(),
        headers={"Content-Type": "multipart/form-data; boundary=%s" % boundary},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as response:
        data = json.loads(response.read().decode("utf-8"))
    results = []
    for item in data.get("results", []):
        text = (item.get("text") or "").strip()
        if text:
            results.append({
                "text": text,
                "box": _normalize_box(item.get("box")),
                "score": float(item.get("score") or 0),
            })
    engine = data.get("engine") or {}
    backend = engine.get("backend") or "localhost-service"
    _set_backend_info(
        backend, True, engine.get("detail", url), service=True)
    return results


def _backend_order(preference):
    preference = (preference or "auto").lower()
    if preference == "none":
        return []
    if preference == "onnx":
        return [
            "rapidocr-onnx", "legacy-onnx",
            "rapidocr-openvino", "legacy-openvino",
        ]
    # auto and openvino both preserve the required graceful fallback.
    return [
        "rapidocr-openvino", "rapidocr-onnx",
        "legacy-openvino", "legacy-onnx",
    ]


def _create_engine(kind, device_name=""):
    if kind.startswith("rapidocr-"):
        from rapidocr import (
            EngineType, LangDet, LangRec, ModelType, OCRVersion, RapidOCR)
        if kind == "rapidocr-openvino":
            # PP-OCRv4 mobile models are deliberately used for the OpenVINO
            # profile: they are smaller and more broadly compatible across
            # OpenVINO releases than the current PP-OCRv6 dynamic models.
            params = {
                "Det.engine_type": EngineType.OPENVINO,
                "Det.lang_type": LangDet.CH,
                "Det.model_type": ModelType.MOBILE,
                "Det.ocr_version": OCRVersion.PPOCRV4,
                "Rec.engine_type": EngineType.OPENVINO,
                "Rec.lang_type": LangRec.CH,
                "Rec.model_type": ModelType.MOBILE,
                "Rec.ocr_version": OCRVersion.PPOCRV4,
                # PP-OCRv4 angle classification is officially available on
                # ONNX Runtime, which is already bundled as the fallback.
                "Cls.engine_type": EngineType.ONNXRUNTIME,
            }
            if device_name:
                # Recent rapidocr releases accept per-engine "device" keys.
                # Unrecognized keys raise at init, and _get_engine retries
                # with engine defaults, so this can never hard-fail a run.
                params["Det.device"] = device_name
                params["Rec.device"] = device_name
            return RapidOCR(params=params)
        return RapidOCR()
    if kind == "legacy-openvino":
        from rapidocr_openvino import RapidOCR
        return RapidOCR()
    if kind == "legacy-onnx":
        from rapidocr_onnxruntime import RapidOCR
        return RapidOCR()
    raise ValueError("unknown OCR backend: %s" % kind)


def _candidate_keys(kind, device):
    """Engine cache keys to try, in order, for one backend kind.

    Only the modern rapidocr OpenVINO engine takes a device parameter; a
    device request that fails init is retried once with engine defaults.
    """
    device_name = _openvino_device_name(device)
    if device_name and kind == "rapidocr-openvino":
        return [(kind, device_name), (kind, "")]
    return [(kind, "")]


def _get_engine(preference, device="auto"):
    errors = []
    with _state_lock:
        for kind in _backend_order(preference):
            for key in _candidate_keys(kind, device):
                if key in _engines:
                    return _engines[key], kind, key[1], errors
                if key in _engine_errors:
                    errors.append("%s(device=%s): %s"
                                  % (kind, key[1] or "default", _engine_errors[key]))
                    continue
                try:
                    engine = _create_engine(kind, key[1])
                except Exception as exception:
                    message = "%s: %s" % (type(exception).__name__, exception)
                    _engine_errors[key] = message
                    errors.append("%s(device=%s): %s"
                                  % (kind, key[1] or "default", message))
                    continue
                _engines[key] = engine
                return engine, kind, key[1], errors
    return None, "none", "", errors


def _parse_engine_output(output):
    """Support both modern RapidOCROutput and legacy tuple/list APIs."""
    if hasattr(output, "txts"):
        boxes = getattr(output, "boxes", None)
        texts = getattr(output, "txts", None)
        scores = getattr(output, "scores", None)
        if boxes is None or texts is None or scores is None:
            return []
        return [
            {
                "text": str(text).strip(),
                "box": _normalize_box(box),
                "score": float(score or 0),
            }
            for box, text, score in zip(boxes, texts, scores)
            if str(text).strip()
        ]
    raw = output
    if isinstance(output, tuple) and len(output) == 2:
        raw = output[0]
    results = []
    for entry in (raw or []):
        try:
            box, text, score = entry[:3]
        except (TypeError, ValueError, IndexError):
            continue
        text = (text or "").strip()
        if text:
            results.append({
                "text": text,
                "box": _normalize_box(box),
                "score": float(score or 0),
            })
    return results


def _local_ocr(img_bytes, backend="auto", device=DEFAULT_OCR_DEVICE):
    requested = _openvino_device_name(device)
    engine, kind, device_used, errors = _get_engine(backend, device)
    if engine is None:
        _set_backend_info(
            "none", False, "; ".join(errors) or "no OCR package installed",
            device_requested=requested)
        return None
    try:
        # RapidOCR/OpenVINO objects are treated as non-thread-safe. The server can
        # accept concurrent requests while inference is serialized safely.
        with _inference_lock:
            output = engine(img_bytes)
        results = _parse_engine_output(output)
    except Exception as exception:
        _set_backend_info(
            kind, False, "%s: %s" % (type(exception).__name__, exception),
            device_requested=requested, device_used=device_used or None)
        print("[警告] OCR 引擎推理失败: %s" % exception, file=sys.stderr)
        return []
    if kind == "rapidocr-openvino" and not results:
        # Some OpenVINO/model/device combinations can initialize successfully yet
        # return an empty detection on an image that ONNX handles. In auto mode,
        # a second local pass favors coverage over benchmark optics.
        fallback_engine, fallback_kind, _, fallback_errors = _get_engine("onnx")
        if fallback_engine is not None and fallback_kind != kind:
            try:
                with _inference_lock:
                    fallback_output = fallback_engine(img_bytes)
                fallback_results = _parse_engine_output(fallback_output)
            except Exception as exception:
                fallback_errors.append("inference: %s" % exception)
            else:
                if fallback_results:
                    _set_backend_info(
                        fallback_kind,
                        True,
                        "OpenVINO returned no lines; ONNX quality fallback recovered %d lines"
                        % len(fallback_results),
                        device_requested=requested,
                    )
                    return fallback_results
    detail = "selected after fallback" if errors else "selected directly"
    if errors:
        detail += "; unavailable before it: " + "; ".join(errors)
    _set_backend_info(
        kind, True, detail,
        device_requested=requested, device_used=device_used or None)
    return results


def ocr_image(
    img_bytes,
    ocr_url=DEFAULT_OCR_URL,
    backend=DEFAULT_OCR_BACKEND,
    allow_remote=False,
    device=DEFAULT_OCR_DEVICE,
):
    """OCR one image, returning rows or ``None`` when no backend is available.

    ``device`` only affects local OpenVINO engines; in Client/Server mode the
    device is chosen where the server runs (see ``ocr_server.py --device``).
    """
    if ocr_url:
        try:
            return _http_ocr(
                img_bytes, ocr_url, allow_remote=allow_remote)
        except Exception as exception:
            print(
                "[警告] OCR 服务不可用（%s），尝试本地引擎。" % exception,
                file=sys.stderr,
            )
    return _local_ocr(img_bytes, backend=backend, device=device)
