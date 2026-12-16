#!/usr/bin/env python3
"""Preview one Xiaohongshu note locally. Submission requires the matching preview digest."""

import argparse
import contextlib
import glob
import hashlib
import hmac
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

MAX_VIDEO_BYTES = 5 * 1024 * 1024  # xhs 0.2.13 upload_file does not support larger videos.


def parse_cookie(cookie_string: str) -> dict:
    return {
        key.strip(): value.strip()
        for item in cookie_string.split(";")
        for key, sep, value in [item.partition("=")]
        if sep
    }


def load_cookie() -> str:
    cookie = os.getenv("XHS_COOKIE", "")
    if not cookie:
        raise ValueError("未找到 XHS_COOKIE，请在受控环境中配置，勿粘贴到对话中")
    fields = parse_cookie(cookie)
    if not fields.get("a1") or not fields.get("web_session") or "\n" in cookie or "\r" in cookie:
        raise ValueError("XHS_COOKIE 不完整，请在本地检查登录状态")
    return cookie


def local_file(filename: str, kind: str) -> Path:
    path = Path(filename)
    if path.is_symlink() or not path.is_file() or not path.stat().st_size:
        raise ValueError(f"{kind}必须是非空的本地普通文件，不能是符号链接")
    return path.resolve()


def validate_image(filename: str) -> str:
    path = local_file(filename, "图片")
    with path.open("rb") as source:
        head = source.read(32)
    extension = path.suffix.lower()
    if extension == ".png" and head.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR") and len(head) >= 24:
        return str(path)
    if extension in {".jpg", ".jpeg"} and head.startswith(b"\xff\xd8\xff") and len(head) >= 12:
        return str(path)
    if extension == ".webp" and head[:4] == b"RIFF" and head[8:12] == b"WEBP" and len(head) >= 20:
        return str(path)
    raise ValueError("图片或封面必须是扩展名与文件头一致的 PNG、JPEG 或 WebP")


def validate_video(filename: str) -> str:
    path = local_file(filename, "视频")
    if path.suffix.lower() != ".mp4":
        raise ValueError("仅支持 MP4 视频")
    if path.stat().st_size > MAX_VIDEO_BYTES:
        raise ValueError("xhs 0.2.13 仅支持不超过 5 MiB 的 MP4，请提供较小的文件")

    # Check the top-level container, not arbitrary occurrences inside media data.
    data = path.read_bytes()
    offset = 0
    boxes = set()
    while offset + 8 <= len(data):
        size = int.from_bytes(data[offset : offset + 4], "big")
        kind = data[offset + 4 : offset + 8]
        header = 8
        if size == 1:
            size = int.from_bytes(data[offset + 8 : offset + 16], "big")
            header = 16
        elif size == 0:
            size = len(data) - offset
        if size < header or offset + size > len(data):
            raise ValueError("MP4 容器长度异常，请检查视频文件")
        if size > header:
            boxes.add(kind)
        offset += size
    if offset != len(data) or not {b"ftyp", b"moov", b"mdat"} <= boxes:
        raise ValueError("未检测到完整的 MP4 容器，请检查视频文件")
    return str(path)


def natural_sort_key(filename: str):
    name = Path(filename).name.lower()
    return (Path(name).stem != "cover", [int(s) if s.isdigit() else s for s in re.split(r"(\d+)", name)])


def load_images(images: list, pattern: str | None, required: int | None) -> list:
    paths = sorted(glob.glob(pattern), key=natural_sort_key) if pattern is not None else images
    if not 1 <= len(paths) <= 9:
        raise ValueError("图文笔记需要 1–9 张图片")
    if required is not None and len(paths) != required:
        raise ValueError(f"图片数量不符合要求，期望 {required}，实际 {len(paths)}")
    valid = [validate_image(path) for path in paths]
    files = [os.stat(path) for path in valid]
    if len({(s.st_dev, s.st_ino) for s in files}) != len(valid):
        raise ValueError("图片路径重复，请检查上传顺序")
    return valid


