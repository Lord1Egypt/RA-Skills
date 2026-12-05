#!/usr/bin/env python3
"""DNS and blocklist check for sending domains. Standard library only, no API keys.

Checks per domain: MX, SPF, DMARC, DKIM (per selector), and the Spamhaus DBL, SURBL,
and URIBL domain blocklists. Prints one health row per domain in the shared format in
connectors/schema.json.

Blocklist rule. Spamhaus, SURBL, and URIBL refuse queries that come through public
resolvers (8.8.8.8, 1.1.1.1, 9.9.9.9) and many cloud hosts. A refused query returns an
answer that looks like a listing. This script runs a self test against each list's test
entry first (dbltest.com for Spamhaus), treats the refusal codes as errors, and never
reports a refusal as a listing.

Run time. Each domain takes about 3 seconds of lookups. Domains run in parallel
(--workers, default 8), so 112 domains take about 45 seconds. Output order always
matches input order.

Usage:
  python3 scripts/dns_check.py example.com other.com
  python3 scripts/dns_check.py --csv sample-data/domains.csv --json
  python3 scripts/dns_check.py --resolver 192.168.1.1 --dkim-selectors google,s1 example.com
  python3 scripts/dns_check.py --csv sample-data/domains.csv --workers 16
"""
import argparse
import concurrent.futures
import csv
import datetime
import json
import os
import random
import re
import socket
import struct
import sys

QTYPES = {"A": 1, "CNAME": 5, "MX": 15, "TXT": 16}
QTYPE_NAMES = {v: k for k, v in QTYPES.items()}
RCODE_NOERROR, RCODE_SERVFAIL, RCODE_NXDOMAIN, RCODE_REFUSED = 0, 2, 3, 5

DEFAULT_SELECTORS = ["google", "selector1", "selector2", "default", "s1", "s2", "k1", "dkim", "mail"]
PUBLIC_RESOLVERS = {"8.8.8.8", "8.8.4.4", "1.1.1.1", "1.0.0.1", "9.9.9.9", "149.112.112.112",
                    "208.67.222.222", "208.67.220.220"}

# Each list: zone, test name that must be listed, refusal codes, and how to read a listing.
BLOCKLISTS = [
    {"name": "DBL", "zone": "dbl.spamhaus.org", "test": "dbltest.com",
     "refused": {"127.255.255.252": "typo in the query name",
                 "127.255.255.254": "query came through a public or open resolver",
                 "127.255.255.255": "too many queries from this resolver"},
     "listed_prefix": "127.0.1."},
    {"name": "SURBL", "zone": "multi.surbl.org", "test": "test.surbl.org",
     "refused": {"127.0.0.1": "SURBL blocked the query (public resolver or too many queries)"},
     "listed_prefix": "127.0.0."},
    {"name": "URIBL", "zone": "multi.uribl.com", "test": "test.uribl.com",
     "refused": {"127.0.0.1": "URIBL blocked the query (public resolver or too many queries)"},
     "listed_prefix": "127.0.0."},
]


# ---------------------------------------------------------------- wire format

def encode_name(name):
    out = b""
    for label in name.rstrip(".").split("."):
        if not label:
            continue
        raw = label.encode("idna") if any(ord(c) > 127 for c in label) else label.encode("ascii")
        if len(raw) > 63:
            raise ValueError("label too long: %s" % label)
        out += bytes([len(raw)]) + raw
    return out + b"\x00"


def build_query(name, qtype, qid=None):
    qid = random.randint(0, 0xFFFF) if qid is None else qid
    header = struct.pack(">HHHHHH", qid, 0x0100, 1, 0, 0, 0)  # RD set
    return header + encode_name(name) + struct.pack(">HH", QTYPES[qtype], 1)


