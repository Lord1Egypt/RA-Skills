# -*- coding: utf-8 -*-
"""v2.8 打包分享：把一组已整理文件的副本打成单个 ZIP，便于发送。

设计原则：
  - 纯标准库；密码保护依赖可选的 pyzipper（AES），缺失时直接失败，不产出明文 ZIP；
  - 原子写入：先写同目录临时文件，全部成功后再替换为目标文件；失败时清理临时文件，
    不留下空包或半成品包；任何文件打包失败即整体失败（全有或全无）；
  - 纯写包模块，不反向 import wechat_manager，路径安全由调用方负责；
  - 绝不修改或移动源文件；组内同名文件自动加 (1)/(2) 序号；
  - 文件名统一清洗，杜绝 zip slip（写入归档名不含路径穿越与非法字符）。
"""
import os
import re
import zipfile

try:
    import pyzipper as _pyzipper  # 可选：AES 加密 ZIP
except Exception:  # pragma: no cover - 取决于运行环境是否安装
    _pyzipper = None

NEED_PYZIPPER_MSG = ("pyzipper is required for password protection; "
                     "install pyzipper to create an encrypted ZIP.")


def pyzipper_module():
    """返回可用的 pyzipper 模块；未安装返回 None。"""
    return _pyzipper


def can_encrypt():
    """当前环境是否具备 AES 加密能力（pyzipper 已安装且可用）。"""
    return _pyzipper is not None and hasattr(_pyzipper, "AESZipFile")


def _resolve_zipper(explicit):
    """explicit=False 可强制禁用加密分支（测试用）；None 表示自动探测。"""
    if explicit is False:
        return None
    if explicit is not None:
        return explicit
    return _pyzipper


def safe_arcname(name, rel="", used=None):
    """生成安全的 ZIP 内路径；同名自动加 (n) 序号。

    rel 为可选的归档内相对目录（保留分类结构时传入），只接受安全路径段，
    '.' / '..' 与含非法字符的段一律丢弃，避免压缩包解压时路径穿越。
    """
    used = used if used is not None else set()
    raw = str(name or "").replace("\\", "/").split("/")[-1]
    raw = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", raw).strip(" .") or "file"
    parts = []
    for seg in str(rel or "").replace("\\", "/").split("/"):
        seg = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", seg).strip(" .")
        if seg and seg not in (".", ".."):
            parts.append(seg)
    prefix = "/".join(parts)
    stem, ext = os.path.splitext(raw)

    def candidate(suffix=""):
        return (prefix + "/" if prefix else "") + stem + suffix + ext

    arc = candidate()
    i = 1
    while arc.lower() in used:
        arc = candidate(" (%d)" % i)
        i += 1
    used.add(arc.lower())
    return arc


def _fail(out_path, msg, failed=None, n=0, total_bytes=0, files=None,
          warning="", warning_code=""):
    return {"ok": False, "error": msg, "path": out_path, "name": os.path.basename(out_path),
            "n": n, "bytes": total_bytes, "files": files or [], "failed": failed or [],
            "encrypted": False, "warning": warning, "warning_code": warning_code}