def preview_digest(note: dict) -> str:
    """Bind consent to the text, file paths, bytes, order, audience and local schedule."""
    data = json.dumps(note, sort_keys=True, ensure_ascii=False).encode("utf-8")
    digest = hashlib.sha256(data)
    paths = note.get("images", []) or [note["video_path"], note["cover_path"]]
    for filename in paths:
        if filename:
            with open(filename, "rb") as source:
                digest.update(hashlib.file_digest(source, "sha256").digest())
    return digest.hexdigest()


def parse_args():
    parser = argparse.ArgumentParser(description="预览或在明确授权后提交一条小红书笔记", allow_abbrev=False)
    parser.add_argument("--title", "-t", required=True, help="标题（1–20 字）")
    desc = parser.add_mutually_exclusive_group()
    desc.add_argument("--desc", "-d", default="", help="正文（含标签最多 1000 字）")
    desc.add_argument("--desc-file", help="UTF-8 正文文件")
    media = parser.add_mutually_exclusive_group(required=True)
    media.add_argument("--images", "-i", nargs="+", help="图片路径，按给定顺序上传")
    media.add_argument("--images-glob", help="匹配图片，cover 优先，其余按文件名自然排序")
    media.add_argument("--video", "-v", help="本地 MP4，最大 5 MiB")
    parser.add_argument("--cover", help="视频封面，未指定时由平台尝试提取首帧")
    parser.add_argument("--video-wait-time", type=int, help="视频首帧轮询间隔秒数，默认 3")
    parser.add_argument("--require-image-count", type=int, help="要求图片数量完全匹配")
    visibility = parser.add_mutually_exclusive_group()
    visibility.add_argument("--private", dest="private", action="store_true", help="私密笔记（默认）")
    visibility.add_argument("--public", dest="private", action="store_false", help="公开笔记，需明确授权")
    parser.set_defaults(private=True)
    parser.add_argument("--post-time", help="本机时区的未来时间，YYYY-MM-DD HH:MM:SS")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--dry-run", action="store_true", help="仅本地预览，不读取 Cookie（默认）")
    action.add_argument("--confirm-publish", metavar="SHA256", help="明确授权后使用本次预览摘要提交")
    parser.add_argument("--debug-json", help="仅保存已提交笔记的最小回执，新文件，不覆盖")
    args = parser.parse_args()
    if args.video is None and (args.cover is not None or args.video_wait_time is not None):
        parser.error("--cover 和 --video-wait-time 只能与 --video 一起使用")
    if args.video is not None and args.require_image_count is not None:
        parser.error("--require-image-count 不能用于视频笔记")
    if args.video_wait_time is not None and args.video_wait_time < 1:
        parser.error("--video-wait-time 必须大于等于 1")
    if args.debug_json is not None and args.confirm_publish is None:
        parser.error("--debug-json 只能用于保存提交回执")
    return args


def prepare_note(args) -> dict:
    if not args.title.strip() or len(args.title) > 20:
        raise ValueError("标题不能为空或超过 20 字，脚本不会截断")
    desc = args.desc
    if args.desc_file is not None:
        with local_file(args.desc_file, "正文").open(encoding="utf-8") as source:
            desc = source.read(1001)
    if len(desc) > 1000 or len(re.findall(r"#[^#\s]+", desc)) > 10:
        raise ValueError("正文含标签最多 1000 字、10 个话题")
    note = {"title": args.title, "desc": desc, "is_private": args.private, "post_time": args.post_time}
    if args.post_time is not None:
        fmt = "%Y-%m-%d %H:%M:%S"
        try:
            scheduled = datetime.strptime(args.post_time, fmt)
            if scheduled.strftime(fmt) != args.post_time or scheduled <= datetime.now():
                raise ValueError
            note["local_schedule"] = scheduled.astimezone().isoformat()
        except ValueError:
            raise ValueError("定时时间必须是本机时区的未来时间，格式为 YYYY-MM-DD HH:MM:SS") from None
    if args.video is not None:
        note.update(
            video_path=validate_video(args.video),
            cover_path=validate_image(args.cover) if args.cover is not None else None,
            wait_time=args.video_wait_time or 3,
        )
    else:
        note["images"] = load_images(args.images, args.images_glob, args.require_image_count)
    return note