def _read_name(msg, off, depth=0):
    labels = []
    jumped_end = None
    while True:
        if depth > 20:
            raise ValueError("name pointer loop")
        length = msg[off]
        if length & 0xC0 == 0xC0:
            ptr = struct.unpack(">H", msg[off:off + 2])[0] & 0x3FFF
            if jumped_end is None:
                jumped_end = off + 2
            off = ptr
            depth += 1
            continue
        off += 1
        if length == 0:
            break
        labels.append(msg[off:off + length].decode("ascii", "replace"))
        off += length
    return ".".join(labels), (jumped_end if jumped_end is not None else off)


def parse_response(msg):
    """Return (qid, flags, rcode, answers). Each answer is (type_name, data).
    A: dotted string. MX: (preference, host). TXT: joined string. CNAME: host."""
    qid, flags, qd, an, _ns, _ar = struct.unpack(">HHHHHH", msg[:12])
    rcode = flags & 0x000F
    off = 12
    for _ in range(qd):
        _, off = _read_name(msg, off)
        off += 4
    answers = []
    for _ in range(an):
        _, off = _read_name(msg, off)
        rtype, _rclass, _ttl, rdlen = struct.unpack(">HHIH", msg[off:off + 10])
        off += 10
        rdata = msg[off:off + rdlen]
        tname = QTYPE_NAMES.get(rtype, str(rtype))
        if rtype == 1 and rdlen == 4:
            answers.append(("A", socket.inet_ntoa(rdata)))
        elif rtype == 15:
            pref = struct.unpack(">H", rdata[:2])[0]
            host, _ = _read_name(msg, off + 2)
            answers.append(("MX", (pref, host)))
        elif rtype == 16:
            parts, i = [], 0
            while i < len(rdata):
                ln = rdata[i]
                parts.append(rdata[i + 1:i + 1 + ln].decode("utf-8", "replace"))
                i += 1 + ln
            answers.append(("TXT", "".join(parts)))
        elif rtype == 5:
            host, _ = _read_name(msg, off)
            answers.append(("CNAME", host))
        else:
            answers.append((tname, rdata))
        off += rdlen
    return qid, flags, rcode, answers


# ---------------------------------------------------------------- resolver

def system_resolver(path="/etc/resolv.conf"):
    try:
        with open(path) as fh:
            for line in fh:
                parts = line.split()
                if len(parts) >= 2 and parts[0] == "nameserver" and re.match(r"^\d+\.\d+\.\d+\.\d+$", parts[1]):
                    return parts[1]
    except OSError:
        pass
    return None


class Resolver(object):
    """Minimal stub resolver: UDP first, TCP when the answer is truncated."""

    def __init__(self, server, timeout=3.0, retries=2):
        self.server = server
        self.timeout = timeout
        self.retries = retries

    def _udp(self, packet):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(self.timeout)
        try:
            s.sendto(packet, (self.server, 53))
            data, _ = s.recvfrom(4096)
            return data
        finally:
            s.close()

    def _tcp(self, packet):
        s = socket.create_connection((self.server, 53), timeout=self.timeout)
        try:
            s.sendall(struct.pack(">H", len(packet)) + packet)
            ln = struct.unpack(">H", self._recv_exact(s, 2))[0]
            return self._recv_exact(s, ln)
        finally:
            s.close()

    @staticmethod
    def _recv_exact(s, n):
        buf = b""
        while len(buf) < n:
            chunk = s.recv(n - len(buf))
            if not chunk:
                raise socket.error("connection closed")
            buf += chunk
        return buf

    def query(self, name, qtype):
        """Return (rcode, answers). rcode -1 means no answer (timeout or network error)."""
        last_err = None
        for _ in range(self.retries + 1):
            qid = random.randint(0, 0xFFFF)
            packet = build_query(name, qtype, qid)
            try:
                data = self._udp(packet)
                rid, flags, rcode, answers = parse_response(data)
                if rid != qid:
                    continue
                if flags & 0x0200:  # TC
                    rid, flags, rcode, answers = parse_response(self._tcp(packet))
                return rcode, answers
            except (socket.timeout, socket.error, ValueError, struct.error) as exc:
                last_err = exc
        return -1, [("ERROR", str(last_err))]


# ---------------------------------------------------------------- checks

