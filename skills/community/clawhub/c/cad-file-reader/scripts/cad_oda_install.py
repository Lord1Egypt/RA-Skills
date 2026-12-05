#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ODA File Converter 自动获取与安装。

为什么需要它：DWG→DXF 只有 ODA 转得干净。LibreDWG(dwg2dxf) 会丢掉天正代理对象和块
定义——天正图上几百个标高/坐标标注转到手就是空白。用户机器上没装 ODA 时，此前只能
停在「请自行去官网下载」；而 ODA 官网要填表才能拿链接，对普通用户是硬门槛。

实际可行：ODA 官方对 File Converter 提供**匿名 guest 直链**
（`https://www.opendesign.com/guestfiles/get?filename=<包名>`，301 到 S3 带签名 URL），
实测 curl 可直接下（macOS arm64 包 77.8 MB、Linux AppImage 81.1 MB）。本模块就用它。

安装方式按平台取最"无交互"的一种：

| 平台 | 包 | 安装动作 |
|---|---|---|
| macOS | `.dmg` | `hdiutil attach` → 拷 `.app` 到 `/Applications`（不可写退 `~/Applications`）→ `detach` |
| Windows | `.msi` | `msiexec /i .. /qn /norestart`（静默） |
| Linux | `.AppImage` | 放到 `~/.local/bin/`，`chmod +x`；FUSE 不可用时解包用其中 `AppRun` |

约束：
- **只从 opendesign.com 官方域名下**，不碰第三方镜像。
- 下载后校验文件魔数（dmg 的 `koly` 尾块 / msi 的 OLE 头 / AppImage 的 ELF 头），
  对不上就删掉报错，不装来路不明的二进制。
