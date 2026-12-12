#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared, read-only SAS installation discovery for statsoft-cli.

This module NEVER executes the SAS binary. It resolves installations from
filesystem / registry / environment / config only, and emits either JSON
(default) or a single TSV line (--format tsv) to stdout.

Discovery chain (ordered by priority):
  1. --explicit <path>          caller-supplied override (file or install dir)
  2. config.json > SAS.path     explicit user configuration (file or dir)
  3. environment variables      SAS_HOME / SAS_ROOT / SASHOME / SASDIR / SAS_INSTALL_DIR
  4. Windows registry           SAS Institute Inc. version keys + uninstall entries
  5. filesystem scan            version-agnostic walk across common roots/drives
  6. PATH                       sas.exe / sas / sas_en / sas_zh (last resort)

Multiple versions may be installed side by side. All are reported in
"installations"; "best" is the first high-priority hit (explicit/config/env/
registry), otherwise the highest version found by the scan.

Usage:
  python _sas_discover.py [--config PATH] [--explicit PATH] [--format json|tsv]
"""
import json
import os
import platform
import re
import sys

# winreg is Windows-only; imported at module scope so registry helpers can use it.
try:
    import winreg
except ImportError:
    winreg = None

EXE_NAMES = ("sas.exe", "sas", "sas_en", "sas_zh")
ENV_VARS = ("SAS_HOME", "SAS_ROOT", "SASHOME", "SASDIR", "SAS_INSTALL_DIR")
VERSION_SEGMENT_RE = re.compile(r"(?:SASFoundation|SASHome)[/\\](\d+(?:\.\d+)*)(?:[/\\]|$)", re.I)
ANY_VERSION_RE = re.compile(r"(?:^|/)(\d+(?:\.\d+)*)(?:/|$)")
HIGH_PRIORITY_SOURCES = ("explicit", "config", "env", "registry")


def _norm(path):
    return (path or "").replace("\\", "/").rstrip("/")


def version_from_path(path):
    """Extract a version from a SAS path, e.g. .../SASFoundation/9.4/sas.exe -> 9.4."""
    normalized = _norm(path)
    match = VERSION_SEGMENT_RE.search(normalized)
    if match:
        return match.group(1)
    match = ANY_VERSION_RE.search(normalized)
    return match.group(1) if match else "unknown"


def _candidate_forms(path):
    """Yield native and Git-Bash-style variants of a candidate path."""
    if not path:
        return
    cleaned = str(path).strip().strip('"')
    yield os.path.expanduser(os.path.expandvars(cleaned))
    # Git Bash mounts C:\ as /c/ — accept that form even under Windows Python.
    if platform.system() == "Windows":
        match = re.match(r"^/([A-Za-z])/(.*)$", cleaned)
        if match:
            yield match.group(1).upper() + ":/" + match.group(2)


def resolve_exe(candidate, allow_any_name=False):
    """Resolve a file or directory candidate to an actual sas executable path.

    File candidates must have a SAS engine basename (sas.exe/sas/sas_en/sas_zh)
    unless explicitly trusted (config/explicit), so registry hints cannot
    resolve to unrelated binaries such as sasdm.exe.
    """
    for form in _candidate_forms(candidate):
        if os.path.isfile(form):
            if allow_any_name or os.path.basename(form).lower() in EXE_NAMES:
                return os.path.normpath(form)
        if os.path.isdir(form):
            for name in EXE_NAMES:
                exe = os.path.join(form, name)
                if os.path.isfile(exe):
                    return os.path.normpath(exe)
            # SAS_HOME commonly points at the install root, with executables
            # nested under SASFoundation/<version>/. Probe one level down.
            for sub in ("SASFoundation", "SASHome"):
                base = os.path.join(form, sub)
                if not os.path.isdir(base):
                    continue
                for name in EXE_NAMES:
                    exe = os.path.join(base, name)
                    if os.path.isfile(exe):
                        return os.path.normpath(exe)
                try:
                    versions = sorted(os.listdir(base), reverse=True)
                except OSError:
                    continue
                for version in versions:
                    vdir = os.path.join(base, version)
                    if not os.path.isdir(vdir):
                        continue
                    for name in EXE_NAMES:
                        exe = os.path.join(vdir, name)
                        if os.path.isfile(exe):
                            return os.path.normpath(exe)
    return None


def _config_candidates(config_path):
    # An explicitly supplied config path is authoritative — do not silently
    # fall back to sibling copies, which may be stale (e.g. root vs scripts mirror).
    if config_path:
        if os.path.isfile(config_path):
            yield config_path
        return
    here = os.path.dirname(os.path.abspath(__file__))
    for path in (os.path.join(here, "..", "config.json"), os.path.join(here, "config.json")):
        if os.path.isfile(path):
            yield path


def config_paths(config_path):
    """Read SAS.path from config.json, accepting both forward and back slashes."""
    for path in _config_candidates(config_path):
        try:
            with open(path, "r", encoding="utf-8-sig") as handle:
                data = json.load(handle)
            sas = data.get("SAS") if isinstance(data, dict) else None
            if isinstance(sas, dict) and sas.get("path"):
                yield sas["path"]
        except (OSError, ValueError, TypeError):
            continue


def env_paths():
    for name in ENV_VARS:
        value = os.environ.get(name)
        if value:
            yield value, "env:" + name


def _read_reg_values(key, value_names, key_path, require_sas, results):
    """Collect install-location-like values from one registry key."""
    # PyHKEY (winreg) has no .values() — enumerate via EnumValue (Python 3 API).
    values = {}
    index = 0
    while True:
        try:
            name, value, _ = winreg.EnumValue(key, index)
        except OSError:
            break
        values[name] = value
        index += 1
    if require_sas:
        display = str(values.get("DisplayName", ""))
        if not re.search(r"\bSAS\b", display, re.I):
            return
    for name in value_names:
        raw = values.get(name)
        if raw is None:
            continue
        text = str(raw).strip()
        if text:
            results.append((text, "registry:" + key_path + "/" + name))


def registry_paths():
    if platform.system() != "Windows" or winreg is None:
        return
    bases = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\SAS Institute Inc.", False),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\SAS Institute Inc.", False),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\SAS Institute Inc.", False),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", True),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall", True),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", True),
    ]
    value_names = ("InstallLocation", "SAS_HOME", "InstallDir")
    out = []
    for hive, sub_key, require_sas in bases:
        try:
            root = winreg.OpenKey(hive, sub_key)
        except OSError:
            continue
        try:
            _read_reg_values(root, value_names, sub_key, require_sas, out)
            index = 0
            while True:
                try:
                    child_name = winreg.EnumKey(root, index)
                except OSError:
                    break
                index += 1
                child_path = sub_key + "\\" + child_name
                try:
                    child = winreg.OpenKey(hive, child_path)
                except OSError:
                    continue
                try:
                    _read_reg_values(child, value_names, child_path, require_sas, out)
                finally:
                    winreg.CloseKey(child)
        finally:
            winreg.CloseKey(root)
    for path, source in out:
        yield path, source


def filesystem_roots():
    """Common SAS install roots, version-agnostic (no hardcoded version dirs)."""
    roots = []
    if platform.system() == "Windows":
        for letter in "CDEFGHIJKLMNOPQRSTUVWXYZ":
            drive = letter + ":\\"
            if not os.path.isdir(drive):
                continue
            for rel in (
                "SASHome",
                "SASFoundation",
                "Program Files\\SASHome",
                "Program Files\\SASFoundation",
                "Program Files (x86)\\SASFoundation",
                "Program Files (x86)\\SASHome",
                "SAS",
            ):
                roots.append(os.path.join(drive, rel))
    else:
        roots.extend([
            "/opt/SASFoundation",
            "/opt/SASHome",
            "/usr/local/SASFoundation",
            "/Applications/SASFoundation",
            os.path.expanduser("~/SASFoundation"),
        ])
    return roots


def _walk_install_dir(path, source, emit):
    """Emit a directory candidate plus its immediate version/SASFoundation children."""
    if not os.path.isdir(path):
        return
    emit(path, source)
    try:
        children = sorted(os.listdir(path), reverse=True)
    except OSError:
        return
    for name in children:
        child = os.path.join(path, name)
        if not os.path.isdir(child):
            continue
        emit(child, "scan:" + child)
        if name.lower() in ("sasfoundation", "sashome"):
            try:
                grandchildren = sorted(os.listdir(child), reverse=True)
            except OSError:
                continue
            for grand in grandchildren:
                grand_path = os.path.join(child, grand)
                if os.path.isdir(grand_path):
                    emit(grand_path, "scan:" + grand_path)


def path_candidates():
    for name in EXE_NAMES:
        from shutil import which
        found = which(name)
        if found:
            yield found, "path:" + name


def discover(explicit=None, config_path=None, include_path=True):
    """Return (installations, best) where each item has path/version/source."""
    candidates = []

    def add(value, source):
        if value:
            candidates.append((value, source))

    if explicit:
        add(explicit, "explicit")
    else:
        for value in config_paths(config_path):
            add(value, "config")
    for value, source in env_paths():
        add(value, source)
    for value, source in registry_paths():
        add(value, source)
    for root in filesystem_roots():
        _walk_install_dir(root, "scan:" + root, add)
    if include_path:
        for value, source in path_candidates():
            add(value, source)

    installations = []
    seen = set()
    for raw, source in candidates:
        # Explicit caller/config paths are trusted; auto-discovered hints must
        # resolve to a SAS engine basename (see resolve_exe).
        trusted = source in ("explicit", "config")
        exe = resolve_exe(raw, allow_any_name=trusted)
        if not exe:
            continue
        key = os.path.normcase(os.path.abspath(exe))
        if key in seen:
            continue
        seen.add(key)
        installations.append({
            "path": exe,
            "version": version_from_path(exe),
            "source": source,
        })

    best = None
    for item in installations:
        if any(item["source"].startswith(prefix) for prefix in HIGH_PRIORITY_SOURCES):
            best = item
            break
    if best is None and installations:
        def version_key(item):
            try:
                parts = tuple(int(p) for p in item["version"].split("."))
            except (ValueError, AttributeError):
                parts = (0,)
            return parts + (0,) * (4 - len(parts))
        best = sorted(installations, key=version_key, reverse=True)[0]
    return installations, best


def main(argv):
    explicit = None
    config_path = None
    output_format = "json"
    index = 1
    while index < len(argv):
        arg = argv[index]
        if arg == "--explicit" and index + 1 < len(argv):
            explicit = argv[index + 1]
            index += 2
        elif arg == "--config" and index + 1 < len(argv):
            config_path = argv[index + 1]
            index += 2
        elif arg == "--format" and index + 1 < len(argv):
            output_format = argv[index + 1]
            index += 2
        elif arg in ("-h", "--help"):
            print(__doc__)
            return 0
        else:
            sys.stderr.write("Unknown argument ignored: %s\n" % arg)
            index += 1

    installations, best = discover(explicit=explicit, config_path=config_path)
    payload = {
        "found": best is not None,
        "installations": installations,
        "best": best,
    }
    if output_format == "tsv":
        if best:
            print("%s\t%s\t%s" % (best["path"], best["version"], best["source"]))
        return 0
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