def _txt(resolver, name):
    rcode, answers = resolver.query(name, "TXT")
    return rcode, [d for t, d in answers if t == "TXT"]


SPF_LOOKUP_TERMS = re.compile(r"^[+\-~?]?(include:|a$|a:|a/|mx$|mx:|mx/|ptr|exists:|redirect=)", re.I)


def parse_spf(record):
    terms = record.split()[1:]
    lookups = [t for t in terms if SPF_LOOKUP_TERMS.match(t)]
    includes = [t.split(":", 1)[1] for t in terms if re.match(r"^[+\-~?]?include:", t, re.I)]
    redirect = [t.split("=", 1)[1] for t in terms if t.lower().startswith("redirect=")]
    all_term = next((t for t in terms if re.match(r"^[+\-~?]?all$", t, re.I)), None)
    return {"lookups": len(lookups), "includes": includes + redirect, "all": all_term}


def count_spf_lookups(resolver, domain, depth=0, seen=None):
    """Recursive DNS lookup count for SPF. Returns (count, errors)."""
    seen = set() if seen is None else seen
    if depth > 10 or domain in seen:
        return 0, ["SPF include loop or depth over 10 at %s" % domain]
    seen.add(domain)
    rcode, txts = _txt(resolver, domain)
    spfs = [t for t in txts if t.lower().startswith("v=spf1")]
    if not spfs:
        return 0, ["SPF include %s has no SPF record" % domain] if depth else []
    parsed = parse_spf(spfs[0])
    total, errors = parsed["lookups"], []
    for inc in parsed["includes"]:
        n, errs = count_spf_lookups(resolver, inc, depth + 1, seen)
        total += n
        errors += errs
    return total, errors


def check_spf(resolver, domain):
    rcode, txts = _txt(resolver, domain)
    if rcode == -1:
        return {"ok": False, "record": None, "lookups": None, "error": "no answer from resolver"}
    spfs = [t for t in txts if t.lower().startswith("v=spf1")]
    if not spfs:
        return {"ok": False, "record": None, "lookups": None, "error": "no SPF record"}
    if len(spfs) > 1:
        return {"ok": False, "record": spfs, "lookups": None,
                "error": "%d SPF records; receivers treat this as a permanent error. Merge them into one." % len(spfs)}
    lookups, errs = count_spf_lookups(resolver, domain)
    parsed = parse_spf(spfs[0])
    out = {"ok": True, "record": spfs[0], "lookups": lookups, "all": parsed["all"], "error": None}
    if lookups > 10:
        out.update(ok=False, error="SPF needs %d DNS lookups; the limit is 10. Flatten or drop includes." % lookups)
    elif lookups >= 8:
        out["hint"] = "SPF uses %d of 10 DNS lookups; one more include may break it." % lookups
    if parsed["all"] is None:
        out["hint"] = (out.get("hint", "") + " No all term; end the record with ~all or -all.").strip()
    if errs:
        out["warnings"] = errs
    return out


def parse_dmarc(record):
    tags = {}
    for part in record.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            tags[k.strip().lower()] = v.strip()
    return tags


def check_dmarc(resolver, domain):
    rcode, txts = _txt(resolver, "_dmarc." + domain)
    if rcode == -1:
        return {"ok": False, "policy": None, "rua": None, "error": "no answer from resolver"}
    recs = [t for t in txts if t.replace(" ", "").lower().startswith("v=dmarc1")]
    if not recs:
        return {"ok": False, "policy": None, "rua": None, "error": "no DMARC record"}
    if len(recs) > 1:
        return {"ok": False, "policy": None, "rua": None, "error": "more than one DMARC record"}
    tags = parse_dmarc(recs[0])
    policy = tags.get("p")
    out = {"ok": policy in ("none", "quarantine", "reject"), "policy": policy, "rua": tags.get("rua"),
           "pct": tags.get("pct"), "record": recs[0], "error": None}
    if policy is None:
        out["error"] = "DMARC record has no p= tag"
    elif policy == "none":
        out["hint"] = "p=none only monitors. Move to quarantine once reports look clean."
    if not tags.get("rua"):
        out["hint"] = (out.get("hint", "") + " No rua; you get no aggregate reports.").strip()
    return out


