"""Copy one authorized document interactively, or check local exports offline."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET


# Only inert formatting and token-based images can reach the XML importer.
TAGS = set(("title p h1 h2 h3 h4 h5 h6 h7 h8 h9 blockquote hr img b em i u del "
            "s strong br span ol ul li pre code checkbox table thead tbody tr th td "
            "colgroup col").split())
FORMAT = {
    "align": r"left|center|right", "seq": r"auto|[0-9]{1,5}",
    "done": r"true|false", "lang": r"[A-Za-z0-9+#_-]{1,32}",
    "text-color": r"[a-z-]{1,24}", "background-color": r"[a-z-]{1,24}",
    "vertical-align": r"top|middle|bottom", "rowspan": r"[0-9]{1,4}",
    "colspan": r"[0-9]{1,4}", "width": r"[0-9]{1,5}", "span": r"[0-9]{1,4}",
}
IDENTIFIER = r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}"
LIMIT = 16 * 1024 * 1024


def normalize(xml):
    if (not isinstance(xml, str) or not xml.strip() or len(xml) > LIMIT
            or "<!" in xml or "<?" in xml):
        raise ValueError("Empty or unsupported XML")
    root = ET.fromstring("<doc>" + xml + "</doc>")
    if (root.text or "").strip() or any((n.tail or "").strip() for n in root):
        raise ValueError("Unexpected top-level text")
    sizes = []
    for node in root.iter():
        if node is root:
            continue
        if node.tag not in TAGS:
            raise ValueError("Unsupported block")
        node.attrib.pop("id", None)
        if node.tag != "img":
            for key, value in node.attrib.items():
                if key not in FORMAT or not re.fullmatch(FORMAT[key], value):
                    raise ValueError("Unsupported formatting")
            continue
        if (len(node) or node.text or set(node.attrib) - {"src", "width", "height", "scale", "caption", "name"}
                or not re.fullmatch(IDENTIFIER, node.get("src", ""))):
            raise ValueError("Only inline image tokens are supported")
        # Do not let user-provided file names enter the CLI media workflow.
        node.attrib.pop("name", None)
        scale = float(node.attrib.pop("scale", "1"))
        pair = []
        for attr in ("width", "height"):
            number = float(node.get(attr, "0"))
            if not (0 < scale and 0 < number and 0 < number * scale <= 100000):
                raise ValueError("Missing or invalid image dimensions")
            pair.append(max(1, round(number * scale)))
            node.set(attr, str(pair[-1]))
        sizes.append(pair)
    text = " ".join("".join(root.itertext()).split())
    if not sizes and not text:
        raise ValueError("No supported content")
    return "".join(ET.tostring(n, encoding="unicode") for n in root), sizes, text


def workspace(path, suffix):
    directory = path.parent
    if (path.suffix != suffix or ":" in path.name or ".." in path.parts or directory.is_symlink()
            or directory.resolve().parent != Path(tempfile.gettempdir()).resolve()):
        raise SystemExit("仅允许本轮私有临时目录中的指定格式文件。")
    info = directory.stat()
    if os.name == "posix" and (info.st_uid != os.getuid() or info.st_mode & 0o077):
        raise SystemExit("请使用本人独占的私有临时目录。")
    return directory.resolve()


def read(path):
    if not path.exists():
        raise SystemExit("找不到文件，请检查本轮临时目录。")
    workspace(path, ".json")
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > LIMIT:
        raise SystemExit("需要普通 JSON 文件，不接受链接或超大文件。")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        if not os.path.samestat(info, os.fstat(stream.fileno())):
            raise SystemExit("文件已更换，停止读取。")
        raw = stream.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise SystemExit("文件超过大小限制。")
        obj = json.loads(raw.decode("utf-8"))
    if obj.get("ok", True) is not True or obj["data"].get("warnings"):
        raise SystemExit("导出未成功或有警告，停止处理。")
    return normalize(obj["data"]["document"]["content"])


def verify(expected, actual):
    if expected[1:] != actual[1:]:
        raise SystemExit("核对失败：图片显示尺寸或正文不同，保留副本，不自动重建。")


def confirm(action):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise SystemExit("必须由用户本人在交互终端确认。")
    if input(f"确认请输入 {action}，其他输入取消 > ") != action:
        raise SystemExit("已停止。")


def request(profile, *args, payload=None):
    command = ["lark-cli", "docs", *args, "--as", "user", "--profile", profile]
    result = subprocess.run(command, input=payload, stdin=subprocess.DEVNULL if payload is None else None,
                            capture_output=True, timeout=120, check=True)
    if len(result.stdout) > LIMIT:
        raise ValueError("Oversize response")
    reply = json.loads(result.stdout.decode("utf-8"))
    if reply["ok"] is not True or reply["identity"] != "user" or reply["data"].get("warnings"):
        raise ValueError("Unconfirmed operation")
    return reply["data"]["document"]


def fetch(profile, doc_id):
    doc = request(profile, "+fetch", "--doc", doc_id, "--doc-format", "xml", "--detail", "with-ids")
    if doc["document_id"] != doc_id:
        raise ValueError("Unexpected document")
    return normalize(doc["content"])


def copy(profile, source):
    if not re.fullmatch(IDENTIFIER, profile) or not re.fullmatch(IDENTIFIER, source):
        raise SystemExit("只接受明确的账号配置名和 docx 文档 ID。")
    print(f"账号配置 {profile}，源文档 {source}。请确认账号、读取和复制权限。")
    confirm("READ")
    expected = fetch(profile, source)
    print(f"已检查源文档，图片 {len(expected[1])} 张。确认 {profile} 默认位置仅本人可见，"
          "允许上传此正文和文内图片并新建一份副本，随后回读？")
    confirm("CREATE")
    print("即将创建。创建后如遇任何异常，先手动核对文档列表，切勿重复创建。", flush=True)
    new = request(profile, "+create", "--doc-format", "xml", "--content", "-",
                  payload=expected[0].encode("utf-8"))
    dest = new["document_id"]
    url = new["url"]
    if (dest == source or not re.fullmatch(IDENTIFIER, dest)
            or not re.fullmatch(r"https://(?:[a-zA-Z0-9-]+\.)*(?:feishu\.cn|larksuite\.com)/docx/" + dest, url)):
        raise ValueError("Invalid creation receipt")
    print("新副本", url, flush=True)
    verify(expected, fetch(profile, dest))
    print("正文及图片显示尺寸核对通过", expected[1])


def main():
    for stream in (sys.stderr, sys.stdout):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["prepare", "verify", "copy"])
    parser.add_argument("source")
    parser.add_argument("other")
    args = parser.parse_args()
    try:
        if args.mode == "copy":
            return copy(args.source, args.other)
        source, other = Path(args.source), Path(args.other)
        expected = read(source)
        if workspace(other, ".xml" if args.mode == "prepare" else ".json") != source.parent.resolve():
            raise SystemExit("输入输出必须位于同一私有临时目录。")
        if args.mode == "prepare":
            fd = os.open(other, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(expected[0].encode("utf-8"))
        else:
            verify(expected, read(other))
        print(args.mode, "OK, images:", len(expected[1]))
    except FileExistsError:
        raise SystemExit("输出文件已存在，不覆盖。") from None
    except (OSError, EOFError, ValueError, KeyError, TypeError, AttributeError, RecursionError,
            ET.ParseError, subprocess.SubprocessError, KeyboardInterrupt):
        raise SystemExit("无法处理文档或确认操作结果，请检查输入格式、权限和回执，勿自动重试。") from None


if __name__ == "__main__":
    main()