class LocalPublisher:
    """Use one local xhs client. Never log third-party responses or credentials."""

    def __init__(self, cookie: str):
        self.cookie = cookie
        self.client = None

    def init_client(self):
        from xhs import XhsClient
        from xhs.help import sign as local_sign

        fields = parse_cookie(self.cookie)

        def sign_func(uri, data=None, **kwargs):
            return local_sign(
                uri, data, ctime=kwargs.get("ctime"), a1=fields["a1"], b1=fields.get("b1") or kwargs.get("b1", "")
            )

        self.client = XhsClient(cookie=self.cookie, sign=sign_func)

    def publish(self, *, images, **params):
        return self.client.create_image_note(files=images, **params)

    def publish_video(self, **params):
        return self.client.create_video_note(**params)


def submit(note: dict, receipt_file: str | None):
    cookie = load_cookie()
    receipt = Path(receipt_file) if receipt_file is not None else None
    if receipt and (receipt.exists() or receipt.is_symlink() or not receipt.parent.is_dir()):
        raise ValueError("回执必须指定现有目录下的新文件，未提交")
    # The library prints entire API responses. Suppress them even in error cases.
    with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
        publisher = LocalPublisher(cookie)
        try:
            publisher.init_client()
        except ImportError:
            raise ValueError("请安装 xhs==0.2.13，未提交") from None
        except Exception:  # noqa: BLE001 - provider errors may contain credentials or private content
            raise ValueError("无法初始化 xhs 客户端，请检查依赖和登录状态，未提交") from None
        payload = {key: value for key, value in note.items() if key != "local_schedule"}
        try:
            if "images" in payload:
                result = publisher.publish(**payload)
            else:
                result = publisher.publish_video(**payload)
        except Exception:  # noqa: BLE001 - provider errors may contain credentials or private content
            result = None
    note_id = (result.get("note_id") or result.get("id")) if isinstance(result, dict) else None
    if (
        not isinstance(note_id, str)
        or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", note_id)
        or result.get("success") is False
    ):
        raise ValueError("提交结果未知，请先到创作中心核实笔记和定时任务，勿自动重试")
    status = "已提交定时请求" if note["post_time"] else "已提交笔记"
    print(f"{status}，可见性和审核状态请在平台核实。笔记 ID {note_id}")
    print(f"https://www.xiaohongshu.com/explore/{note_id}")
    if receipt:
        try:
            with receipt.open("x", encoding="utf-8") as out:
                json.dump(
                    {"note_id": note_id, "is_private": note["is_private"], "post_time": note["post_time"]},
                    out,
                    ensure_ascii=False,
                )
        except OSError:
            print("回执保存失败，笔记已提交，请勿重复提交", file=sys.stderr)


def main():
    args = parse_args()
    note = prepare_note(args)
    digest = preview_digest(note)
    if args.confirm_publish is None:
        print("本地验证通过，未读取 Cookie、未上传。请人工核对媒体内容、顺序、账号和可见性。")
        print(json.dumps(note, ensure_ascii=False, indent=2))
        print(f"预览摘要 SHA256 {digest}")
        return
    if not re.fullmatch("[0-9a-f]{64}", args.confirm_publish) or not hmac.compare_digest(
        args.confirm_publish, digest
    ):
        raise ValueError("预览摘要不匹配，请重新预览并核对授权，未提交")
    submit(note, args.debug_json)


if __name__ == "__main__":
    try:
        main()
    except (OSError, UnicodeError):
        sys.exit("无法读取本地文件，请检查文件、权限和 UTF-8 编码")
    except ValueError as error:
        sys.exit(str(error))
    except KeyboardInterrupt:
        sys.exit("已中断，如已发起提交请先核实平台状态，勿自动重试")