def check_dkim(resolver, domain, selectors):
    found, errors = [], []
    for sel in selectors:
        rcode, txts = _txt(resolver, "%s._domainkey.%s" % (sel, domain))
        if rcode == -1:
            errors.append("DKIM %s: no answer from resolver" % sel)
            continue
        for t in txts:
            if "p=" in t.replace(" ", ""):
                key = parse_dmarc(t).get("p", "")
                if key:
                    found.append(sel)
                else:
                    errors.append("DKIM %s: key is empty (revoked)" % sel)
                break
    out = {"ok": bool(found), "selectors_found": found, "selectors_checked": list(selectors), "error": None}
    if not found:
        out["error"] = ("no DKIM key at the selectors checked. Ask your provider for the selector name "
                        "and pass it with --dkim-selectors.")
    if errors:
        out["warnings"] = errors
    return out


def check_mx(resolver, domain):
    rcode, answers = resolver.query(domain, "MX")
    if rcode == -1:
        return {"ok": False, "hosts": [], "error": "no answer from resolver"}
    if rcode == RCODE_NXDOMAIN:
        return {"ok": False, "hosts": [], "error": "domain does not exist (NXDOMAIN)"}
    hosts = sorted([d for t, d in answers if t == "MX"])
    if not hosts:
        return {"ok": False, "hosts": [], "error": "no MX record; replies to this domain bounce"}
    if len(hosts) == 1 and hosts[0][1] in ("", "."):
        return {"ok": False, "hosts": [], "error": "null MX; this domain accepts no mail"}
    return {"ok": True, "hosts": [h for _, h in hosts], "error": None}


def classify_list_answer(bl, rcode, answers):
    """Return ('clear'|'listed'|'refused'|'error', detail)."""
    if rcode == -1:
        return "error", "no answer from resolver"
    if rcode == RCODE_NXDOMAIN:
        return "clear", None
    if rcode == RCODE_REFUSED:
        return "refused", "resolver refused the query"
    if rcode != RCODE_NOERROR:
        return "error", "rcode %d" % rcode
    ips = [d for t, d in answers if t == "A"]
    if not ips:
        return "clear", None
    for ip in ips:
        if ip in bl["refused"]:
            return "refused", "%s (%s)" % (bl["refused"][ip], ip)
    listed = [ip for ip in ips if ip.startswith(bl["listed_prefix"])]
    if listed:
        return "listed", ",".join(listed)
    return "error", "unexpected answer %s" % ",".join(ips)


def self_test(resolver):
    """Query each list's test entry. Returns {list_name: None if usable, else reason}."""
    status = {}
    for bl in BLOCKLISTS:
        rcode, answers = resolver.query("%s.%s" % (bl["test"], bl["zone"]), "A")
        state, detail = classify_list_answer(bl, rcode, answers)
        if state == "listed":
            status[bl["name"]] = None
        elif state == "refused":
            status[bl["name"]] = "%s refused queries from resolver %s: %s" % (bl["name"], resolver.server, detail)
        else:
            status[bl["name"]] = ("%s self test failed on resolver %s: test entry %s returned %s" %
                                  (bl["name"], resolver.server, bl["test"], detail or state))
    return status


def check_blocklists(resolver, domain, usable):
    listed, errors = [], []
    for bl in BLOCKLISTS:
        if usable.get(bl["name"]):
            errors.append(usable[bl["name"]])
            continue
        rcode, answers = resolver.query("%s.%s" % (domain, bl["zone"]), "A")
        state, detail = classify_list_answer(bl, rcode, answers)
        if state == "listed":
            listed.append(bl["name"])
        elif state in ("refused", "error"):
            errors.append("%s on resolver %s: %s" % (bl["name"], resolver.server, detail))
    return listed, errors


