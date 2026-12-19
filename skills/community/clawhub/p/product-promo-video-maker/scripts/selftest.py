"""Non-network regression tests. Supply a project produced by example.py."""
import argparse,copy,tempfile,unittest
from pathlib import Path
import studio as v

class FixtureTests(unittest.TestCase):
    def setUp(self):self.m=copy.deepcopy(M)
    def verify(self):return v.validate(self.m,BASE,'tall')
    def test_sample(self):self.assertAlmostEqual(self.verify(),13.2)
    def test_wrong_sample(self):
        self.m['assets']['out']['sample']='other'
        with self.assertRaisesRegex(ValueError,'matching'):self.verify()
    def test_no_result(self):
        self.m['shots'][-1].pop('role')
        with self.assertRaisesRegex(ValueError,'matching'):self.verify()
    def test_usage(self):
        self.m['assets']['in']['usage']='unconfirmed'
        with self.assertRaisesRegex(ValueError,'usage'):self.verify()
    def test_subtitle(self):
        self.m['shots'][0]['cues'].append([.1,1,'overlap'])
        with self.assertRaisesRegex(ValueError,'overlap'):self.verify()
    def test_asset_change(self):
        self.m['assets']['out']['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'changed'):self.verify()
    def test_narration_missing(self):
        self.m.pop('sound_mode')
        with self.assertRaisesRegex(ValueError,'voice track'):self.verify()
    def test_clip_length(self):
        self.m['shots'][1]['in']=4
        with self.assertRaisesRegex(ValueError,'bounds'):self.verify()
    def test_bad_crop(self):
        self.m['shots'][0]['crop']['tall']=[.8,0,.2,1]
        with self.assertRaisesRegex(ValueError,'crop'):self.verify()
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'user-cut.txt';p.write_text('keep');
            with self.assertRaises(FileExistsError):v.fresh(d)
            self.assertEqual(p.read_text(),'keep')
    def test_no_http(self):
        self.m['assets']['in']['file']='https://invalid.example/photo.png'
        with self.assertRaisesRegex(ValueError,'Local'):self.verify()
    def test_wrong_geometry(self):
        self.m['sizes']={'tall':[1280,720]}
        with self.assertRaisesRegex(ValueError,'Orientation'):self.verify()

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('project');x=ap.parse_args();src=Path(x.project).resolve();M=v.read(src);BASE=src.parent;unittest.main(argv=['selftest'],verbosity=2)