- 关闭方式：`--no-auto-install`、环境变量 `CAD_ODA_AUTO_INSTALL=0`。
"""

from __future__ import annotations

import os
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

GUEST_BASE = "https://www.opendesign.com/guestfiles/get?filename="

# 包名按 (系统, 架构) 取；文件名取自 ODA 官网 guest 页面，改版时只需改这里
PACKAGES = {
    ("darwin", "arm64"): ("ODAFileConverter_QT6_macOsX_arm64_15.0dll.dmg", "dmg"),
    ("darwin", "x86_64"): ("ODAFileConverter_QT6_macOsX_x64_15.0dll.dmg", "dmg"),
    ("windows", "amd64"): ("ODAFileConverter_QT6_vc16_amd64dll.msi", "msi"),
    ("windows", "x86_64"): ("ODAFileConverter_QT6_vc16_amd64dll.msi", "msi"),
    ("linux", "x86_64"): ("ODAFileConverter_QT6_lnxX64_11dll.AppImage", "appimage"),
    ("linux", "amd64"): ("ODAFileConverter_QT6_lnxX64_11dll.AppImage", "appimage"),
}

# 已装 ODA 的常见位置（只用于安装后自检，查找仍以 read_cad 的探测为准）
_SEARCH = [
    "/Applications/ODAFileConverter.app/Contents/MacOS/ODAFileConverter",
    "~/Applications/ODAFileConverter.app/Contents/MacOS/ODAFileConverter",
    "~/.local/bin/ODAFileConverter",
    "~/.local/share/oda-file-converter/AppRun",
    "/opt/oda-file-converter/ODAFileConverter",
    r"C:\Program Files\ODA\ODAFileConverter 27.10\ODAFileConverter.exe",
    r"C:\Program Files\ODA\ODAFileConverter\ODAFileConverter.exe",
]


def _norm_arch(machine: str) -> str:
    m = (machine or "").lower()
    if m in ("arm64", "aarch64"):
        return "arm64"
    if m in ("x86_64", "amd64", "x64"):
        return "x86_64"
    return m


def pick_package() -> tuple[str, str] | tuple[None, None]:
    """按当前平台选包名。不支持的组合返回 (None, None)，由调用方给手动指引。"""
    sysname = platform.system().lower()
    sysname = {"darwin": "darwin", "windows": "windows", "linux": "linux"}.get(sysname, sysname)
    arch = _norm_arch(platform.machine())
    for key in ((sysname, arch), (sysname, "amd64" if arch == "x86_64" else arch)):
        if key in PACKAGES:
            return PACKAGES[key]
    return None, None


def find_installed() -> str | None:
    """装完后的自检用；返回可执行文件路径。"""
    for raw in _SEARCH:
        p = Path(raw).expanduser()
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
    for name in ("ODAFileConverter", "ODAFileConverter.exe"):
        hit = shutil.which(name)
        if hit:
            return hit
    return None


def _verify_magic(path: Path, kind: str) -> str:
    """校验下载物是不是真的安装包。返回空串表示通过。"""
    try:
        with open(path, "rb") as f:
            head = f.read(8)
            if kind == "dmg":
                f.seek(-512, os.SEEK_END)
                tail = f.read(4)
                # UDIF 镜像尾部有 512 字节 koly 块
                return "" if tail == b"koly" else "dmg 尾部不是 koly 块，可能下到的是网页而不是镜像"
            if kind == "appimage":
                return "" if head[:4] == b"\x7fELF" else "不是 ELF 可执行文件"
            if kind == "msi":
                return "" if head[:4] == b"\xd0\xcf\x11\xe0" else "不是 OLE/MSI 文件（可能下到的是网页）"
    except OSError as exc:
        return f"读取失败：{exc}"
    return ""


def _cache_dir() -> Path:
    """安装包缓存目录：必须落在**用户私有**目录，权限 0700。

    不能再用 `tempfile.gettempdir()`（macOS 上就是 /tmp）：那是全局可写目录，任何本地进程
    都能预置一个同名 DMG/MSI/AppImage，而本模块会把缓存里的文件直接交给
    `hdiutil attach` / `msiexec /i` 执行——等于把安装权交给第一个往 /tmp 写文件的人。
    换到 home 下之后，预置需要先拿到该用户权限，等于把攻击前提从「同机任意进程」
    提高到「已经能以该用户身份写文件」，那不是本模块能防的范畴，但边界必须划清。

    可用 `CAD_ODA_CACHE` 显式覆盖（例如放到受控的共享缓存）。
    """
    env = os.environ.get("CAD_ODA_CACHE", "").strip()
    if env:
        d = Path(env).expanduser()
    elif sys.platform == "darwin":
        d = Path.home() / "Library" / "Caches" / "cad-file-reader" / "oda"
    elif os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        d = Path(base) / "cad-file-reader" / "oda"
    else:
        base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
        d = Path(base) / "cad-file-reader" / "oda"
    d.mkdir(parents=True, exist_ok=True)
    try:
        d.chmod(0o700)
    except OSError:
        pass
    return d


def _sha256_of(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _ledger_path(cache: Path) -> Path:
    return cache / "SHA256SUMS.local.json"


def _recorded_hash(cache: Path, name: str) -> str:
    """本机台账里记的这个包的哈希；没有记录就返回空串（当作不可复用）。"""
    import json
    try:
        return str(json.loads(_ledger_path(cache).read_text(encoding="utf-8")).get(name, "") or "")
    except (OSError, ValueError):
        return ""


def _record_hash(cache: Path, name: str, digest: str) -> None:
    import json
    p = _ledger_path(cache)
    try:
        data = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
        if not isinstance(data, dict):
            data = {}
    except (OSError, ValueError):
        data = {}
    data[name] = digest
    try:
        p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass


def _cache_file_trusted(path: Path) -> bool:
    """缓存里的安装包是否「只可能由本用户写入」。

    台账（SHA-256）只能证明「这份字节和当初下载的一致」，证明不了「这份字节是本用户放的」——
    若缓存目录被同组或他人写开，对方可以先放一个包、再改台账。所以复用前再判一次文件归属：
    POSIX 下属主必须是当前 uid，且同组/他人无写位。Windows 不走 posix 权限位，私有目录
    `%LOCALAPPDATA%` 已由系统 ACL 兜住，这里直接放行。
    """
    if os.name == "nt":
        return True
    try:
        st = path.stat()
    except OSError:
        return False
    if hasattr(os, "getuid") and st.st_uid != os.getuid():
        return False
    return not (st.st_mode & (stat.S_IWGRP | stat.S_IWOTH))


def download(kind: str, name: str, dest_dir: Path, *, timeout: int = 900,
             log=print) -> Path:
    """从 ODA 官方 guest 直链下载（断点续传 + 魔数校验 + 失败重试）。

    续传不是锦上添花：实测国内链路拉 78 MB 的 dmg 只有 ~150 KB/s，中途断一次要重来
    七八分钟。所以先写 `.part`，下次带 Range 接着下，校验通过才改名。
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / name
    part = dest_dir / (name + ".part")
    # 复用已有安装包要同时满足三条：魔数对得上、台账里有它的 SHA-256、文件归属可信。
    # 只凭「文件大小 > 1MB + 魔数正确」就交给安装器是不够的——DMG 的 koly 尾块和 MSI 的
    # OLE 头都能被伪造，真正的判据是「这份字节就是我们当初下载的那份」。
    if dest.is_file() and dest.stat().st_size > 1 << 20 and not _verify_magic(dest, kind):
        known = _recorded_hash(dest_dir, name)
        if not known:
            log(f"缓存里的 {dest.name} 没有本机台账记录，不复用，重新下载")
        elif not _cache_file_trusted(dest):
            log(f"缓存里的 {dest.name} 属主或权限不对（非本用户 / 同组或他人可写），不复用")
        elif _sha256_of(dest) == known:
            log(f"复用已下载的 {dest.name}（{dest.stat().st_size/1048576:.1f} MB，SHA-256 已核对）")
            return dest
        else:
            log(f"缓存里的 {dest.name} 与台账记录的 SHA-256 不符，不复用")

    url = GUEST_BASE + name
    last = ""
    for attempt in (1, 2, 3):
        have = part.stat().st_size if part.exists() else 0
        headers = {"User-Agent": "cad-file-reader"}
        if have:
            headers["Range"] = f"bytes={have}-"
        try:
            if not have:
                log(f"下载 ODA File Converter（{name}，约 80 MB）…")
            else:
                log(f"续传 {name}，已有 {have/1048576:.1f} MB…")
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                # 服务端不认 Range 时（回 200）只能从头写
                if have and resp.status != 206:
                    have = 0
                total = int(resp.headers.get("Content-Length") or 0)
                total = total + have if total else 0
                done = have
                step = done
                mode = "ab" if have else "wb"
                with open(part, mode) as out:
                    while True:
                        chunk = resp.read(1 << 20)
                        if not chunk:
                            break
                        out.write(chunk)
                        done += len(chunk)
                        if total and done >= step + max(total // 5, 1 << 20):
                            step = done
                            log(f"  {done*100//total}%  {done/1048576:.0f}/{total/1048576:.0f} MB")
            bad = _verify_magic(part, kind)
            if bad:
                part.unlink(missing_ok=True)
                raise RuntimeError(bad)
            part.replace(dest)
            digest = _sha256_of(dest)
            _record_hash(dest_dir, name, digest)
            log(f"  下载完成 {dest.stat().st_size/1048576:.1f} MB"
                f"（SHA-256 {digest[:16]}… 已记入本机台账，下次复用会核对）")
            return dest
        except (urllib.error.URLError, TimeoutError, OSError, RuntimeError) as exc:
            last = f"{type(exc).__name__}: {exc}"
            log(f"  第 {attempt} 次失败：{last}")
    raise RuntimeError(f"下载失败（已试 3 次）：{last}")


def _run(cmd: list[str], timeout: int = 600) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, f"{type(exc).__name__}: {exc}"


def _install_macos(pkg: Path, target_root: Path | None, log=print) -> str | None:
    """挂载 dmg → 拷 .app → 卸载。target_root 为空时优先 /Applications。"""
    mnt = Path(tempfile.mkdtemp(prefix="oda-mnt-"))
    rc, out = _run(["hdiutil", "attach", "-nobrowse", "-readonly", "-quiet",
                    "-mountpoint", str(mnt), str(pkg)])
    if rc != 0:
        return None
    try:
        apps = list(mnt.glob("*.app"))
        if not apps:
            log("  dmg 里没找到 .app")
            return None
        src = apps[0]
        roots = [target_root] if target_root else [Path("/Applications"), Path.home() / "Applications"]
        for root in roots:
            try:
                root.mkdir(parents=True, exist_ok=True)
                dst = root / src.name
                if dst.exists():
                    shutil.rmtree(dst, ignore_errors=True)
                # ditto 比 shutil.copytree 更能保住 bundle 的符号链接与权限位
                rc2, out2 = _run(["ditto", str(src), str(dst)])
                if rc2 != 0:
                    log(f"  ditto 失败：{out2.strip()[:160]}")
                    continue
                exe = dst / "Contents" / "MacOS" / "ODAFileConverter"
                # 不自动跑 `xattr -dr com.apple.quarantine`。
                # 那一步等于替用户关掉 Gatekeeper 对「从网上下载的未签名应用」的校验，
                # 静默流程是好用了，但也把一个本该由用户判断的决定做掉了。改为装完只探测
                # 一次能否运行，跑不动就把放行命令原样打给用户，由他自己决定。
                if exe.is_file():
                    log(f"  已安装到 {dst}")
                    rc3, _ = _run([str(exe), "--version"], timeout=60)
                    if rc3 != 0:
                        log("  提示：macOS 可能因隔离属性拦下首次运行。确认来源无误后，"
                            f"自行执行：xattr -dr com.apple.quarantine \"{dst}\"")
                    return str(exe)
            except OSError as exc:
                log(f"  写入 {root} 失败：{exc}")
                continue
        return None
    finally:
        _run(["hdiutil", "detach", str(mnt), "-quiet"], timeout=120)
        shutil.rmtree(mnt, ignore_errors=True)


def _install_windows(pkg: Path, target_root: Path | None, log=print) -> str | None:
    cmd = ["msiexec", "/i", str(pkg), "/qn", "/norestart"]
    if target_root:
        cmd += [f"INSTALLDIR={target_root}"]
    rc, out = _run(cmd, timeout=900)
    if rc not in (0, 3010):
        log(f"  msiexec 返回 {rc}：{out.strip()[:200]}")
        return None
    return find_installed()


def _install_linux(pkg: Path, target_root: Path | None, log=print) -> str | None:
    bindir = target_root or (Path.home() / ".local" / "bin")
    bindir.mkdir(parents=True, exist_ok=True)
    dst = bindir / "ODAFileConverter"
    shutil.copyfile(pkg, dst)
    dst.chmod(dst.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    # AppImage 依赖 FUSE；没有 FUSE 的机器直接跑会报错，退化成解包运行
    rc, _ = _run([str(dst), "--appimage-version"], timeout=60)
    if rc != 0:
        extract_dir = Path.home() / ".local" / "share" / "oda-file-converter"
        shutil.rmtree(extract_dir, ignore_errors=True)
        extract_dir.mkdir(parents=True, exist_ok=True)
        rc2, out2 = _run([str(dst), "--appimage-extract"], timeout=600)
        if rc2 != 0:
            log(f"  AppImage 解包失败（缺 FUSE？）：{out2.strip()[:160]}")
            return str(dst) if dst.exists() else None
        src_dir = Path.cwd() / "squashfs-root"
        if src_dir.is_dir():
            for item in src_dir.iterdir():
                shutil.move(str(item), str(extract_dir / item.name))
            shutil.rmtree(src_dir, ignore_errors=True)
        apprun = extract_dir / "AppRun"
        if apprun.is_file():
            apprun.chmod(0o755)
            return str(apprun)
    return str(dst)


def ensure_oda(*, allow_install: bool = True, target_root: str | Path | None = None,
               force: bool = False, timeout: int = 900, log=print) -> tuple[str | None, str]:
    """保证有可用的 ODA。返回 (可执行路径 | None, 说明)。已装则直接返回。"""
    if not force:
        hit = find_installed()
        if hit:
            return hit, f"已安装：{hit}"

    if not allow_install:
        return None, "本机没有 ODA File Converter，且按设置没有自动安装"

    name, kind = pick_package()
    if not name:
        return None, (f"当前平台 {platform.system()} / {platform.machine()} 没有官方 File Converter 包，"
                      "需要手动安装（ODA 官网 → ODA File Converter）")

    root = Path(target_root).expanduser() if target_root else None
    cache = _cache_dir()
    try:
        pkg = download(kind, name, cache, timeout=timeout, log=log)
    except RuntimeError as exc:
        return None, f"{exc}。可手动安装：https://www.opendesign.com/guestfiles/oda_file_converter"

    log(f"安装 ODA File Converter（{kind}）…")
    installer = {"dmg": _install_macos, "msi": _install_windows,
                 "appimage": _install_linux}.get(kind)
    exe = installer(pkg, root, log=log) if installer else None
    if exe and Path(exe).is_file():
        return exe, f"已自动安装：{exe}"
    return None, ("安装未完成（可能权限不足或安装器被拦截）。"
                  "可手动安装：https://www.opendesign.com/guestfiles/oda_file_converter")


def auto_install_enabled() -> bool:
    """默认开：用户明确要求「没装就自动装」。环境变量置 0/false/no 关闭。"""
    return str(os.environ.get("CAD_ODA_AUTO_INSTALL", "1")).strip().lower() not in (
        "0", "false", "no", "off")


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(
        prog="cad_oda_install",
        description="检查/自动安装 ODA File Converter（DWG→DXF 转换器，天正图必需）")
    ap.add_argument("--check", action="store_true", help="只检查是否已安装")
    ap.add_argument("--force", action="store_true", help="已装也重新下载安装")
    ap.add_argument("--target-dir", help="安装到指定目录（默认系统标准位置）")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)
    log = (lambda *_: None) if args.quiet else print

    if args.check:
        hit = find_installed()
        if hit:
            print(f"已安装：{hit}")
            return 0
        name, kind = pick_package()
        print("未安装 ODA File Converter")
        if name:
            print(f"本机对应包：{name}（{kind}）—— 去掉 --check 即可自动安装")
        else:
            print(f"当前平台 {platform.system()}/{platform.machine()} 无官方包，需手动安装")
        return 1

    exe, note = ensure_oda(allow_install=True, target_root=args.target_dir,
                           force=args.force, log=log)
    print(note)
    return 0 if exe else 2


if __name__ == "__main__":
    raise SystemExit(main())