def check_domain(resolver, domain, selectors, usable, now=None):
    domain = domain.strip().lower().rstrip(".")
    now = now or datetime.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    mx = check_mx(resolver, domain)
    spf = check_spf(resolver, domain)
    dkim = check_dkim(resolver, domain, selectors)
    dmarc = check_dmarc(resolver, domain)
    listed, bl_errors = check_blocklists(resolver, domain, usable)
    errors = []
    for label, part in (("MX", mx), ("SPF", spf), ("DKIM", dkim), ("DMARC", dmarc)):
        if part.get("error"):
            errors.append("%s: %s" % (label, part["error"]))
    errors += bl_errors
    return {
        "domain": domain, "source": "dns_check", "checked_at": now,
        "inboxes": None, "sent_7d": None, "bounce_rate_7d": None, "spam_rate_7d": None,
        "warmup_score": None, "blocklists": listed,
        "dns": {"mx": mx, "spf": spf, "dkim": dkim, "dmarc": dmarc},
        "errors": errors,
    }


def domains_from_csv(path):
    with open(path, newline="") as fh:
        return [r["domain"].strip() for r in csv.DictReader(fh) if r.get("domain", "").strip()]


def summary_line(row):
    d = row["dns"]
    mark = lambda ok: "ok" if ok else "FAIL"
    return "%-28s MX %-4s SPF %-4s DKIM %-4s DMARC %-4s lists %s%s" % (
        row["domain"], mark(d["mx"]["ok"]), mark(d["spf"]["ok"]), mark(d["dkim"]["ok"]),
        mark(d["dmarc"]["ok"]), ",".join(row["blocklists"]) or "clear",
        "  (%d issues)" % len(row["errors"]) if row["errors"] else "")


def main(argv=None):
    ap = argparse.ArgumentParser(description="DNS and blocklist check, no API keys.")
    ap.add_argument("domains", nargs="*")
    ap.add_argument("--csv", help="CSV file with a domain column")
    ap.add_argument("--resolver", help="DNS server IP. Default: the system resolver.")
    ap.add_argument("--dkim-selectors", default=",".join(DEFAULT_SELECTORS))
    ap.add_argument("--json", action="store_true", help="Print one JSON row per line")
    ap.add_argument("--skip-blocklists", action="store_true")
    ap.add_argument("--workers", type=int, default=8, help="Domains checked in parallel (default 8)")
    args = ap.parse_args(argv)
    if args.workers < 1:
        ap.error("--workers must be 1 or more")

    domains = list(args.domains)
    if args.csv:
        domains += domains_from_csv(args.csv)
    if not domains:
        ap.error("give at least one domain or --csv")

    server = args.resolver or system_resolver()
    if not server:
        server = "1.1.1.1"
        sys.stderr.write("warning: no system resolver found; using 1.1.1.1. Blocklists refuse public "
                         "resolvers, so blocklist results will show as errors.\n")
    elif server in PUBLIC_RESOLVERS:
        sys.stderr.write("warning: %s is a public resolver; Spamhaus, SURBL, and URIBL refuse it.\n" % server)
    resolver = Resolver(server)

    if args.skip_blocklists:
        usable = {bl["name"]: "%s skipped by --skip-blocklists" % bl["name"] for bl in BLOCKLISTS}
    else:
        usable = self_test(resolver)
        for name, reason in usable.items():
            sys.stderr.write("self test %s: %s\n" % (name, "ok" if reason is None else reason))

    selectors = [s.strip() for s in args.dkim_selectors.split(",") if s.strip()]
    for row in check_all(resolver, domains, selectors, usable, args.workers):
        print(json.dumps(row) if args.json else summary_line(row))
    return 0


def check_all(resolver, domains, selectors, usable, workers=8):
    """Check domains in parallel and return rows in input order."""
    if workers <= 1 or len(domains) <= 1:
        return [check_domain(resolver, d, selectors, usable) for d in domains]
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(lambda d: check_domain(resolver, d, selectors, usable), domains))


if __name__ == "__main__":
    sys.exit(main())