def build_zip(paths, out_path, names=None, rels=None, password="", zipper=None, extras=None):
    """把文件列表写入一个 ZIP（原子写入，全有或全无）。

    paths    : 源文件路径列表（只读，不会被修改）
    out_path : 输出 ZIP 的完整路径
    names    : 可选，与 paths 等长的 ZIP 内文件名（默认取 basename）
    rels     : 可选，与 paths 等长的相对目录（保留结构时传入）
    password : 非空时必须生成 AES 加密包；pyzipper 不可用则直接失败，绝不产出明文 ZIP
    zipper   : 可选，注入 pyzipper 兼容模块；False 强制视为未安装
    extras   : 可选，附加的内存条目 [(name, data, rel="")] 或 [{"name","data","rel"}]；
               用于把台账 CSV 直接写进包里，无需在磁盘上生成临时文件

    写入先落到同目录临时文件，全部文件都成功写入并正常关闭后才替换到 out_path；
    任一文件无效/写入失败即删除临时文件并返回失败，不留下空包或半成品包。

    返回 dict：ok / path / name / n / bytes / files / extras / failed / encrypted /
    warning / warning_code / error。失败时 error 说明原因，failed 逐条记录失败项。
    """
    out_path = os.path.abspath(out_path)
    # 源文件只读保证：拒绝输出路径与任一输入同指一个文件（含符号链接/硬链接）
    out_real = os.path.realpath(out_path)
    for p in paths or []:
        if not isinstance(p, str) or not p:
            continue
        try:
            if os.path.realpath(os.path.abspath(p)) == out_real:
                return _fail(out_path, "output_overlaps_input")
            if os.path.isfile(p) and os.path.isfile(out_path) and os.path.samefile(p, out_path):
                return _fail(out_path, "output_overlaps_input")
        except OSError:
            continue
    if os.path.lexists(out_path):
        return _fail(out_path, "output_already_exists")
    module = _resolve_zipper(zipper)
    use_aes = bool(password) and module is not None and hasattr(module, "AESZipFile")
    if password and not use_aes:
        return _fail(out_path, NEED_PYZIPPER_MSG, warning=NEED_PYZIPPER_MSG,
                     warning_code="need_pyzipper")

    parent = os.path.dirname(out_path)
    if parent:
        try:
            os.makedirs(parent, exist_ok=True)
        except Exception as e:
            return _fail(out_path, str(e))

    tmp_path = out_path + ".tmp-" + os.urandom(4).hex()
    cls = module.AESZipFile if use_aes else zipfile.ZipFile
    kwargs = {"compression": (getattr(module, "ZIP_DEFLATED", zipfile.ZIP_DEFLATED)
                              if use_aes else zipfile.ZIP_DEFLATED)}
    if use_aes:
        kwargs["encryption"] = getattr(module, "WZ_AES", 99)
    try:
        zf = cls(tmp_path, "w", **kwargs)
    except Exception as e:
        try:
            os.remove(tmp_path)
        except Exception:
            pass
        return _fail(out_path, str(e))

    saved, failed, used, written_extras = [], [], set(), []
    close_error = ""
    try:
        if use_aes:
            zf.setpassword(str(password).encode("utf-8"))
        for ex in extras or []:
            try:
                if isinstance(ex, dict):
                    ex_name, ex_data, ex_rel = ex.get("name"), ex.get("data"), ex.get("rel", "")
                else:
                    ex_name, ex_data = ex[0], ex[1]
                    ex_rel = ex[2] if len(ex) > 2 else ""
                if isinstance(ex_data, str):
                    ex_data = ex_data.encode("utf-8")
                if not isinstance(ex_data, (bytes, bytearray)):
                    raise ValueError("invalid extra data")
                arc = safe_arcname(ex_name, ex_rel, used)
                zf.writestr(arc, ex_data)
                written_extras.append({"arc": arc, "size": len(ex_data)})
            except Exception as e:
                failed.append({"path": "", "error": str(e)})
        for i, p in enumerate(paths or []):
            try:
                if not isinstance(p, str) or not os.path.isfile(p):
                    failed.append({"path": p, "error": "not a regular file"})
                    continue
                name = (names[i] if isinstance(names, (list, tuple)) and i < len(names)
                        else os.path.basename(p))
                rel = (rels[i] if isinstance(rels, (list, tuple)) and i < len(rels) else "")
                arc = safe_arcname(name, rel, used)
                zf.write(p, arc)
                saved.append({"path": os.path.abspath(p), "arc": arc,
                              "size": os.path.getsize(p)})
            except Exception as e:
                failed.append({"path": p, "error": str(e)})
    except Exception as e:
        failed.append({"path": "", "error": str(e)})
    finally:
        try:
            zf.close()
        except Exception as e:
            close_error = str(e)

    if not saved or failed or close_error:
        try:
            os.remove(tmp_path)
        except Exception:
            pass
        total_bytes = sum(x["size"] for x in saved)
        if failed:
            msg = "%d file(s) failed to pack" % len(failed)
        elif close_error:
            msg = close_error
        else:
            msg = "no valid files"
        return _fail(out_path, msg, failed=failed, n=len(saved),
                     total_bytes=total_bytes, files=saved)

    try:
        if os.path.lexists(out_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
            return _fail(out_path, "output_already_exists", n=len(saved),
                         total_bytes=sum(x["size"] for x in saved), files=saved)
        # 原子发布且不覆盖既有文件：link 成功后删除临时文件，失败则查重再回退
        try:
            os.link(tmp_path, out_path)
            os.remove(tmp_path)
        except (OSError, AttributeError):
            if os.path.lexists(out_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass
                return _fail(out_path, "output_already_exists", n=len(saved),
                             total_bytes=sum(x["size"] for x in saved), files=saved)
            os.replace(tmp_path, out_path)
    except Exception as e:
        try:
            os.remove(tmp_path)
        except Exception:
            pass
        r = _fail(out_path, str(e), failed=failed, n=len(saved),
                  total_bytes=sum(x["size"] for x in saved), files=saved)
        r["extras"] = written_extras
        return r

    return {"ok": True, "path": out_path, "name": os.path.basename(out_path),
            "n": len(saved), "bytes": sum(x["size"] for x in saved),
            "files": saved, "extras": written_extras, "failed": [],
            "encrypted": bool(use_aes), "warning": "", "warning_code": ""}
