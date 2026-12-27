"""Static integration/document checks only; not cleanup executor or security certification."""
import hashlib,json,re,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
class IntegratedSkillTests(unittest.TestCase):
 def text(self,p):return (ROOT/p).read_text(encoding='utf-8')
 def test_helper_matches_exact_candidate_manifest(self):
  manifest=json.loads(self.text('PUBLIC-MANIFEST.json'))
  entry=next(x for x in manifest['files'] if x['path']=='scripts/workspace_inventory.py')
  self.assertEqual(hashlib.sha256((ROOT/entry['path']).read_bytes()).hexdigest(),entry['sha256'])
 def test_compact_router_keeps_mandatory_reference_gates(self):
  t=self.text('SKILL.md')
  self.assertLessEqual(len(t.encode()),3800)
  for p in ['safety','retention-evidence','report-contract','cleanup-protocol','permanent-retirement','verification']:
   self.assertIn('references/'+p+'.md',t)
  self.assertIn('Enforce',t)
 def test_schema_is_unchanged(self):
  self.assertEqual(hashlib.sha256((ROOT/'report-schema.json').read_bytes()).hexdigest(),'5813b7099f40252ccec2fe63c1033c2395c227d87c27b1356e2de0686539f423')
 def test_name_and_description(self):
  t=self.text('SKILL.md');self.assertTrue(t.startswith('---\nname: workspace-retention-audit\n'))
  d=next(x.split(': ',1)[1] for x in t.splitlines() if x.startswith('description: '));self.assertLessEqual(len(d.encode()),160)
 def test_default_is_readonly(self):self.assertIn('Default to read-only audit.',self.text('SKILL.md'))
 def test_three_explicit_stages(self):
  t=self.text('SKILL.md')
  for s in ['Inventory without executing target code','Execute authorized recoverable cleanup','Optional permanent retirement']:self.assertIn(s,t)
 def test_no_bundled_mutation_program(self):
  self.assertEqual(sorted(p.name for p in (ROOT/'scripts').glob('*.py')),['workspace_inventory.py'])
  self.assertIn('does not grant permissions or bundle a mutation executor',self.text('SKILL.md'))
 def test_all_local_markdown_links_resolve(self):
  for p in ROOT.rglob('*.md'):
   if '.git' in p.parts:continue
   for link in re.findall(r'\[[^\]]*\]\(([^)]+)\)',p.read_text()):
    if '://' in link or link.startswith('#'):continue
    self.assertTrue((p.parent/link.split('#')[0]).exists(),str(p)+': '+link)
 def test_compact_journal_and_original_evidence(self):
  t=self.text('references/cleanup-protocol.md')
  for s in ['immutable per-root inventories','compact progress journal','original baseline','destination identity']:self.assertIn(s,t)
 def test_retry_and_restore_are_bounded(self):
  t=self.text('references/cleanup-protocol.md')
  for s in ['BOTH source and destination','without overwrite','source change','destination corruption/replacement','symlink/ancestor escape']:self.assertIn(s,t)
 def test_retirement_requires_approval_and_exact_membership(self):
  t=self.text('references/permanent-retirement.md')
  for s in ['specific owner confirmation','New or changed files','Never empty the whole Trash','compact deletion-status journal','old move/restore mappings']:self.assertIn(s,t)
 def test_retirement_partial_retry_is_subset_only(self):
  t=self.text('references/permanent-retirement.md')
  for s in ['unchanged subset','no new entries','no restore claim']:self.assertTrue(s in t or s in self.text('SKILL.md'))
 def test_managed_lifecycle_and_old_asset_consumers(self):
  t=self.text('references/retention-evidence.md')
  for s in ['older directory','lsof','required restore acceptance','still exists']:self.assertIn(s,t)
 def test_claims_separate_document_checks_from_runtime(self):
  t=self.text('references/verification.md')
  for s in ['static keyword check does not prove','not exact attribution','prior restore mappings unavailable']:self.assertIn(s,t)
 def test_public_release_keeps_original_license(self):self.assertIn('MIT No Attribution',self.text('LICENSE'))
if __name__=='__main__':unittest.main(verbosity=2)
