#!/usr/bin/env python3
"""把图片直传到 create_image_upload 返回的一次性 upload_url。

用法：python3 scripts/upload_image.py <upload_url> <image-file>
只用标准库。成功时原样打印服务端 JSON（封面含 media_id，正文图含 mmbiz URL）。
upload_url 10 分钟有效、只能用一次，失败不要原样重试同一地址，重新申请。
"""
import mimetypes
import sys
import urllib.request
import uuid
from pathlib import Path


def main():
    if len(sys.argv) != 3:
        print("用法: python3 scripts/upload_image.py <upload_url> <image-file>")
        return 2
    url, path = sys.argv[1], Path(sys.argv[2])
    if not url.startswith("https://"):
        print("upload_url 应该是 https 地址，检查是不是复制错了")
        return 2
    if not path.is_file():
        print(f"找不到图片文件: {path}")
        return 2
    if path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".bmp", ".gif"}:
        print(f"不支持的图片格式 {path.suffix}：正文图只收 jpg/png，封面收 bmp/png/jpg/gif，先转格式再传")
        return 2
    boundary = uuid.uuid4().hex
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="media"; filename="image{path.suffix.lower()}"\r\n'
        f"Content-Type: {mime}\r\n\r\n"
    ).encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            print(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        print(f"直传失败 HTTP {e.code}: {e.read().decode('utf-8', 'replace')}")
        print("地址可能已过期或已用过，重新调用 create_image_upload 申请")
        return 1
    except OSError as e:
        print(f"直传失败: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
