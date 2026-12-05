import json, os, sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL, "scripts"))
sys.path.insert(0, os.path.join(SKILL, "connectors"))
NOW = "2026-12-03T00:00:00Z"


def expected(name):
    with open(os.path.join(SKILL, "tests", "expected", name)) as fh:
        return json.load(fh)


class FakeResolver(object):
    """Answers from a dict {(name, qtype): (rcode, answers)}; anything else is NXDOMAIN."""
    server = "192.0.2.53"

    def __init__(self, table):
        self.table = {(k[0].lower(), k[1]): v for k, v in table.items()}
        self.calls = []

    def query(self, name, qtype):
        self.calls.append((name, qtype))
        return self.table.get((name.lower(), qtype), (3, []))


def listed_selftest():
    return {
        ("dbltest.com.dbl.spamhaus.org", "A"): (0, [("A", "127.0.1.2")]),
        ("test.surbl.org.multi.surbl.org", "A"): (0, [("A", "127.0.0.62")]),
        ("test.uribl.com.multi.uribl.com", "A"): (0, [("A", "127.0.0.14")]),
    }
