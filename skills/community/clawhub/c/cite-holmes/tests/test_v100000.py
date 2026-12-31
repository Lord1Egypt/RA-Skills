#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v10.0.0 可验证审计包锁（F110）——--bundle / --verify-bundle。

锁面：bundle 默认路径与自定义路径/manifest 字段（format/version/profile/offline/
input 指纹/files 哈希大小）/产物含 sidecar 与导出/离线验包 PASS/篡改（改文件/
多余文件/缺文件/缺 manifest/非 zip）/manifest 路径非法/重复/HMAC 签名正反/
确定性 manifest（两次运行 files 哈希一致）/SKILL 披露/预算/双副本。"""
import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402

_REFS = [
    {"title": "A Good Paper Title Here", "doi": "10.1000/abc", "source": "J",
     "year": 2023},
    {"title": "A Bare Title With No Identifier", "year": 2022},
]


def _write_refs(d):
    p = os.path.join(d, "refs.json")
    json.dump(_REFS, open(p, "w", encoding="utf-8"))
    return p


def _run(args):
    buf, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
        rc = vr.main_with_args(args)
    return rc, buf.getvalue(), err.getvalue()


def _rewrite_zip(src, dst, replace=None, add=None, drop=None):
    replace = replace or {}
    add = add or {}
    drop = drop or set()
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w") as zout:
        for it in zin.infolist():
            if it.filename in drop:
                continue
            data = replace[it.filename] if it.filename in replace else zin.read(it.filename)
            zout.writestr(it, data)
        for nm, data in add.items():
            zout.writestr(nm, data)




def _mk_manifest(files, **extra):
    m = {"format": "cite-holmes-audit-bundle/1", "version": "9.9.0",
         "created_utc": "2026-01-01T00:00:00Z", "profile": "general",
         "offline": True, "inputs": [{"kind": "refs", "sha256": "0" * 64,
                                      "size": 0}], "files": files}
    m.update(extra)
    return m


class F110_BundleCreate(unittest.TestCase):
    def test_bundle_default_path_and_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            refs = _write_refs(d)
            out = os.path.join(d, "r.md")
            jp = os.path.join(d, "r.json")
            rc, so, se = _run(["--refs", refs, "--offline", "--bundle",
                               "--out", out, "--json-out", jp])
            self.assertEqual(rc, 0)
            self.assertIn("[bundle] 审计包", so)
            bp = os.path.join(d, "r.bundle.zip")
            self.assertTrue(os.path.isfile(bp))
            with zipfile.ZipFile(bp) as zf:
                names = sorted(zf.namelist())
                self.assertEqual(names, ["manifest.json", "r.json", "r.md"])
                m = json.loads(zf.read("manifest.json").decode("utf-8"))
                self.assertEqual(m["format"], "cite-holmes-audit-bundle/1")
                self.assertEqual(m["version"], vr.VERSION)
                self.assertEqual(m["profile"], "general")
                self.assertTrue(m["offline"])
                self.assertEqual(m["inputs"][0]["kind"], "refs")
                self.assertEqual(m["inputs"][0]["sha256"],
                                 hashlib.sha256(open(refs, "rb").read()).hexdigest())
                self.assertEqual([f["path"] for f in m["files"]], ["r.json", "r.md"])
                for f in m["files"]:
                    data = zf.read(f["path"])
                    self.assertEqual(f["size"], len(data))
                    self.assertEqual(f["sha256"], hashlib.sha256(data).hexdigest())
                self.assertNotIn("signature", m)
            rc2, so2, _ = _run(["--verify-bundle", bp])
            self.assertEqual(rc2, 0)
            self.assertIn("[bundle] PASS", so2)
            self.assertIn("未签名", so2)

    def test_sidecars_and_exports_included_and_custom_out(self):
        with tempfile.TemporaryDirectory() as d:
            refs = _write_refs(d)
            out = os.path.join(d, "r.md")
            bp = os.path.join(d, "sub", "custom.zip")
            rc, so, _ = _run(["--refs", refs, "--offline", "--bundle",
                              "--bundle-out", bp, "--format-audit",
                              "--export", "csv", "--out", out,
                              "--json-out", os.path.join(d, "r.json")])
            self.assertEqual(rc, 0)
            self.assertTrue(os.path.isfile(bp))
            with zipfile.ZipFile(bp) as zf:
                names = sorted(zf.namelist())
                self.assertIn("r.FORMAT.md", names)
                self.assertIn("r.csv", names)
                self.assertIn("r.md", names)
                self.assertIn("r.json", names)
            self.assertEqual(_run(["--verify-bundle", bp])[0], 0)

    def test_claims_input_and_deterministic_files(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "c.md")
            claims = json.dumps([_REFS[0]], ensure_ascii=False)
            rc, _, _ = _run(["--claims", claims, "--offline", "--bundle",
                             "--out", out, "--json-out", os.path.join(d, "c.json")])
            self.assertEqual(rc, 0)
            bp = os.path.join(d, "c.bundle.zip")
            with zipfile.ZipFile(bp) as zf:
                m1 = json.loads(zf.read("manifest.json").decode("utf-8"))
            self.assertEqual(m1["inputs"][0]["kind"], "claims")
            self.assertEqual(m1["inputs"][0]["sha256"],
                             hashlib.sha256(claims.encode("utf-8")).hexdigest())
            rc, _, _ = _run(["--claims", claims, "--offline", "--bundle",
                             "--out", out, "--json-out", os.path.join(d, "c.json")])
            self.assertEqual(rc, 0)
            with zipfile.ZipFile(bp) as zf:
                m2 = json.loads(zf.read("manifest.json").decode("utf-8"))
            self.assertEqual(m1["files"], m2["files"])  # 同产物哈希确定


class F110_SignAndVerify(unittest.TestCase):
    def _make(self, d, sign=False):
        refs = _write_refs(d)
        args = ["--refs", refs, "--offline", "--bundle",
                "--out", os.path.join(d, "r.md"),
                "--json-out", os.path.join(d, "r.json")]
        keyp = os.path.join(d, "key.txt")
        if sign:
            open(keyp, "w", encoding="utf-8").write("secret-key-123\n")
            args += ["--bundle-key", keyp]
        rc, _, _ = _run(args)
        self.assertEqual(rc, 0)
        return os.path.join(d, "r.bundle.zip"), keyp

    def test_hmac_sign_roundtrip_and_failures(self):
        with tempfile.TemporaryDirectory() as d:
            bp, keyp = self._make(d, sign=True)
            with zipfile.ZipFile(bp) as zf:
                m = json.loads(zf.read("manifest.json").decode("utf-8"))
            self.assertEqual(m["signature"]["alg"], "HMAC-SHA256")
            self.assertEqual(len(m["signature"]["value"]), 64)
            rc, so, _ = _run(["--verify-bundle", bp, "--bundle-key", keyp])
            self.assertEqual(rc, 0)
            self.assertIn("签名校验 OK", so)
            # 无 key 验已签名包 → 失败
            rc2, _, se2 = _run(["--verify-bundle", bp])
            self.assertEqual(rc2, 2)
            self.assertIn("须提供 --bundle-key", se2)
            # 错 key → 失败
            badk = os.path.join(d, "badkey.txt")
            open(badk, "w", encoding="utf-8").write("wrong-key\n")
            rc3, _, se3 = _run(["--verify-bundle", bp, "--bundle-key", badk])
            self.assertEqual(rc3, 2)
            self.assertIn("签名校验失败", se3)

    def test_unsigned_with_key_fails(self):
        with tempfile.TemporaryDirectory() as d:
            bp, keyp = self._make(d, sign=False)
            rc, _, se = _run(["--verify-bundle", bp, "--bundle-key", keyp])
            self.assertEqual(rc, 2)
            self.assertIn("未签名", se)

    def test_tamper_and_malformed_detection(self):
        with tempfile.TemporaryDirectory() as d:
            bp, _ = self._make(d, sign=False)
            t1 = os.path.join(d, "tamper1.zip")
            with zipfile.ZipFile(bp) as zf:
                orig = zf.read("r.md")
            tampered = bytes([orig[0] ^ 0x01]) + orig[1:]  # 同字节数改一字节
            _rewrite_zip(bp, t1, replace={"r.md": tampered})
            rc, _, se = _run(["--verify-bundle", t1])
            self.assertEqual(rc, 2)
            self.assertIn("哈希不符", se)
            t2 = os.path.join(d, "extra.zip")
            _rewrite_zip(bp, t2, add={"extra.txt": b"x"})
            rc2, _, se2 = _run(["--verify-bundle", t2])
            self.assertEqual(rc2, 2)
            self.assertIn("未登记文件", se2)
            t3 = os.path.join(d, "missing.zip")
            _rewrite_zip(bp, t3, drop={"r.json"})
            rc3, _, se3 = _run(["--verify-bundle", t3])
            self.assertEqual(rc3, 2)
            self.assertIn("缺少文件", se3)
            t4 = os.path.join(d, "nomani.zip")
            _rewrite_zip(bp, t4, drop={"manifest.json"})
            rc4, _, se4 = _run(["--verify-bundle", t4])
            self.assertEqual(rc4, 2)
            self.assertIn("manifest.json", se4)
            bad = os.path.join(d, "not.zip")
            open(bad, "wb").write(b"not a zip")
            rc5, _, se5 = _run(["--verify-bundle", bad])
            self.assertEqual(rc5, 2)
            self.assertIn("不是有效的审计包", se5)
            # manifest 路径穿越 / 重复路径拒绝
            _m = _mk_manifest([{"path": "../evil", "sha256": "0" * 64, "size": 1}])
            with zipfile.ZipFile(os.path.join(d, "evil.zip"), "w") as zf:
                zf.writestr("manifest.json", json.dumps(_m))
            ok, msg = vr._verify_bundle_file(os.path.join(d, "evil.zip"))
            self.assertFalse(ok)
            self.assertIn("路径非法", msg)

    def test_signed_manifest_tamper_fails_signature(self):
        with tempfile.TemporaryDirectory() as d:
            bp, keyp = self._make(d, sign=True)
            with zipfile.ZipFile(bp) as zf:
                m = json.loads(zf.read("manifest.json").decode("utf-8"))
            m["version"] = "0.0.0"
            t = os.path.join(d, "sig_tamper.zip")
            _rewrite_zip(bp, t, replace={"manifest.json":
                                         json.dumps(m).encode("utf-8")})
            rc, _, se = _run(["--verify-bundle", t, "--bundle-key", keyp])
            self.assertEqual(rc, 2)
            self.assertIn("签名校验失败", se)


class F110_AuditFixes(unittest.TestCase):
    """v10.0.0 审计必修回归锁：异常映射/上限/重复与目录条目/路径冲突/文件名
    安全/签名形态/来源字段校验/输入指纹/产物收集/早退提示/密钥早检。"""

    def _run_bundle(self, d, extra=None, out_name="r.md"):
        refs = _write_refs(d)
        out = os.path.join(d, out_name)
        args = ["--refs", refs, "--offline", "--bundle", "--out", out,
                "--json-out", os.path.join(d, out_name + ".json")] + (extra or [])
        rc, so, se = _run(args)
        return rc, so, se, out

    def test_bundle_out_collides_with_artifact_fails(self):
        with tempfile.TemporaryDirectory() as d:
            refs = _write_refs(d)
            out = os.path.join(d, "r.md")
            rc, _, se = _run(["--refs", refs, "--offline", "--bundle",
                              "--bundle-out", out, "--out", out,
                              "--json-out", os.path.join(d, "r.json")])
            self.assertEqual(rc, 2)
            self.assertIn("输出路径与产物相同", se)
            self.assertFalse(zipfile.is_zipfile(out))
            self.assertIn("#", open(out, encoding="utf-8").read())

    def test_invalid_artifact_names_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            refs = _write_refs(d)
            for nm in (".report.md", "a\\b.md", "manifest.json", "a:b.md"):
                d2 = os.path.join(d, "case_" + str(abs(hash(nm))))
                os.makedirs(d2)
                out = os.path.join(d2, nm)
                rc, _, se = _run(["--refs", refs, "--offline", "--bundle",
                                  "--out", out, "--json-out",
                                  os.path.join(d2, "ok.json")])
                self.assertEqual(rc, 2, nm)
                self.assertIn("文件名不符合安全规则", se, nm)

    def test_duplicate_and_directory_and_symlink_entries_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bp, _ = self._make_plain(d)
            t1 = os.path.join(d, "dup.zip")
            with zipfile.ZipFile(bp) as zin, zipfile.ZipFile(t1, "w") as zo:
                for it in zin.infolist():
                    zo.writestr(it, zin.read(it.filename))
                zo.writestr("r.md", b"second copy")
            rc, _, se = _run(["--verify-bundle", t1])
            self.assertEqual(rc, 2)
            self.assertIn("重复条目", se)
            t2 = os.path.join(d, "dir.zip")
            with zipfile.ZipFile(bp) as zin, zipfile.ZipFile(t2, "w") as zo:
                for it in zin.infolist():
                    zo.writestr(it, zin.read(it.filename))
                zo.writestr("subdir/", b"")
            rc2, _, se2 = _run(["--verify-bundle", t2])
            self.assertEqual(rc2, 2)
            self.assertIn("目录条目", se2)
            t3 = os.path.join(d, "sym.zip")
            with zipfile.ZipFile(bp) as zin, zipfile.ZipFile(t3, "w") as zo:
                for it in zin.infolist():
                    if it.filename == "r.md":
                        it.external_attr = (0o120777 << 16)
                    zo.writestr(it, zin.read(it.filename))
            rc3, _, se3 = _run(["--verify-bundle", t3])
            self.assertEqual(rc3, 2)
            self.assertIn("非常规文件", se3)

    def test_manifest_provenance_and_types_validated(self):
        with tempfile.TemporaryDirectory() as d:
            bp, _ = self._make_plain(d)
            with zipfile.ZipFile(bp) as zf:
                good = json.loads(zf.read("manifest.json").decode("utf-8"))
                payload = {n: zf.read(n) for n in zf.namelist() if n != "manifest.json"}
            bads = [
                {"files": [{"path": "r.md", "sha256": "0" * 64, "size": 1}]},
                dict(good, offline="yes"),
                dict(good, version=1),
                dict(good, inputs=[]),
                dict(good, inputs=[{"kind": "refs", "sha256": "x", "size": True}]),
                dict(good, files=[dict(good["files"][0], size=True)]),
                dict(good, files=[dict(good["files"][0], path=["r.md"])]),
                dict(good, files=[dict(good["files"][0], sha256="ABC")]),
                dict(good, signature={"alg": "HMAC-SHA256", "value": "é" * 64}),
            ]
            for i, m in enumerate(bads):
                p = os.path.join(d, f"bad{i}.zip")
                with zipfile.ZipFile(p, "w") as zo:
                    zo.writestr("manifest.json", json.dumps(m))
                    for n, b in payload.items():
                        zo.writestr(n, b)
                ok, msg = vr._verify_bundle_file(p)
                self.assertFalse(ok, (i, msg))

    def test_manifest_too_large_and_encrypted_and_bad_sig_no_crash(self):
        with tempfile.TemporaryDirectory() as d:
            huge = os.path.join(d, "huge.zip")
            with zipfile.ZipFile(huge, "w") as zf:
                zf.writestr("manifest.json", b" " * (5 * 1024 * 1024))
            ok, msg = vr._verify_bundle_file(huge)
            self.assertFalse(ok)
            self.assertIn("超过上限", msg)
            # 底层读取异常（加密条目 RuntimeError/不支持压缩 NotImplementedError）→ 映射 FAIL
            import unittest.mock as mk
            bp, _ = self._make_plain(d)
            for exc in (RuntimeError("File is encrypted"), NotImplementedError("method")):
                with mk.patch.object(zipfile.ZipFile, "open", side_effect=exc):
                    ok2, msg2 = vr._verify_bundle_file(bp)
                self.assertFalse(ok2)
                self.assertIn("读取失败", msg2)
            # 非 ASCII 签名值
            with zipfile.ZipFile(bp) as zf:
                m = json.loads(zf.read("manifest.json").decode("utf-8"))
                payload = {n: zf.read(n) for n in zf.namelist() if n != "manifest.json"}
            m["signature"] = {"alg": "HMAC-SHA256", "value": "é" * 64}
            p2 = os.path.join(d, "badsig.zip")
            with zipfile.ZipFile(p2, "w") as zo:
                zo.writestr("manifest.json", json.dumps(m, ensure_ascii=False))
                for n, b in payload.items():
                    zo.writestr(n, b)
            key = os.path.join(d, "key.txt")
            open(key, "w").write("k\n")
            ok3, msg3 = vr._verify_bundle_file(p2, key)
            self.assertFalse(ok3)
            self.assertIn("签名值形态非法", msg3)
            # 孤立代理项 manifest + 签名 + key：不崩、稳定 FAIL
            m2 = dict(m, version="\ud800")
            p3 = os.path.join(d, "surr.zip")
            with zipfile.ZipFile(p3, "w") as zo:
                zo.writestr("manifest.json", json.dumps(m2, ensure_ascii=True))
                for n, b in payload.items():
                    zo.writestr(n, b)
            ok4, msg4 = vr._verify_bundle_file(p3, key)
            self.assertFalse(ok4)

    def test_input_fingerprints_claims_and_refs_dir_and_document(self):
        with tempfile.TemporaryDirectory() as d:
            refs = _write_refs(d)
            claims = json.dumps([{"title": "Claim Only Paper", "doi": "10.1000/abc"}])
            out = os.path.join(d, "r.md")
            rc, _, _ = _run(["--refs", refs, "--claims", claims, "--offline",
                             "--bundle", "--out", out,
                             "--json-out", os.path.join(d, "r.json")])
            self.assertEqual(rc, 0)
            with zipfile.ZipFile(os.path.join(d, "r.bundle.zip")) as zf:
                m = json.loads(zf.read("manifest.json").decode("utf-8"))
            self.assertEqual(len(m["inputs"]), 1)
            self.assertEqual(m["inputs"][0]["kind"], "claims")
            # refs_dir: README 排除、只记实际文件
            rd = os.path.join(d, "lib")
            os.makedirs(rd)
            json.dump([{"title": "Lib Paper", "doi": "10.1000/abc"}],
                      open(os.path.join(rd, "a.json"), "w"))
            open(os.path.join(rd, "README.md"), "w").write("readme")
            out2 = os.path.join(d, "rd.md")
            rc2, _, _ = _run(["--refs-dir", rd, "--offline", "--bundle",
                              "--out", out2, "--json-out",
                              os.path.join(d, "rd.json")])
            self.assertEqual(rc2, 0)
            with zipfile.ZipFile(os.path.join(d, "rd.bundle.zip")) as zf:
                m2 = json.loads(zf.read("manifest.json").decode("utf-8"))
            self.assertEqual([x["name"] for x in m2["inputs"]], ["a.json"])
            # refs + check_document 组合：文档也记入 inputs
            doc = os.path.join(d, "paper.md")
            open(doc, "w", encoding="utf-8").write(
                "Body cites [1].\n\n## 参考文献\n\n[1] Lib Paper. J, 2023.\n")
            out3 = os.path.join(d, "doc.md")
            rc3, _, _ = _run(["--refs", refs, "--check-document", doc, "--offline",
                              "--bundle", "--out", out3,
                              "--json-out", os.path.join(d, "doc.json")])
            self.assertEqual(rc3, 0)
            with zipfile.ZipFile(os.path.join(d, "doc.bundle.zip")) as zf:
                m3 = json.loads(zf.read("manifest.json").decode("utf-8"))
            self.assertEqual([x["kind"] for x in m3["inputs"]], ["refs", "document"])

    def test_artifacts_graph_trace_exports_collected(self):
        with tempfile.TemporaryDirectory() as d:
            refs = _write_refs(d)
            out = os.path.join(d, "r.md")
            go = os.path.join(d, "g.mmd")
            tr = os.path.join(d, "trace.jsonl")
            rc, _, _ = _run(["--refs", refs, "--offline", "--bundle",
                             "--graph", "--graph-out", go,
                             "--trace", tr, "--export", "csv",
                             "--out", out, "--json-out", os.path.join(d, "r.json")])
            self.assertEqual(rc, 0)
            names = set(zipfile.ZipFile(os.path.join(d, "r.bundle.zip")).namelist())
            self.assertTrue({"g.mmd", "trace.jsonl", "r.csv",
                             "r.md", "r.json", "manifest.json"} <= names, names)

    def test_early_mode_warnings_and_key_preflight_and_strict_bundle(self):
        with tempfile.TemporaryDirectory() as d:
            refs = _write_refs(d)
            # stream + --bundle 提示
            inp = os.path.join(d, "in.jsonl")
            open(inp, "w").write(json.dumps(_REFS[0]) + "\n")
            rc, _, se = _run(["--stream", inp, "--stream-out", os.path.join(d, "s.jsonl"),
                              "--offline", "--bundle", "--out", os.path.join(d, "x.md")])
            self.assertEqual(rc, 0)
            self.assertIn("不生成审计包", se)
            # --bundle-out 无 --bundle 提示
            rc2, _, se2 = _run(["--refs", refs, "--offline",
                                "--bundle-out", os.path.join(d, "z.zip"),
                                "--out", os.path.join(d, "x2.md")])
            self.assertEqual(rc2, 0)
            self.assertIn("未配 --bundle", se2)
            # 密钥缺失 → 运行前 rc=2 且无报告落地
            out3 = os.path.join(d, "x3.md")
            rc3, so3, se3 = _run(["--refs", refs, "--offline", "--bundle",
                                  "--bundle-key", os.path.join(d, "nokey.txt"),
                                  "--out", out3,
                                  "--json-out", os.path.join(d, "x3.json")])
            self.assertEqual(rc3, 2)
            self.assertIn("签名密钥", se3)
            self.assertFalse(os.path.exists(out3))
            self.assertNotIn("[1/", so3)
            # strict 失败时仍产包且可自验（rc=1）
            badrefs = os.path.join(d, "bad.json")
            json.dump([_REFS[1]], open(badrefs, "w", encoding="utf-8"))
            out4 = os.path.join(d, "x4.md")
            rc4, so4, _ = _run(["--refs", badrefs, "--offline", "--strict",
                                "--bundle", "--out", out4,
                                "--json-out", os.path.join(d, "x4.json")])
            self.assertEqual(rc4, 1)
            self.assertTrue(os.path.isfile(os.path.join(d, "x4.bundle.zip")))
            self.assertEqual(_run(["--verify-bundle",
                                   os.path.join(d, "x4.bundle.zip")])[0], 0)

    def _make_plain(self, d):
        refs = _write_refs(d)
        out = os.path.join(d, "r.md")
        rc, _, _ = _run(["--refs", refs, "--offline", "--bundle",
                         "--out", out, "--json-out", os.path.join(d, "r.json")])
        self.assertEqual(rc, 0)
        return os.path.join(d, "r.bundle.zip"), out


class F110_Integration(unittest.TestCase):
    def test_skill_rows_and_budget(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        self.assertIn("--bundle", en)
        self.assertIn("--verify-bundle", en)
        zh_p = os.path.join(SK, "SKILL_ZH.md")
        if os.path.exists(zh_p):
            zh = open(zh_p, encoding="utf-8").read()
            self.assertIn("--bundle", zh)
            self.assertIn("--verify-bundle", zh)
        try:
            sys.path.insert(0, HERE)
            import skill_budget
        except ImportError:
            skill_budget = None
        if skill_budget is not None:
            self.assertLessEqual(len(en.splitlines()), skill_budget.BUD["en"])
            if os.path.exists(zh_p):
                self.assertLessEqual(len(open(zh_p, encoding="utf-8").read().splitlines()),
                                     skill_budget.BUD["zh"])
        import hashlib as _h
        from pathlib import Path
        for f in ("ch_cli.py", "ch_verify.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = _h.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = _h.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")

    def test_version_pin(self):
        self.assertEqual(vr.VERSION, "10.6.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
