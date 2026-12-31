"""Offline regression, exercises actual user-facing command line tools."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
from workflow import size_for
from wordcount_check import valid_chars

URL = "https://example.invalid/verified-fixture"


class Regression(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = Path(self.tmp.name)
        for sub in ("other", "research_result", "images"):
            (self.cwd / sub).mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, path, content):
        (self.cwd / path).write_text(content, encoding="utf-8")

    def run_cli(self, script, *args, ok=True):
        r = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS/script), *args],
                           cwd=self.cwd, capture_output=True, text=True, encoding="utf-8",
                           env={**os.environ,"PYTHONUTF8":"1"})
        self.assertEqual(r.returncode==0, ok, r.stdout+r.stderr)
        return r

    def wf(self, *args, **kw):
        return self.run_cli("workflow.py", *args, **kw)

    def init(self):
        self.wf("init","--percent","1","--topic","测试")
        self.wf("skeleton","--template",str(ROOT/"templates/page_skeleton.html"),"--css",
                str(ROOT/"references/css-template.css"),"--title","测试 <范围>")

    def research(self, accept=True):
        self.wf("claim","search-01","--kind","research","--artifact","research_result/report_01.md","--title","测试方向")
        self.write("research_result/report_01.md","核心事实和独立来源的测试材料。这里仅为离线模拟，不是实际搜索结果。"*2)
        self.write("research_result/report_01.json",json.dumps({
            "status":"complete","coverage":["问题一"],"gaps":[],
            "search":{"attempts":1,"successful":1,"failed":0,"duplicate":0,"fetch":0,"local":0,"provenance":"self_reported"},
            "evidence":[{"id":"s1-e1","claim":"离线测试假设","source":URL,"kind":"web","status":"supported"}]}))
        if accept:
            self.wf("accept","search-01","--reviewed")

    def draft(self,i,url=URL,words=380):
        self.write(f"images/ch-{i:02d}.svg",'<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32"><circle cx="16" cy="16" r="12"/></svg>')
        self.write(f"other/_draft_ch_{i:02d}.html",f'<article class="zh-card zh-answer"><div class="zh-answer__author-avatar"><img src="./images/ch-{i:02d}.svg"></div><div class="zh-answer__body"><p>'+"测试"*words+f'</p><a href="{url}">来源</a></div></article>')

    def claim_writer(self,i):
        self.wf("claim",f"ch-{i:02d}","--kind","writer","--artifact",f"other/_draft_ch_{i:02d}.html","--title",f"回答{i}")

    def complete(self):
        self.init();self.research()
        for i in range(1,4):
            self.claim_writer(i);self.draft(i);self.wf("accept",f"ch-{i:02d}","--reviewed")

    def test_scale(self):
        self.assertEqual(size_for(1)["answers"],3)
        self.assertEqual(size_for(2)["total_chars"],2000)
        self.assertEqual(size_for(100)["answer_chars"],11000)
        self.assertEqual(size_for(200)["answers"],20)
        self.assertEqual(size_for(500)["answers"],30)
        for n in (-1,0,float("inf"),float("nan")):
            with self.assertRaises(ValueError): size_for(n)

    def test_duplicate_claim_rejected_and_bounded_retry(self):
        self.init()
        args=("claim","search-01","--kind","research","--artifact","research_result/report_01.md","--title","测试方向")
        self.wf(*args);self.wf(*args,ok=False)
        self.wf("bind","search-01","--handle","one")
        self.wf("bind","search-01","--handle","two",ok=False)
        self.wf("block","search-01","--reason","failed",ok=False)
        self.wf("block","search-01","--reason","failed","--stopped")
        self.wf(*args);self.wf("block","search-01","--reason","failed","--stopped")
        self.wf(*args,ok=False)

    def test_missing_and_placeholder_reports(self):
        self.init()
        self.wf("claim","search-01","--kind","research","--artifact","research_result/report_01.md","--title","测试方向")
        self.wf("accept","search-01","--reviewed",ok=False)
        self.write("research_result/report_01.md","## 状态：未完成（占位）\n这是一个没有证据的报告。")
        self.wf("accept","search-01","--reviewed",ok=False)
        self.wf("ready",ok=False)

    def test_receipt_require_review_and_counter(self):
        self.init();self.research(False)
        p=self.cwd/"research_result/report_01.json"
        d=json.loads(p.read_text());d["search"]["attempts"]=100;self.write("research_result/report_01.json",json.dumps(d))
        self.wf("accept","search-01",ok=False)
        self.wf("accept","search-01","--reviewed",ok=False)
        d["search"]["attempts"]=1;self.write("research_result/report_01.json",json.dumps(d))
        self.wf("accept","search-01","--reviewed")
        self.assertIn("s1-e1",json.loads((self.cwd/"research_result/source_pool.json").read_text()))

    def test_unique_path_and_escape_rejected(self):
        self.init()
        self.wf("claim","search-01","--kind","research","--artifact","../report_01.md","--title","x",ok=False)
        self.claim_writer(1)
        self.wf("claim","ch-02","--kind","writer","--artifact","other/_draft_ch_01.html","--title","x",ok=False)
        self.wf("claim","ch-04","--kind","writer","--artifact","other/_draft_ch_04.html","--title","x",ok=False)

    def test_writer_low_length_and_unknown_url(self):
        self.init();self.research();self.claim_writer(1)
        self.draft(1,words=5);self.wf("accept","ch-01","--reviewed",ok=False)
        self.draft(1,url="https://example.invalid/unknown");self.wf("accept","ch-01","--reviewed",ok=False)
        self.draft(1);self.wf("accept","ch-01","--reviewed")

    def test_no_missing_draft_success(self):
        self.run_cli("wordcount_check.py","--min-chars","1","missing.html",ok=False)
        self.run_cli("scan_html.py","--files","missing.html",ok=False)
        self.run_cli("wordcount_check.py",ok=False)

    def test_crossed_code_and_scaled_wordcheck(self):
        self.write("other/_draft_ch_01.html","中文测试"*50)
        self.run_cli("wordcount_check.py","--min-chars","100","other/_draft_ch_01.html")
        self.run_cli("wordcount_check.py","other/_draft_ch_01.html",ok=False)
        self.write("other/_draft_ch_01.html","<strong><code>正文</strong></code>"+"测试"*100)
        self.run_cli("wordcount_check.py","--min-chars","10","other/_draft_ch_01.html",ok=False)

    def test_assembly_requires_all_and_preserves_existing(self):
        self.init();self.research();self.claim_writer(1);self.draft(1);self.wf("accept","ch-01","--reviewed")
        original=(self.cwd/"index.html").read_bytes()
        self.wf("ready",ok=False)
        self.run_cli("assemble.py","--plan","other/run_state.json",ok=False)
        self.assertEqual((self.cwd/"index.html").read_bytes(),original)

    def test_complete_idempotent_and_package(self):
        self.complete();self.wf("ready")
        self.run_cli("assemble.py","--plan","other/run_state.json")
        original=(self.cwd/"index.html").read_bytes()
        self.run_cli("assemble.py","--plan","other/run_state.json")
        self.assertEqual((self.cwd/"index.html").read_bytes(),original)
        self.assertEqual(len(re.findall(rb'<article\b[^>]*id="ch-\d+"',original)),3)
        self.run_cli("inline_images.py","--out","result.html","--keep-index")
        final=(self.cwd/"result.html").read_text(encoding="utf-8")
        self.assertGreaterEqual(final.count("data:image/svg+xml;base64,"),3)
        self.assertTrue((self.cwd/"index.html").exists())

    def test_tamper_or_missing_image_blocks_assembly(self):
        self.complete()
        p=self.cwd/"other/_draft_ch_01.html";p.write_text(p.read_text(encoding="utf-8")+" changed",encoding="utf-8")
        self.wf("ready",ok=False)
        self.run_cli("assemble.py","--plan","other/run_state.json",ok=False)

    def test_footnotes_deduplicated_and_prose_preserved(self):
        self.init(); self.research()
        for i in range(1,4):
            self.claim_writer(i); self.draft(i)
            p=self.cwd/f"other/_draft_ch_{i:02d}.html"
            draft=p.read_text(encoding="utf-8").replace(
                f'<a href="{URL}">来源</a>',
                f'<p>原文含<a data-source href="{URL}">资料标题</a>，'
                f'也可以查阅<a href="{URL}"><strong>详细说明</strong></a>。</p>'
                '<div class="zh-answer__actions">模拟回答 · 核验日期</div>')
            p.write_text(draft,encoding="utf8")
            self.wf("accept",f"ch-{i:02d}","--reviewed")
        self.wf("ready")
        self.run_cli("assemble.py","--plan","other/run_state.json")
        html=(self.cwd/"index.html").read_text(encoding="utf8")
        self.assertEqual(html.count('class="source-ref"'),6)
        self.assertEqual(html.count('id="zh-source-1"'),1)
        self.assertEqual(html.count(f'href="{URL}"'),1)
        self.assertEqual(html.count('<strong>详细说明</strong>'),3)
        self.assertEqual(html.count('原文含'),3)
        self.assertNotIn('AI 模拟研究页',html)
        self.assertNotIn('模拟回答 · 核验日期',html)
        self.assertNotIn('HTML 骨架的',html)
        for n in range(1,7):
            self.assertEqual(html.count(f'id="zh-ref-1-{n}"'),1)
            self.assertEqual(html.count(f'href="#zh-ref-1-{n}"'),1)

    def test_missing_image_does_not_replace_or_delete(self):
        self.complete();self.run_cli("assemble.py","--plan","other/run_state.json")
        original=(self.cwd/"index.html").read_bytes()
        self.write("result.html","PREVIOUS")
        (self.cwd/"images/ch-01.svg").unlink()
        self.wf("ready",ok=False)
        self.run_cli("inline_images.py","--out","result.html",ok=False)
        self.assertEqual((self.cwd/"index.html").read_bytes(),original)
        self.assertEqual((self.cwd/"result.html").read_text(),"PREVIOUS")

    def test_old_search_summary_preserved(self):
        self.init();self.research(False)
        self.write("research_result/search_result.md","旧版报告原文")
        self.wf("accept","search-01","--reviewed",ok=False)
        self.assertEqual((self.cwd/"research_result/search_result.md").read_text(encoding="utf-8"),"旧版报告原文")

    def test_explicit_search_min_requires_audit(self):
        self.wf("init","--percent","1","--topic","测试","--strict-search-min","1")
        self.research()
        for i in range(1,4):
            self.claim_writer(i);self.draft(i);self.wf("accept",f"ch-{i:02d}","--reviewed")
        self.wf("ready",ok=False)
        self.wf("reopen","search-01","--stopped","--reason","verify audit")
        self.wf("claim","search-01","--kind","research","--artifact","research_result/report_01.md","--title","测试方向")
        p=self.cwd/"research_result/report_01.json"
        d=json.loads(p.read_text());d["search"]["provenance"]="tool_audit"
        self.write("research_result/report_01.json",json.dumps(d))
        self.wf("accept","search-01","--reviewed")
        self.wf("ready")

    def test_skeleton_and_init_idempotence(self):
        self.init(); original=(self.cwd/"other/index_skeleton.html").read_bytes()
        self.init()
        self.assertEqual((self.cwd/"other/index_skeleton.html").read_bytes(),original)
        self.wf("init","--percent","2","--topic","不同主题",ok=False)
        self.assertIn(b"&lt;",original)


if __name__ == "__main__":
    unittest.main()
