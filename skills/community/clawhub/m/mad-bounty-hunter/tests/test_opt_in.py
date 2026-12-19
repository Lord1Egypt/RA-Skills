import unittest
from test_hunter import cfg, FakeReader, pipeline, entry43, hunter

class Limits(unittest.TestCase):
    def test_no_default_trust(self):
        for args in (dict(worker=None),dict(trusted_verifiers=[])):
            with self.assertRaises(hunter.Suppressed):
                pipeline.check_chain(entry43(),cfg(**args),FakeReader())
    def test_max_freshness(self):
        with self.assertRaises(hunter.Suppressed):
            cfg(max_feed_age_seconds=2000).validate()
