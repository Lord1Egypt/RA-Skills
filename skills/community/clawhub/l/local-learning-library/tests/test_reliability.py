import unittest,subprocess,json,tempfile,sys
from pathlib import Path
CLI=Path(__file__).resolve().parents[1]/'scripts/library.py'
class Reliability(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='learning-reliability-');self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.source=self.root/'source';self.source.mkdir();(self.source/'a.txt').write_text('完整的第一份资料。\n');(self.source/'b.txt').write_text('完整的第二份资料。\n');self.out=self.root/'library'
 def run_cli(self,*args):return subprocess.run([sys.executable,str(CLI),*map(str,args)],text=True,capture_output=True,timeout=90)
 def build(self,*args):return self.run_cli('build','--source',self.source,'--output',self.out,*args)
 def report(self):return json.loads((self.out/'reports/验证结果.json').read_text())
 def test_late_failure_invalidates_old_success(self):
  first=self.build();self.assertEqual(first.returncode,0,first.stderr)
  (self.out/'library.tasks.json').write_text(json.dumps([{'id':'x','title':'坏导航','need':'x','items':[{'source':'missing.txt','why':'x','evidence':'x'}]}]))
  failed=self.build();self.assertNotEqual(failed.returncode,0)
  r=self.report();self.assertTrue(r['errors']);self.assertEqual(r.get('status'),'failed');self.assertIn('missing.txt',json.dumps(r));self.assertEqual(json.loads((self.out/'reports/构建状态.json').read_text())['status'],'failed')
 def test_pilot_is_persisted_and_not_complete(self):
  r=self.build('--pilot','1');self.assertEqual(r.returncode,0,r.stderr);report=self.report();self.assertTrue(report.get('pilot'));self.assertFalse(report.get('complete',True));self.assertEqual(report.get('expected_documents'),2)
 def test_validate_rejects_missing_manifest_document(self):
  r=self.build();self.assertEqual(r.returncode,0,r.stderr);p=self.out/'reports/manifest.json';m=json.loads(p.read_text());m['results'].pop();p.write_text(json.dumps(m));v=self.run_cli('validate','--output',self.out);self.assertNotEqual(v.returncode,0);self.assertTrue(any('document_coverage' in x for x in json.loads(v.stdout)['errors']))
 def test_archive_cannot_contain_output(self):
  self.out=self.root/'separate'/'out';archive=self.root/'separate';archive.mkdir();r=self.build('--archive',archive);self.assertNotEqual(r.returncode,0);self.assertFalse((self.out/'.library').exists());self.assertFalse((archive/'.learning-archive.json').exists())
 def test_invalid_sample_does_not_change_project(self):
  r=self.build();self.assertEqual(r.returncode,0,r.stderr);before=(self.out/'.library/config.json').read_bytes();r=self.build('--pilot','0');self.assertNotEqual(r.returncode,0);self.assertEqual((self.out/'.library/config.json').read_bytes(),before)
 def test_failure_can_be_recovered_and_source_remains_unchanged(self):
  before={p.name:p.read_bytes() for p in self.source.iterdir()};r=self.build('--sample','missing.txt');self.assertNotEqual(r.returncode,0);r=self.build();self.assertEqual(r.returncode,0,r.stderr);self.assertTrue(self.report().get('complete'));self.assertEqual(self.report().get('status'),'completed');self.assertEqual(before,{p.name:p.read_bytes() for p in self.source.iterdir()})

 def test_secondary_page_titles_use_library_title(self):
  r=self.build();self.assertEqual(r.returncode,0,r.stderr)
  for name in ['搜索.html','学习记录.html','纠错台.html']:
   t=(self.out/name).read_text(encoding='utf-8')
   self.assertNotIn('教程资料库',t);self.assertNotIn('数据库、SELECT',t)

class AtomicEvidence(unittest.TestCase):
 def test_failed_replace_keeps_previous_report_and_cleans_temporary_file(self):
  import importlib.util
  from unittest.mock import patch
  spec=importlib.util.spec_from_file_location('library_under_test',CLI);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  with tempfile.TemporaryDirectory() as root:
   p=Path(root)/'report.json';module.save(p,{'status':'old'})
   with patch.object(module.os,'replace',side_effect=OSError('simulated write interruption')):
    with self.assertRaises(OSError):module.save(p,{'status':'new'})
   self.assertEqual(json.loads(p.read_text()),{'status':'old'});self.assertEqual(list(Path(root).iterdir()),[p])

if __name__=='__main__':unittest.main()
