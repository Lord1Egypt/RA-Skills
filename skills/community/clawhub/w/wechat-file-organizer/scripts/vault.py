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


class Vault:
    """保险箱会话：持有一个 root 目录与内存中的解密密钥。"""

    def __init__(self, root, confirm_verifier=None):
        self.root = os.path.abspath(root)
        self._key = None                   # (enc_key, mac_key)，lock() 清除
        self._manifest = None              # 解锁后的明文清单 dict
        self._opened = []                  # open() 解密明文：(fid, path, 唯一子目录, 外层工作目录)
        self._lock = threading.RLock()
        # 实现级二次确认校验器：缺省为 None，即拒绝一切永久删除（不依赖浏览器 confirm）
        self.confirm_verifier = confirm_verifier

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
        return os.path.join(self.blob_dir, fid + ".bin")

    # ---------- 状态 ----------
    def exists(self):
        return os.path.isfile(self.meta_path)

    def unlocked(self):
        return self._key is not None and self._manifest is not None

    def status(self):
        return {"exists": self.exists(), "unlocked": self.unlocked(),
                "count": len(self._manifest.get("files", [])) if self.unlocked() else 0}

    def lock(self):
        with self._lock:
            cleaned = self.cleanup_temp()
            self._key = None
            self._manifest = None
            return {"ok": True, "cleaned": cleaned}

    def cleanup_temp(self, path=None, fid=None):
        """清理 open() 解密出的临时明文，并尝试删除已空的工作目录。

        path/fid 均为空时清理全部；返回实际删除的文件数。
        锁定保险箱、删除条目或打开失败时调用，避免明文长期残留在临时目录。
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
                    if p and os.path.isfile(p):
                        os.remove(p)
                        cleaned += 1
                except Exception:
                    pass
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
                os.makedirs(self.blob_dir, exist_ok=True)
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
                if not isinstance(p, str) or not os.path.isfile(p):
                    failed.append({"path": str(p), "error": "文件不存在"})
                    continue
                ap = os.path.abspath(p)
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
        try:
            wd = workdir or tempfile.mkdtemp(prefix="wfm_vault_")
            _harden_dir(wd)
            # 即使调用方指定了 workdir，也只在其中新建独占子目录写明文；
            # 永不覆盖 workdir 中已存在的同名文件。
            sub = tempfile.mkdtemp(prefix="wfm_vault_item_", dir=wd)
            _harden_dir(sub)
            safe = self._safe_name(entry.get("name") or fid)
            out = os.path.join(sub, safe)
            self._decrypt_file(self._blob_path(fid), out)
            with self._lock:
                if not any(x[1] == out for x in self._opened):
                    self._opened.append((fid, out, sub, wd))
            return {"ok": True, "path": out, "sha256": entry.get("sha256", "")}
        except Exception as e:
            try:
                if out and os.path.isfile(out):
                    os.remove(out)
                for d in (sub, wd):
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
        enc_key, mac_key = self._key
        nonce = os.urandom(12)
        h = hmac.new(mac_key, MAGIC + nonce, hashlib.sha256)
        tmp = dst + ".tmp"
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

    @staticmethod
    def _atomic_json(path, obj):
        Vault._atomic_bytes(path, json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8"))

    @staticmethod
    def _atomic_bytes(path, data):
        d = os.path.dirname(path)
        if d:
            os.makedirs(d, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
