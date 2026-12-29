# -*- coding: utf-8 -*-
"""加密保险箱（v2.6.0）。

设计要点：
- 零第三方依赖：PBKDF2-HMAC-SHA256（标准库 hashlib）+ 纯 Python ChaCha20 流加密
  + HMAC-SHA256（Encrypt-then-MAC）。
- 密码不落盘：只存 salt 与 verifier（HMAC 校验值）；解密密钥仅驻留内存，lock() 即清除。
- 清单整体加密：manifest.enc 用主密钥加密，锁定状态磁盘上无明文文件名；
  vault.meta 仅含 salt/verifier/迭代次数等非敏感参数。
- 只处理「归档副本」：add() 读取的源文件不做任何移动/删除；open()/export() 只写出副本。
- 认证失败（篡改/错误密码）时拒绝输出明文，先写临时文件校验通过再原子替换。

威胁模型：防的是他人拿到归档目录后直接查看敏感文件内容；不防本机已取得
内存/调试权限的攻击者（任何纯软件方案都做不到）。
"""
import os
import json
import hmac
import struct
import hashlib
import shutil
import threading
import tempfile
from datetime import datetime

MAGIC = b"WFM1"
META_NAME = "vault.meta"
MANIFEST_NAME = "manifest.enc"
BLOB_DIR = "blobs"
ITERATIONS = 200000          # PBKDF2 迭代次数
DKLEN = 64                   # 前 32B=enc_key，后 32B=mac_key
VERIFIER_TEXT = b"WFM_VAULT_VERIFIER_V1"
CHUNK = 1 << 20              # 流式分块 1 MiB
MAX_FILE = 512 * 1024 * 1024 # 单文件上限 512 MiB（防误操作把整个磁盘读进内存）

_M = 0xffffffff
_CST = (0x61707865, 0x3320646e, 0x79622d32, 0x6b206574)  # "expand 32-byte k"


# ---------------- ChaCha20（RFC 8439，纯标准库） ----------------
def _rotl(x, n):
    return ((x << n) | (x >> (32 - n))) & _M


def _qr(x, a, b, c, d):
    x[a] = (x[a] + x[b]) & _M; x[d] = _rotl(x[d] ^ x[a], 16)
    x[c] = (x[c] + x[d]) & _M; x[b] = _rotl(x[b] ^ x[c], 12)
    x[a] = (x[a] + x[b]) & _M; x[d] = _rotl(x[d] ^ x[a], 8)
    x[c] = (x[c] + x[d]) & _M; x[b] = _rotl(x[b] ^ x[c], 7)


def chacha20_block(key, counter, nonce):
    """生成一个 64 字节密钥流块。key=32B, nonce=12B, counter=整数。"""
    st = list(_CST) + list(struct.unpack("<8I", key))
    st.append(counter & _M)
    st.extend(struct.unpack("<3I", nonce))
    x = list(st)
    for _ in range(10):                     # 20 轮 = 10 个双轮
        _qr(x, 0, 4, 8, 12); _qr(x, 1, 5, 9, 13)
        _qr(x, 2, 6, 10, 14); _qr(x, 3, 7, 11, 15)
        _qr(x, 0, 5, 10, 15); _qr(x, 1, 6, 11, 12)
        _qr(x, 2, 7, 8, 13); _qr(x, 3, 4, 9, 14)
    return struct.pack("<16I", *[(_x + st[i]) & _M for i, _x in enumerate(x)])


def chacha20_xor(key, counter, nonce, data):
    out = bytearray(len(data))
    pos = 0
    while pos < len(data):
        ks = chacha20_block(key, counter, nonce)
        chunk = data[pos:pos + 64]
        out[pos:pos + len(chunk)] = bytes(a ^ b for a, b in zip(chunk, ks))
        pos += 64
        counter = (counter + 1) & _M
    return bytes(out)


