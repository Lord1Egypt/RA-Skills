"""视频源错误归因：把「打不开 / 读不到」翻译成具体原因与排查建议。

背景
----
OpenCV 打开 RTSP 失败时只给一个 bool（False），日志里再写「读取失败」，
用户无从判断是地址错、密码错、网络不通还是摄像头离线。本模块在失败路径
上做一次轻量归因（解析地址 + 一次 TCP 探测），输出可直接照做的建议。

同时提供 mask_source()：日志 / API 状态里的地址先隐藏凭据（user:pass@），
避免密码经 /status 接口或日志泄露。
"""
from __future__ import annotations

import os
import re
import socket
from urllib.parse import urlparse

# 地址中的用户凭据段（scheme://user:pass@host），统一替换为 ***
_CREDENTIAL_RE = re.compile(r"://[^/@\s]+@")

# 各协议的默认端口（探测用）
_DEFAULT_PORTS = {
    "rtsp": 554,
    "rtsps": 322,
    "rtmp": 1935,
    "http": 80,
    "https": 443,
}

_PROBE_TIMEOUT_SEC = 3.0


def mask_source(source) -> str:
    """隐藏视频源地址中的用户名/密码后再用于日志与错误提示。"""
    return _CREDENTIAL_RE.sub("://***@", str(source))


def describe_source_problem(source, detail: str = "") -> str:
    """根据视频源类型给出失败原因推断与排查建议（多行文本，已脱敏）。

    Parameters
    ----------
    source : str | int
        rtsp/rtmp/http(s) 地址、本地文件路径或摄像头索引。
    detail : str
        OpenCV/FFMPEG 的原始报错文本（可为空），会脱敏后附加到输出结尾。
    """
    if isinstance(source, int) or (isinstance(source, str) and source.strip().isdigit()):
        return "\n".join([
            f"无法打开本地摄像头（索引 {source}）。",
            "常见原因：设备不存在、被其他程序占用（浏览器/会议软件），或权限不足。",
            "建议：换一个索引（0/1/2...）重试，或先关闭占用摄像头的程序。",
        ])

    text = str(source)
    if "://" not in text:
        if not os.path.exists(text):
            return "\n".join([
                f"视频文件不存在: {mask_source(text)}",
                "相对路径以 scripts/ 目录为基准，请确认文件名与扩展名。",
            ])
        return "\n".join([
            f"视频文件读取失败: {mask_source(text)}",
            "可能原因：文件损坏、编码不受支持（建议 H.264/MJPEG 的 mp4/avi），或已播放到结尾。",
        ])

    parsed = urlparse(text)
    scheme = parsed.scheme.lower()
    if scheme not in _DEFAULT_PORTS:
        return "\n".join([
            f"不支持的视频源协议: {scheme}://",
            "支持: rtsp / rtsps / rtmp / http(s) 地址，或本地文件 / 摄像头索引。",
        ])

    host = parsed.hostname or ""
    if not host:
        return "\n".join([
            f"地址缺少主机名: {mask_source(text)}",
            "正确格式示例：rtsp://用户名:密码@主机:554/流路径",
        ])

    port = parsed.port or _DEFAULT_PORTS[scheme]

    # 第一步：域名解析
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        return "\n".join([
            f"域名解析失败: {host}（{exc}）",
            "请检查地址拼写、本机 DNS 与网络连接；内网设备建议直接用 IP。",
        ])

    # 第二步：TCP 连通性探测（3 秒超时）
    family, socktype, proto, _, sockaddr = infos[0]
    try:
        with socket.socket(family, socktype, proto) as sock:
            sock.settimeout(_PROBE_TIMEOUT_SEC)
            sock.connect(sockaddr)
    except socket.timeout:
        return "\n".join([
            f"网络连接超时: {host}:{port}（{_PROBE_TIMEOUT_SEC:.0f} 秒内无响应）",
            "常见原因：与本机不在同一网段、防火墙拦截、VPN/代理干扰、摄像头离线。",
        ])
    except OSError as exc:
        return "\n".join([
            f"连接被拒绝或失败: {host}:{port}（{exc}）",
            "主机可达但端口未监听：请确认 RTSP 服务已开启、端口正确（默认 554）。",
        ])

    # 端口开放但流打不开（FFMPEG 层面失败）
    lines = [
        f"网络可达（{host}:{port} 端口已开放），但视频流仍打不开。",
        "常见原因：",
        "  1) 流路径不对（各家不同，如 /stream1、/h264/ch1/main/av_stream）；",
        "  2) 用户名/密码错误；",
        "  3) 摄像头并发连接数已满（先关掉其他播放器/客户端）；",
        "  4) 摄像头要求 TCP 传输（可设置环境变量 OPENCV_FFMPEG_CAPTURE_OPTIONS 为",
        "     rtsp_transport;tcp|timeout;5000000 后重试）。",
    ]
    if detail:
        lines.append(f"原始报错: {mask_source(detail)}")
    return "\n".join(lines)
