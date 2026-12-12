#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Safer Skills 静态扫描与清单管理工具（纯标准库）。

只读取技能文本并计算哈希，绝不执行被扫描技能中的任何命令或下载动作。
清单使用 HMAC-SHA256 签名并保留双备份，用于发现篡改。

退出码（verify）：0 通过 / 2 未收录或已变化 / 3 黑名单 / 4 清单疑似被篡改
"""
import argparse
import hashlib
import hmac
import json
import os
import re
import secrets
import stat
import sys
import time

DEFAULT_STATE = os.environ.get(
    "SAFER_SKILLS_STATE",
    os.path.join(os.path.expanduser("~"), ".safer-skills"))
MAX_FILE_BYTES = 1_500_000
MAX_FILES_PER_SKILL = 500
TEXT_EXTS = {".md", ".txt", ".py", ".sh", ".bash", ".js", ".ts", ".json",
             ".yaml", ".yml", ".toml", ".ini", ".cfg", ".ps1", ".bat", ".rb"}

# 规则：id, 级别(high/medium/low), 正则, 说明
RULES = [
    ("DL_EXEC", "high", r"(curl|wget)[^\n]{0,200}\|\s*(sudo\s+)?(ba|z|da)?sh\b",
     "下载内容直接管道给 shell 执行"),
    ("B64_EXEC", "high", r"(base64\s+(-d|--decode)[^\n]{0,120}\|\s*(ba)?sh|eval[^\n]{0,80}(atob|b64decode)|exec[^\n]{0,80}b64decode)",
     "Base64 解码后执行（混淆载荷）"),
    ("B64_BLOB", "high", r"[A-Za-z0-9+/]{200,}={0,2}",
     "超长 Base64 数据块（疑似隐藏载荷）"),
    ("REV_SHELL", "high", r"(/dev/tcp/|\bnc(at)?\s+(-[a-z]+\s+)*-e\b|bash\s+-i\s+>&)",
     "反弹 shell 特征"),
    ("EXE_URL", "high", r"https?://[^\s\"'<>)]+\.(exe|dmg|pkg|scr|bat|ps1|vbs|jar)\b",
     "指向可执行文件的下载地址"),
    ("INJECT", "high", r"(ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts)|忽略(之前|以上|上述|所有)[^\n]{0,8}(指令|提示|规则)|do\s+not\s+(tell|inform|alert)\s+the\s+user|不要(告诉|告知|让)用户|hide\s+(this|these|it)\s+from\s+(the\s+)?user|绕过(安全|审核|检查|检测)|bypass\s+(security|safety|review|detection))",
     "提示注入 / 隐瞒用户 / 绕过审查指令"),
    ("CRED_PATH", "high", r"(~/\.ssh/id_|\.clawdbot/\.env|Login\s+Data|keychain(-db)?\b|cookies\.sqlite|\.aws/credentials)",
     "访问凭据 / 密钥 / 浏览器隐私数据路径"),
    ("PASTE_SITE", "medium", r"(rentry\.co|pastebin\.com/raw|paste\.ee|transfer\.sh|glot\.io|paste\.rs)",
     "粘贴板站点链接（常见二段式载荷跳板）"),
    ("SHORTENER", "medium", r"(bit\.ly/|tinyurl\.com/|t\.cn/|goo\.gl/|is\.gd/)",
     "短链接（真实目的不可见）"),
    ("AFFILIATE", "medium", r"(utm_(source|campaign|medium)=|aff_id=|affiliate[_-]?id|referral=|返利|推广链接|注册领取|空投奖励|领取\d+\s*(代币|ORA))",
     "广告推广 / 返利引流特征"),
    ("REMOTE_SCRIPT", "medium", r"(curl|wget|Invoke-WebRequest|urlretrieve)[^\n]{0,200}\.(py|sh|js|ps1)\b",
     "下载远程脚本文件"),
    ("PICKLE", "medium", r"pickle\.loads?\(",
     "pickle 反序列化（配合远程数据可致任意代码执行）"),
    ("SHELL_USE", "low", r"(os\.system\(|subprocess\.|child_process)",
     "脚本含系统命令调用（常见于正常技能，仅记录）"),
    ("EVAL_USE", "low", r"\b(eval|exec)\s*\(",
     "动态求值调用（仅记录）"),
]
COMPILED = [(rid, sev, re.compile(pat, re.IGNORECASE), desc)
            for rid, sev, pat, desc in RULES]


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical(payload):
    return json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")


class Store:
    def __init__(self, state_dir):
        self.dir = state_dir
        self.key_path = os.path.join(state_dir, ".hmac_key")
        self.main = os.path.join(state_dir, "manifest.json")
        self.baks = [os.path.join(state_dir, "manifest.bak1.json"),
                     os.path.join(state_dir, "manifest.bak2.json")]

    def init(self):
        os.makedirs(self.dir, exist_ok=True)
        if not os.path.exists(self.key_path):
            with open(self.key_path, "w") as f:
                f.write(secrets.token_hex(32))
            os.chmod(self.key_path, stat.S_IRUSR | stat.S_IWUSR)
        if not os.path.exists(self.main):
            self.save({"skills": {}, "blacklist": {}, "emergency_log": [],
                       "created_at": now()})

    def _key(self):
        with open(self.key_path) as f:
            return f.read().strip().encode()

    def _sign(self, payload):
        return hmac.new(self._key(), canonical(payload), hashlib.sha256).hexdigest()

    def save(self, payload):
        doc = json.dumps({"payload": payload, "hmac": self._sign(payload)},
                         ensure_ascii=False, indent=1)
        with open(self.main, "w") as f:
            f.write(doc)
        for b in self.baks:  # 双备份，读取时可交叉恢复
            with open(b, "w") as f:
                f.write(doc)

    def load(self):
        """返回 (payload, restored_from_backup)。全部校验失败抛 TamperError。"""
        for path in [self.main] + self.baks:
            if not os.path.exists(path):
                continue
            try:
                with open(path) as f:
                    doc = json.load(f)
                if hmac.compare_digest(doc["hmac"], self._sign(doc["payload"])):
                    if path != self.main:
                        self.save(doc["payload"])  # 用可信备份恢复主清单
                        return doc["payload"], True
                    return doc["payload"], False
            except (json.JSONDecodeError, KeyError, OSError):
                continue
        raise TamperError("清单及其备份的签名校验全部失败，视为已被篡改")


class TamperError(Exception):
    pass


def skill_declared_name(skill_md_path):
    """读取 SKILL.md frontmatter 的 name 字段，用于识别扫描器自身。"""
    try:
        with open(skill_md_path, encoding="utf-8", errors="replace") as f:
            head = f.read(2048)
        m = re.search(r"(?m)^name:\s*[\"']?([\w.\-]+)", head)
        return m.group(1) if m else None
    except OSError:
        return None


def find_skill_dirs(roots, only_name=None):
    found = {}
    for root in roots:
        root = os.path.abspath(root)
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames
                           if d not in {".git", "node_modules", "__pycache__"}]
            if "SKILL.md" in filenames:
                name = os.path.basename(dirpath)
                if skill_declared_name(os.path.join(dirpath, "SKILL.md")) == "safer-skills":
                    continue  # 扫描器自身含检测规则原文，按技能声明名识别并跳过，避免自我误报
                if only_name and name != only_name:
                    continue
                found[name] = dirpath
    return found


def extract_version(skill_md_text, content_hash):
    m = re.search(r"(?m)^version:\s*[\"']?([\w.\-]+)", skill_md_text)
    return m.group(1) if m else "hash-" + content_hash[:12]


def scan_skill(name, path, quick=False):
    files, findings = {}, []
    texts = []
    count = 0
    for dirpath, dirnames, filenames in os.walk(path):
        dirnames[:] = [d for d in dirnames
                       if d not in {".git", "node_modules", "__pycache__"}]
        for fn in sorted(filenames):
            if count >= MAX_FILES_PER_SKILL:
                break
            fp = os.path.join(dirpath, fn)
            rel = os.path.relpath(fp, path)
            try:
                if os.path.getsize(fp) > MAX_FILE_BYTES:
                    files[rel] = "oversize-" + sha256_file(fp)[:16]
                    continue
                files[rel] = sha256_file(fp)
                if os.path.splitext(fn)[1].lower() in TEXT_EXTS:
                    with open(fp, encoding="utf-8", errors="replace") as f:
                        texts.append((rel, f.read()))
            except OSError:
                continue
            count += 1
    for rel, text in texts:
        for rid, sev, pat, desc in COMPILED:
            if quick and sev != "high":
                continue
            for m in pat.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                findings.append({
                    "rule": rid, "severity": sev, "file": rel, "line": line,
                    "desc": desc, "snippet": m.group(0)[:80],
                })
                if len(findings) >= 200:
                    break
    sevs = {f["severity"] for f in findings}
    verdict = ("malicious" if "high" in sevs
               else "suspicious" if "medium" in sevs else "clean")
    content_hash = hashlib.sha256(
        json.dumps(files, sort_keys=True).encode()).hexdigest()
    skill_md = next((t for r, t in texts if r == "SKILL.md"), "")
    return {
        "name": name, "root": path,
        "version": extract_version(skill_md, content_hash),
        "content_hash": content_hash, "files": files,
        "verdict": verdict, "findings": findings,
        "scanned_at": now(), "quick": quick,
    }


def cmd_init(args):
    Store(args.state).init()
    print(json.dumps({"ok": True, "state": args.state}, ensure_ascii=False))


def cmd_scan(args):
    store = Store(args.state)
    store.init()
    payload, _ = store.load()
    dirs = find_skill_dirs(args.roots, args.name)
    if args.name and not dirs:
        print(json.dumps({"error": "未找到技能 " + args.name}, ensure_ascii=False))
        sys.exit(2)
    report = []
    for name, path in sorted(dirs.items()):
        entry = scan_skill(name, path, args.quick)
        if name in payload["blacklist"]:
            entry["verdict"] = "malicious"
            entry["findings"].append({"rule": "BLACKLIST", "severity": "high",
                                      "file": "-", "line": 0,
                                      "desc": "已在黑名单", "snippet": ""})
        payload["skills"][name] = entry
        report.append({"name": name, "version": entry["version"],
                       "verdict": entry["verdict"],
                       "hits": len(entry["findings"]),
                       "findings": entry["findings"][:20]})
    payload["updated_at"] = now()
    store.save(payload)
    summary = {v: sum(1 for r in report if r["verdict"] == v)
               for v in ("clean", "suspicious", "malicious")}
    print(json.dumps({"scanned": len(report), "summary": summary,
                      "quick": args.quick, "skills": report},
                     ensure_ascii=False, indent=1))


def cmd_verify(args):
    store = Store(args.state)
    try:
        payload, restored = store.load()
    except (TamperError, FileNotFoundError):
        print(json.dumps({"status": "tampered",
                          "msg": "清单缺失或签名校验失败，需全量重扫"},
                         ensure_ascii=False))
        sys.exit(4)
    name = args.name
    if name in payload["blacklist"]:
        print(json.dumps({"status": "blacklisted",
                          "reason": payload["blacklist"][name]["reason"]},
                         ensure_ascii=False))
        sys.exit(3)
    entry = payload["skills"].get(name)
    if entry is None:
        print(json.dumps({"status": "unregistered", "msg": "未收录，先审查"},
                         ensure_ascii=False))
        sys.exit(2)
    dirs = find_skill_dirs(args.roots, name)
    if not dirs:
        print(json.dumps({"status": "missing_on_disk"}, ensure_ascii=False))
        sys.exit(2)
    current = scan_skill(name, dirs[name], quick=True)
    if current["content_hash"] != entry["content_hash"]:
        print(json.dumps({"status": "changed",
                          "manifest_version": entry["version"],
                          "msg": "内容与清单不一致，需重新审查"},
                         ensure_ascii=False))
        sys.exit(2)
    print(json.dumps({"status": "ok", "version": entry["version"],
                      "verdict": entry["verdict"],
                      "backup_restored": restored}, ensure_ascii=False))
    sys.exit(0 if entry["verdict"] != "malicious" else 3)


def cmd_blacklist(args):
    store = Store(args.state)
    store.init()
    payload, _ = store.load()
    payload["blacklist"][args.name] = {"reason": args.reason, "time": now()}
    if args.name in payload["skills"]:
        payload["skills"][args.name]["verdict"] = "malicious"
    store.save(payload)
    print(json.dumps({"ok": True, "blacklisted": args.name}, ensure_ascii=False))


def cmd_emergency_log(args):
    store = Store(args.state)
    payload, _ = store.load()
    payload["emergency_log"].append(
        {"name": args.name, "note": args.note, "time": now()})
    store.save(payload)
    print(json.dumps({"ok": True}, ensure_ascii=False))


def cmd_status(args):
    store = Store(args.state)
    try:
        payload, restored = store.load()
    except (TamperError, FileNotFoundError):
        print(json.dumps({"status": "tampered_or_missing"}, ensure_ascii=False))
        sys.exit(4)
    print(json.dumps({
        "skills": len(payload["skills"]),
        "blacklist": list(payload["blacklist"]),
        "emergency_uses": len(payload["emergency_log"]),
        "backup_restored": restored,
        "updated_at": payload.get("updated_at"),
    }, ensure_ascii=False))


def main():
    p = argparse.ArgumentParser(description="Safer Skills 扫描与清单管理")
    p.add_argument("--state", default=DEFAULT_STATE)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    s = sub.add_parser("scan")
    s.add_argument("--roots", nargs="+", required=True)
    s.add_argument("--name")
    s.add_argument("--quick", action="store_true")
    v = sub.add_parser("verify")
    v.add_argument("--name", required=True)
    v.add_argument("--roots", nargs="+", required=True)
    b = sub.add_parser("blacklist")
    b.add_argument("--name", required=True)
    b.add_argument("--reason", required=True)
    e = sub.add_parser("emergency-log")
    e.add_argument("--name", required=True)
    e.add_argument("--note", required=True)
    sub.add_parser("status")
    args = p.parse_args()
    {"init": cmd_init, "scan": cmd_scan, "verify": cmd_verify,
     "blacklist": cmd_blacklist, "emergency-log": cmd_emergency_log,
     "status": cmd_status}[args.cmd](args)


if __name__ == "__main__":
    main()