# ---------------- 密钥派生 ----------------
def derive(password, salt):
    master = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS, dklen=DKLEN)
    return master[:32], master[32:]        # enc_key, mac_key


def _verifier(mac_key):
    return hmac.new(mac_key, VERIFIER_TEXT, hashlib.sha256).hexdigest()


def _harden_dir(path):
    """确保临时明文目录仅当前用户可访问（POSIX 0700；Windows 由用户配置目录 ACL 保护）。"""
    os.makedirs(path, mode=0o700, exist_ok=True)
    if os.name != "nt":
        try:
            os.chmod(path, 0o700)
        except OSError:
            pass


def _create_private_file(path):
    """以 0600 权限独占创建（O_EXCL，绝不覆盖既有文件）并返回二进制写句柄。"""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    if os.name != "nt":
        try:
            os.fchmod(fd, 0o600)
        except (AttributeError, OSError):
            pass
    return os.fdopen(fd, "wb")


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _same_or_within(path, root):
    """realpath 判定 path 是否等于或严格位于 root 内（兼容 Windows 大小写）。"""
    try:
        c = os.path.normcase(os.path.realpath(os.path.abspath(path)))
        r = os.path.normcase(os.path.realpath(os.path.abspath(root)))
        return c == r or os.path.commonpath([c, r]) == r
    except (OSError, ValueError):
        return False


def _within_roots(path, roots):
    return any(_same_or_within(path, r) for r in roots or ())


class Vault:
    """保险箱会话：持有一个 root 目录、显式授权策略与内存中的解密密钥。"""

    def __init__(self, root, confirm_verifier=None, authorized_roots=None,
                 export_roots=None, denied_roots=()):
        self.root = os.path.abspath(root)
        self.storage_root = os.path.realpath(self.root)
        self._key = None                   # (enc_key, mac_key)，lock() 清除
        self._manifest = None              # 解锁后的明文清单 dict
        self._opened = []                  # open() 解密明文：(fid, path, 唯一子目录, 外层工作目录)
        self._cleanup_failed = []          # 清理失败的明文路径，保留以便重试与汇报
        self._lock = threading.RLock()
        # 实现级二次确认校验器：缺省为 None，即拒绝一切永久删除（不依赖浏览器 confirm）
        self.confirm_verifier = confirm_verifier
        # 实现级授权策略必填：不再隐式授权 root 的整个父目录；策略缺省即零授权。
        self.authorized_roots = [os.path.realpath(os.path.abspath(x))
                                 for x in (authorized_roots or [])]
        self.export_roots = [os.path.realpath(os.path.abspath(x))
                             for x in (export_roots or [])]
        self.denied_roots = [os.path.realpath(os.path.abspath(x))
                             for x in (denied_roots or ())]

    def _guard_storage(self, path):
        """内部元数据/清单/密文路径必须在专用 storage_root 内且无符号链接跳板。"""
        try:
            target = os.path.abspath(path)
            root = self.storage_root
            if os.path.islink(root) or os.path.normcase(os.path.realpath(root)) != os.path.normcase(root):
                return False, "invalid_storage_root"
            rel = os.path.relpath(target, root)
            if rel == ".." or rel.startswith(".." + os.sep):
                return False, "outside_storage_root"
            cur = root
            parts = [] if rel == "." else rel.split(os.sep)
            for part in parts:
                cur = os.path.join(cur, part)
                if os.path.islink(cur) or os.path.normcase(os.path.realpath(cur)) != os.path.normcase(cur):
                    return False, "storage_symlink"
            return True, ""
        except (OSError, ValueError):
            return False, "invalid_storage_path"

    def _guard_source(self, path):
        """待加密源必须 realpath 落在 authorized_roots 内且不在 denied_roots 内。"""
        try:
            c = os.path.realpath(os.path.abspath(path))
            if not c or not os.path.isfile(c):
                return False, "not_a_file"
            if _within_roots(c, self.denied_roots):
                return False, "source_file_protected"
            if not _within_roots(c, self.authorized_roots):
                return False, "outside_authorized_root"
            return True, ""
        except (OSError, ValueError):
            return False, "invalid_path"

    def _guard_dest(self, path):
        """明文导出/临时工作目录必须 realpath 落在 export_roots 内且不在 denied_roots 内。"""
        try:
            c = os.path.realpath(os.path.abspath(path))
            if not c or not os.path.isdir(c):
                return False, "invalid_dest"
            if _within_roots(c, self.denied_roots):
                return False, "source_file_protected"
            if not _within_roots(c, self.export_roots):
                return False, "outside_authorized_root"
            return True, ""
        except (OSError, ValueError):
            return False, "invalid_dest"

    def _guard_prospective_dest(self, path):
        """在创建或改权限之前按真实路径校验拟用目录（支持尚不存在的子目录）。"""
        try:
            c = os.path.realpath(os.path.abspath(path))
            if not c:
                return False, "invalid_dest"
            if _within_roots(c, self.denied_roots):
                return False, "source_file_protected"
            if not _within_roots(c, self.export_roots):
                return False, "outside_authorized_root"
            return True, ""
        except (OSError, ValueError):
            return False, "invalid_dest"

    # ---------- 路径 ----------
    @property
    def meta_path(self):
        return os.path.join(self.root, META_NAME)

    @property
    def manifest_path(self):
        return os.path.join(self.root, MANIFEST_NAME)

    @property
    def blob_dir(self):
        return os.path.join(self.root, BLOB_DIR)

    def _blob_path(self, fid):
        # fid 由本模块生成（hex），仍做白名单校验防目录穿越
        if not fid or any(c not in "0123456789abcdef-" for c in fid):
            raise ValueError("bad id")
        p = os.path.join(self.blob_dir, fid + ".bin")
        ok, reason = self._guard_storage(p)
        if not ok:
            raise ValueError(reason)
        return p

    # ---------- 状态 ----------
    def exists(self):
        ok, _ = self._guard_storage(self.meta_path)
        return ok and os.path.isfile(self.meta_path)

    def unlocked(self):
        return self._key is not None and self._manifest is not None

    def status(self):
        return {"exists": self.exists(), "unlocked": self.unlocked(),
                "count": len(self._manifest.get("files", [])) if self.unlocked() else 0}

    def opened_paths(self):
        """返回本会话 open() 解密出的临时明文路径，供查看器授权白名单使用。"""
        with self._lock:
            return [p for _, p, _, _ in self._opened]

    def lock(self):
        with self._lock:
            cleaned = self.cleanup_temp()
            self._key = None
            self._manifest = None
            res = {"ok": True, "cleaned": cleaned}
            if self._cleanup_failed:
                res["cleanup_failed"] = list(self._cleanup_failed)
            return res

    def cleanup_temp(self, path=None, fid=None):
        """清理 open() 解密出的临时明文，并尝试删除已空的工作目录。

        path/fid 均为空时清理全部；返回实际删除的文件数。
        删除失败时保留 tracking 记录并记入 _cleanup_failed，供后续重试与
        lock() 显式汇报，绝不静默丢失明文路径。
        """
        with self._lock:
            cleaned = 0
            keep = []
            want_path = os.path.normcase(os.path.abspath(path)) if path else None
            for item in self._opened:
                item_fid, p, sub, outer = item
                match = True
                if want_path is not None:
                    match = os.path.normcase(os.path.abspath(p)) == want_path
                elif fid is not None:
                    match = item_fid == fid
                if not match:
                    keep.append(item)
                    continue
                try:
                    ok_p, reason_p = self._guard_dest(os.path.dirname(p)) if p else (False, "invalid_path")
                    ok_s, _ = self._guard_storage(p) if p else (False, "")
                    if not ok_p or ok_s:
                        keep.append(item)
                        self._cleanup_failed.append({"path": p, "error": reason_p or "storage_overlap"})
                        continue
                    if os.path.isfile(p):
                        os.remove(p)
                        cleaned += 1
                except Exception as e:
                    keep.append(item)
                    self._cleanup_failed.append({"path": p, "error": str(e)})
                    continue
                for d in (sub, outer):
                    try:
                        if d and os.path.isdir(d) and not os.listdir(d):
                            os.rmdir(d)
                    except Exception:
                        pass
            self._opened = keep
            return cleaned

    # ---------- 初始化 / 解锁 ----------
    def init(self, password):
        """首次设置密码。已有保险箱时拒绝覆盖（避免误清数据）。"""
        if not isinstance(password, str) or len(password) < 6:
            return {"ok": False, "error": "密码至少 6 个字符"}
        with self._lock:
            if self.exists():
                return {"ok": False, "error": "保险箱已存在"}
            try:
                for p in (self.root, self.meta_path, self.manifest_path, self.blob_dir):
                    ok_s, reason_s = self._guard_storage(p)
                    if not ok_s:
                        return {"ok": False, "error": reason_s}
                os.makedirs(self.blob_dir, exist_ok=True)
                _harden_dir(self.blob_dir)
                salt = os.urandom(16)
                enc_key, mac_key = derive(password, salt)
                meta = {"version": 1, "iterations": ITERATIONS,
                        "salt": salt.hex(), "verifier": _verifier(mac_key),
                        "created": _now()}
                self._atomic_json(self.meta_path, meta)
                self._key = (enc_key, mac_key)
                self._manifest = {"files": [], "created": _now()}
                self._save_manifest()
                return {"ok": True}
            except Exception as e:
                return {"ok": False, "error": str(e)}

    def unlock(self, password):
        with self._lock:
            if not self.exists():
                return {"ok": False, "error": "保险箱尚未设置密码"}
            if not isinstance(password, str):
                return {"ok": False, "error": "密码错误"}
            try:
                for p in (self.meta_path, self.manifest_path, self.blob_dir):
                    ok_s, reason_s = self._guard_storage(p)
                    if not ok_s:
                        return {"ok": False, "error": "解锁失败：%s" % reason_s}
                with open(self.meta_path, "r", encoding="utf-8") as f:
                    meta = json.load(f)
                salt = bytes.fromhex(meta["salt"])
                enc_key, mac_key = derive(password, salt)
                if not hmac.compare_digest(_verifier(mac_key), meta.get("verifier", "")):
                    return {"ok": False, "error": "密码错误"}
                with open(self.manifest_path, "rb") as f:
                    raw = f.read()
                plain = self._decrypt_bytes(raw, enc_key, mac_key)
                manifest = json.loads(plain.decode("utf-8"))
                if not isinstance(manifest, dict) or not isinstance(manifest.get("files"), list):
                    return {"ok": False, "error": "清单损坏"}
                self._key = (enc_key, mac_key)
                self._manifest = manifest
                return {"ok": True, "count": len(manifest["files"])}
            except Exception as e:
                return {"ok": False, "error": "解锁失败：%s" % e}

    # ---------- 清单读写（整体加密） ----------
    def _save_manifest(self):
        if not self.unlocked():
            raise RuntimeError("vault locked")
        ok_s, reason_s = self._guard_storage(self.manifest_path)
        if not ok_s:
            raise RuntimeError(reason_s)
        enc_key, mac_key = self._key
        raw = json.dumps(self._manifest, ensure_ascii=False, indent=2).encode("utf-8")
        blob = self._encrypt_bytes(raw, enc_key, mac_key)
        self._atomic_bytes(self.manifest_path, blob)

    def _find(self, fid):
        for x in self._manifest.get("files", []):
            if x.get("id") == fid:
                return x
        return None

    # ---------- 加/列/开/导/删 ----------
    def add(self, paths):
        """把归档副本的字节加密存入保险箱；源文件不动。"""
        if not self.unlocked():
            return {"ok": False, "error": "保险箱已锁定"}
        if not isinstance(paths, list):
            return {"ok": False, "error": "参数错误"}
        saved, failed = [], []
        with self._lock:
            seen = set()
            for p in paths:
                if not isinstance(p, str):
                    failed.append({"path": str(p), "error": "文件不存在"})
                    continue
                ok_src, reason_src = self._guard_source(p)
                if not ok_src:
                    failed.append({"path": p, "error": reason_src})
                    continue
                ap = os.path.realpath(os.path.abspath(p))
                if ap in seen:
                    continue
                seen.add(ap)
                try:
                    size = os.path.getsize(ap)
                    if size > MAX_FILE:
                        failed.append({"path": p, "error": "文件超过 512 MB 上限"})
                        continue
                    fid = datetime.now().strftime("%Y%m%d%H%M%S") + "-" + os.urandom(6).hex()
                    dst = self._blob_path(fid)
                    sha = hashlib.sha256()
                    with open(ap, "rb") as fi:
                        for chunk in iter(lambda: fi.read(CHUNK), b""):
                            sha.update(chunk)
                    self._encrypt_file(ap, dst)
                    entry = {"id": fid, "name": os.path.basename(ap),
                             "size": size, "sha256": sha.hexdigest(),
                             "added": _now(), "origin": ap}
                    self._manifest.setdefault("files", []).append(entry)
                    saved.append(entry)
                except Exception as e:
                    failed.append({"path": p, "error": str(e)})
            if saved:
                try:
                    self._save_manifest()
                except Exception as e:
                    for x in saved:
                        try:
                            os.remove(self._blob_path(x["id"]))
                        except Exception:
                            pass
                    return {"ok": False, "error": "清单写入失败：%s" % e, "failed": failed}
        return {"ok": not failed and bool(saved), "n": len(saved),
                "failed": failed, "saved": saved}

    def list(self):
        if not self.unlocked():
            return {"ok": False, "error": "保险箱已锁定", "items": []}
        items = []
        for x in self._manifest.get("files", []):
            items.append({k: x.get(k, "") for k in
                          ("id", "name", "size", "sha256", "added", "origin")})
        items.sort(key=lambda z: z.get("added", ""), reverse=True)
        return {"ok": True, "items": items}

    def open(self, fid, workdir=None):
        """解密到临时工作区并返回路径，供系统调用默认程序打开。

        临时明文路径会被记录，lock()/delete() 或调用 cleanup_temp() 时删除。
        """
        if not self.unlocked():
            return {"ok": False, "error": "保险箱已锁定"}
        entry = self._find(fid)
        if not entry:
            return {"ok": False, "error": "文件不存在"}
        out = sub = wd = None
        created_wd = False
        try:
            # 先按真实路径授权拟用工作区，任何 mkdir/chmod 都发生在校验通过之后；
            # 对调用方指定的 workdir 绝不修改其自身权限，只在其内部新建私有子目录。
            base = os.path.abspath(workdir or os.path.dirname(self.root))
            ok_base, reason_base = self._guard_prospective_dest(base)
            if not ok_base:
                return {"ok": False, "error": reason_base}
            base = os.path.realpath(base)
            if workdir and os.path.isdir(base):
                # 已存在的调用方目录：不改动其权限，只在其中新建私有子目录
                wd = base
            else:
                wd = base if workdir else tempfile.mkdtemp(prefix="wfm_vault_", dir=base)
                created_wd = True
                _harden_dir(wd)
            ok_wd, reason_wd = self._guard_dest(wd)
            if not ok_wd:
                if created_wd and os.path.isdir(wd) and not os.listdir(wd):
                    try:
                        os.rmdir(wd)
                    except OSError:
                        pass
                return {"ok": False, "error": reason_wd}
            # 即使调用方指定了 workdir，也只在其中新建独占子目录写明文；
            # 永不覆盖 workdir 中已存在的同名文件。
            sub = tempfile.mkdtemp(prefix="wfm_vault_item_", dir=wd)
            ok_sub, reason_sub = self._guard_dest(sub)
            if not ok_sub:
                return {"ok": False, "error": reason_sub}
            _harden_dir(sub)
            safe = self._safe_name(entry.get("name") or fid)
            out = os.path.join(sub, safe)
            self._decrypt_file(self._blob_path(fid), out)
            with self._lock:
                if not any(x[1] == out for x in self._opened):
                    self._opened.append((fid, out, sub, wd if created_wd else None))
            return {"ok": True, "path": out, "sha256": entry.get("sha256", "")}
        except Exception as e:
            try:
                if out and os.path.isfile(out):
                    os.remove(out)
                for d in (sub, wd if created_wd else None):
                    if d and os.path.isdir(d) and not os.listdir(d):
                        os.rmdir(d)
            except Exception:
                pass
            return {"ok": False, "error": str(e)}

    def export(self, fid, dest_dir):
        """解密导出到用户指定目录，恢复原文件名。"""
        if not self.unlocked():
            return {"ok": False, "error": "保险箱已锁定"}
        entry = self._find(fid)
        if not entry:
            return {"ok": False, "error": "文件不存在"}
        dest_dir = os.path.abspath(dest_dir or "")
        if not dest_dir or not os.path.isdir(dest_dir):
            return {"ok": False, "error": "目标目录无效"}
        ok_dest, reason_dest = self._guard_dest(dest_dir)
        if not ok_dest:
            return {"ok": False, "error": reason_dest}
        dest_dir = os.path.realpath(dest_dir)
        try:
            safe = self._safe_name(entry.get("name") or fid)
            base, ext = os.path.splitext(safe)
            for i in range(8):
                out = os.path.join(dest_dir, safe if i == 0
                                   else "%s (%d)%s" % (base, i, ext))
                try:
                    self._decrypt_file(self._blob_path(fid), out)
                    return {"ok": True, "path": out}
                except FileExistsError:
                    continue
            return {"ok": False, "error": "目标文件已存在"}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def delete(self, fid, confirm_token=None):
        """从保险箱永久删除（密文文件 + 清单条目）。

        实现级强制二次确认：除浏览器弹窗外，还必须持有服务端签发的一次性确认令牌，
        否则拒绝删除（防止仅凭前端 confirm 触发不可逆操作）。
        """
        if not self.unlocked():
            return {"ok": False, "error": "保险箱已锁定"}
        if not (self.confirm_verifier
                and self.confirm_verifier(confirm_token, "vault_delete", str(fid))):
            return {"ok": False, "error": "需要显式确认令牌", "need_confirm": True}
        with self._lock:
            entry = self._find(fid)
            if not entry:
                return {"ok": False, "error": "文件不存在"}
            try:
                os.remove(self._blob_path(fid))
            except FileNotFoundError:
                pass
            except Exception as e:
                return {"ok": False, "error": str(e)}
            self._manifest["files"] = [x for x in self._manifest["files"] if x.get("id") != fid]
            self._save_manifest()
            self.cleanup_temp(fid=fid)
            return {"ok": True}

    # ---------- 加解密原语（流式 + Encrypt-then-MAC） ----------
    def _encrypt_bytes(self, data, enc_key=None, mac_key=None):
        enc_key, mac_key = enc_key or self._key[0], mac_key or self._key[1]
        nonce = os.urandom(12)
        ct = chacha20_xor(enc_key, 0, nonce, data)
        tag = hmac.new(mac_key, MAGIC + nonce + ct, hashlib.sha256).digest()
        return MAGIC + nonce + tag + ct

    def _decrypt_bytes(self, raw, enc_key, mac_key):
        if len(raw) < 4 + 12 + 32 or raw[:4] != MAGIC:
            raise ValueError("密文格式错误")
        nonce = raw[4:16]
        tag = raw[16:48]
        ct = raw[48:]
        expect = hmac.new(mac_key, MAGIC + nonce + ct, hashlib.sha256).digest()
        if not hmac.compare_digest(tag, expect):
            raise ValueError("认证失败（数据被篡改或密钥错误）")
        return chacha20_xor(enc_key, 0, nonce, ct)

    def _encrypt_file(self, src, dst):
        ok, reason = self._guard_storage(dst)
        if not ok:
            raise ValueError(reason)
        enc_key, mac_key = self._key
        nonce = os.urandom(12)
        h = hmac.new(mac_key, MAGIC + nonce, hashlib.sha256)
        tmp = dst + ".tmp"
        ok_t, reason_t = self._guard_storage(tmp)
        if not ok_t:
            raise ValueError(reason_t)
        with open(src, "rb") as fi, open(tmp, "wb") as fo:
            fo.write(MAGIC); fo.write(nonce); fo.write(b"\x00" * 32)
            counter = 0
            for block in iter(lambda: fi.read(CHUNK), b""):
                ct = chacha20_xor(enc_key, counter, nonce, block)
                h.update(ct)
                fo.write(ct)
                counter = (counter + (len(block) + 63) // 64) & _M
        with open(tmp, "r+b") as fo:
            fo.seek(16)
            fo.write(h.digest())
        os.replace(tmp, dst)

    def _decrypt_file(self, src, dst):
        ok, reason = self._guard_storage(src)
        if not ok:
            raise ValueError(reason)
        enc_key, mac_key = self._key
        with open(src, "rb") as f:
            head = f.read(48)
        if len(head) < 48 or head[:4] != MAGIC:
            raise ValueError("密文格式错误")
        nonce, tag = head[4:16], head[16:48]
        h = hmac.new(mac_key, MAGIC + nonce, hashlib.sha256)
        with open(src, "rb") as f:
            f.seek(48)
            for block in iter(lambda: f.read(CHUNK), b""):
                h.update(block)
        expect = h.digest()
        if not hmac.compare_digest(tag, expect):
            raise ValueError("认证失败（数据被篡改或密钥错误）")
        # O_EXCL 独占创建目标：拒绝覆盖任何既有文件，消除检查-写入竞态
        fo, created = None, False
        try:
            fo = _create_private_file(dst)
            created = True
            with open(src, "rb") as fi, fo:
                fi.seek(48)
                counter = 0
                for block in iter(lambda: fi.read(CHUNK), b""):
                    fo.write(chacha20_xor(enc_key, counter, nonce, block))
                    counter = (counter + (len(block) + 63) // 64) & _M
        except Exception:
            if created:
                try:
                    os.remove(dst)
                except OSError:
                    pass
            raise

    # ---------- 工具 ----------
    @staticmethod
    def _safe_name(name):
        base = os.path.basename(str(name or "file")).strip() or "file"
        for ch in '\\/:*?"<>|':
            base = base.replace(ch, "_")
        return base[:120]

    def _atomic_json(self, path, obj):
        self._atomic_bytes(path, json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8"))

    def _atomic_bytes(self, path, data):
        ok_s, reason_s = self._guard_storage(path)
        if not ok_s:
            raise RuntimeError(reason_s)
        d = os.path.dirname(path)
        if d:
            ok_d, reason_d = self._guard_storage(d)
            if not ok_d:
                raise RuntimeError(reason_d)
            os.makedirs(d, exist_ok=True)
        tmp = path + ".tmp"
        ok_t, reason_t = self._guard_storage(tmp)
        if not ok_t:
            raise RuntimeError(reason_t)
        try:
            with _create_private_file(tmp) as f:
                f.write(data)
            ok_f, reason_f = self._guard_storage(tmp)
            if not ok_f:
                raise RuntimeError(reason_f)
            os.replace(tmp, path)
        except Exception:
            try:
                if os.path.isfile(tmp) and not os.path.islink(tmp):
                    os.remove(tmp)
            except OSError:
                pass
            raise
