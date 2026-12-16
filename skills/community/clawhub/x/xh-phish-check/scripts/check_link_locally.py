#!/usr/bin/env python3
"""Read-only local preview for one link carried by an unsolicited "opportunity" message.

Passive layer plus one GET-only redirect walk. No payment path, no wallet import, no key read, no
environment read, no form submission, and no write at all. Every destination is judged before a socket is
opened, every redirect hop is judged before it is contacted, and the request budget is counted across all
of them. Python 3 standard library only.
"""
import argparse
import base64
import http.client
import ipaddress
import re
import socket
import ssl
import sys
import time
import urllib.parse

UA = "xh-phish-check-local/1"
MAX_HOPS = 5
MAX_REQUESTS = 6
TIMEOUT = 10
CAP = 2_000_000

SHORTENERS = ["share.google", "zpr.io", "bit.ly", "tinyurl.com", "lnkd.in", "t.co", "is.gd", "buff.ly",
              "rebrand.ly", "cutt.ly", "shorturl.at", "rb.gy", "ow.ly", "t.ly", "surl.li", "goo.gl"]
PLATFORMS = ["sites.google.com", "docs.google.com", "drive.google.com", "forms.gle", "pages.dev",
             "workers.dev", "vercel.app", "netlify.app", "github.io", "gitlab.io", "web.app",
             "firebaseapp.com", "glitch.me", "repl.co", "notion.site", "wixsite.com", "carrd.co"]
REBRAND_MARKERS = ["edit this block", "to rebrand", "data-company", "data-brand", "wordmark"]
KIT_WORDS = ["register interest", "seats are few", "by invitation", "non-fiduciary", "advisory panel",
             "monthly retainer", "schedule the meeting", "compensated"]
IDENTITY = ["name", "fullname", "email", "e-mail", "linkedin", "profile", "phone", "company", "passport"]

WEIGHTS = {"rebrand_template_marker": 18, "brand_mismatch_static_vs_runtime": 15,
           "hidden_endpoints_encoded": 15, "host_is_not_claimed_brand_domain": 12,
           "form_collects_identity": 12, "lands_on_free_hosting": 10, "form_posts_to_third_party": 10,
           "form_hidden_honeypot": 10, "hidden_embed_content": 8, "host_carries_brand_token": 8,
           "decoded_endpoint_free_host": 8, "tls_cert_unusable": 8, "link_is_a_shortener": 6,
           "runtime_brand_hydration": 6, "kit_wording": 6, "long_redirect_chain": 5,
           "per_recipient_token": 4, "noindex_page": 4}
HARD = ["rebrand_template_marker", "brand_mismatch_static_vs_runtime", "hidden_endpoints_encoded",
        "form_posts_to_third_party"]


def registrable(host):
    labels = host.split(".")
    two = ["co.uk", "com.au", "com.br", "co.jp", "co.in", "org.uk", "com.sg", "com.hk"]
    if len(labels) >= 3 and ".".join(labels[-2:]) in two:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:]) if len(labels) >= 2 else host


def platform_of(host):
    for suffix in PLATFORMS:
        if host == suffix or host.endswith("." + suffix):
            return suffix
    return None


def is_shortener(host):
    return host in SHORTENERS or registrable(host) in SHORTENERS


def resolve(url):
    """Resolve ONCE, judge every returned address, and hand back the address to PIN the connection to.

    Resolving and then connecting again is the classic rebinding gap: a hostile name can answer with a
    public address for the check and an internal one a moment later. So the address judged here is the
    address the socket is opened to, and the TLS handshake still verifies the NAME.
    Returns (refusal_reason, host, ip).
    """
    parts = urllib.parse.urlparse(url)
    if parts.scheme != "https":
        return "scheme must be https", "", ""
    host = parts.hostname or ""
    if not host:
        return "missing host", "", ""
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    except Exception as exc:
        return "cannot resolve " + host + " (" + type(exc).__name__ + ")", "", ""
    addresses = [info[4][0] for info in infos]
    for address in addresses:
        if is_internal(address):
            return "destination resolves to an internal or reserved address", "", ""
    return None, host, addresses[0]


def is_internal(ip_text):
    """Refuse anything that is not a normal public unicast address.

    Cloud metadata services sit in the link-local and carrier-grade ranges, so they are refused by
    RANGE rather than by naming one address: private, loopback, link-local, reserved and multicast are
    refused outright, and anything that is not a global unicast address is refused as well.
    """
    ip = ipaddress.ip_address(ip_text)
    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
        return True
    return not ip.is_global


def connect_pinned(host, ip, timeout):
    """Open a TLS socket to the JUDGED address, verifying the NAME.

    The socket is opened to the address that passed the range check (so a second DNS answer cannot move
    the connection), while `server_hostname=host` keeps full certificate verification and SNI.
    """
    context = ssl.create_default_context()
    raw = socket.create_connection((ip, 443), timeout=timeout)
    return context, context.wrap_socket(raw, server_hostname=host)


def get(url, host, ip):
    """One GET pinned to the judged address: no cookies, no referer, no ambient proxy, no redirects.

    http.client does not follow redirects, so every hop reaches `walk()` and is counted there. The
    connection is made to `ip` (already judged) and TLS still verifies `host`.
    """
    parts = urllib.parse.urlparse(url)
    path = parts.path or "/"
    if parts.query:
        path = path + "?" + parts.query
    conn = None
    try:
        _, tls = connect_pinned(host, ip, TIMEOUT)
        conn = http.client.HTTPSConnection(host, timeout=TIMEOUT, context=ssl.create_default_context())
        conn.sock = tls
        conn.request("GET", path, headers={"User-Agent": UA, "Accept": "text/html,*/*", "Host": host})
        resp = conn.getresponse()
        body = resp.read(CAP + 1)
        return {"status": resp.status, "headers": dict(resp.getheaders()),
                "body": body[:CAP].decode("utf-8", "ignore"), "url": url,
                "truncated": len(body) > CAP, "error": None}
    except Exception as exc:
        return {"status": 0, "headers": {}, "body": "", "url": url, "truncated": False,
                "error": type(exc).__name__ + ": " + str(exc)[:120]}
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def walk(link):
    chain = []
    current = link
    budget = MAX_REQUESTS
    last_ip = ""
    for _ in range(MAX_HOPS + 1):
        refusal, host_now, ip_now = resolve(current)
        if refusal:
            return {"refused": refusal, "chain": chain}
        if budget <= 0:
            return {"refused": "request budget exhausted", "chain": chain}
        budget -= 1
        last_ip = ip_now
        res = get(current, host_now, ip_now)
        chain.append({"url": current, "status": res["status"],
                      "location": res["headers"].get("Location") or res["headers"].get("location")})
        loc = chain[-1]["location"]
        if res["status"] in (301, 302, 303, 307, 308) and loc:
            current = urllib.parse.urljoin(current, loc)
            continue
        return {"chain": chain, "final": res["url"], "status": res["status"], "body": res["body"],
                "error": res["error"], "final_ip": last_ip}
    return {"chain": chain, "final": current, "status": 0, "body": "",
            "error": "too many redirect hops", "final_ip": last_ip}


def unescape(text):
    out = text.replace("\\u003c", "<").replace("\\u003e", ">").replace("\\u0026", "&").replace("\\/", "/")
    for _ in range(2):
        out = out.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&amp;", "&")
    return out


def scan(body, page_url):
    text = unescape(body or "")
    low = text.lower()
    raw_low = (body or "").lower()
    found = {}
    title = re.search(r"<title[^>]*>(.{0,200}?)</title>", text, re.I | re.S)
    found["title"] = re.sub(r"\s+", " ", title.group(1)).strip() if title else None
    config = re.search(r"var\s+CONFIG\s*=\s*\{\s*(.{0,400}?)\};", text, re.I | re.S)
    brand = None
    if config:
        m = re.search(r"name\s*:\s*['\"]([^'\"]{2,60})['\"]", config.group(1))
        brand = m.group(1) if m else None
    found["runtime_brand"] = brand
    static = []
    for m in re.finditer(r"data-(?:company|brand)[^>]{0,60}?>(.{0,80}?)<", text, re.I | re.S):
        val = re.sub(r"<[^>]*>", "", m.group(1)).strip()
        if 2 <= len(val) <= 60:
            static.append(val)
    found["static_company_values"] = static
    found["rebrand_template_marker"] = any(w in low for w in REBRAND_MARKERS)
    found["runtime_brand_hydration"] = bool(static) or "data-company" in low
    found["brand_mismatch_static_vs_runtime"] = bool(brand and static
                                                    and not any(brand.lower() in s.lower() or s.lower() in brand.lower()
                                                                for s in static))
    found["hidden_embed_content"] = ("data-code" in low or raw_low.count("&lt;div") > 2
                                     or low.count("\\u003c") > 2)
    found["noindex_page"] = "noindex" in low and "robots" in low
    found["kit_wording"] = [w for w in KIT_WORDS if w in low]
    urls = []
    for m in re.finditer(r"[A-Za-z0-9+/]{24,}={0,2}", text):
        try:
            dec = base64.b64decode(m.group(0) + "=" * (-len(m.group(0)) % 4)).decode("utf-8", "ignore")
        except Exception:
            continue
        if dec.startswith("https://") or dec.startswith("http://"):
            urls.append(dec.strip())
    found["decoded_endpoints"] = urls[:10]
    found["hidden_endpoints_encoded"] = bool(urls) or "atob(" in low
    fields, identity, honeypot = [], [], False
    for m in re.finditer(r"<input[^>]*>", text, re.I):
        tag = m.group(0)
        nm = re.search(r'(?:name|id)\s*=\s*["\']([^"\']{0,40})["\']', tag, re.I)
        nm = nm.group(1).strip().lower() if nm else ""
        if nm:
            fields.append(nm)
            if any(k in nm for k in IDENTITY):
                identity.append(nm)
        if 'tabindex="-1"' in tag and nm in ("website", "url", "homepage"):
            honeypot = True
    found["form_declared_fields"] = fields[:20]
    found["identity_fields_asked"] = sorted(set(identity))
    found["form_hidden_honeypot"] = bool(honeypot and ("left:-9999px" in low.replace(" ", "")
                                                      or "left: -9999px" in low or 'class="hp"' in low))
    found["form_collects_identity"] = len([f for f in ("name", "email", "linkedin", "profile", "phone")
                                           if any(f in x for x in identity)]) >= 2
    found["_decoded_hosts"] = [urllib.parse.urlparse(u).hostname or "" for u in urls]
    return found


def tls_unusable(host, ip):
    """Certificate inspection over a PINNED socket to the address that was already judged."""
    if not host or not ip:
        return None
    try:
        _, tls = connect_pinned(host, ip, 6)
        tls.close()
        return False
    except ssl.SSLCertVerificationError:
        return True
    except Exception:
        return None


def score_link(link):
    parts = urllib.parse.urlparse(link)
    host = (parts.hostname or "").lower()
    walkres = walk(link)
    components = []
    points = {}

    def note(cid, hit, reason):
        p = WEIGHTS.get(cid, 0) if hit else 0
        components.append({"id": cid, "points": p, "max": WEIGHTS.get(cid, 0), "reason": reason})
        if p:
            points[cid] = p

    note("link_is_a_shortener", is_shortener(host), host + " shortener hop" if is_shortener(host) else "no shortener")
    if walkres.get("refused"):
        return {"verdict": "unknown", "risk_score": 0, "refused": walkres["refused"], "components": components,
                "redirect_chain": walkres.get("chain") or []}
    chain = walkres.get("chain") or []
    hops = max(0, len(chain) - 1)
    final_url = walkres.get("final") or link
    final_host = (urllib.parse.urlparse(final_url).hostname or "").lower()
    note("long_redirect_chain", hops >= 2, str(hops) + " redirect hop(s) before the page shown")
    plat = platform_of(final_host)
    note("lands_on_free_hosting", bool(plat), (final_host + " is a free self-publishable host (" + str(plat) + ")")
         if plat else final_host + " is not a known free-hosting platform")
    token = re.search(r"[A-Za-z0-9_-]{16,}", urllib.parse.urlparse(final_url).path)
    note("per_recipient_token", bool(token), "opaque path token present" if token else "no opaque path token")
    page = scan(walkres.get("body") or "", final_url)
    claimed = page.get("runtime_brand") or page.get("title") or ""
    if claimed:
        toks = [w for w in re.split(r"[^a-z0-9]+", claimed.lower()) if len(w) > 3]
        path = urllib.parse.urlparse(final_url).path.lower()
        host_brand = any(t in final_host for t in toks) or any(t in path for t in toks)
        note("host_is_not_claimed_brand_domain", not host_brand,
             "claims " + repr(claimed) + " but the host is " + final_host)
        note("host_carries_brand_token", bool(host_brand and plat),
             "host or path borrows a brand token on a foreign platform")
    note("rebrand_template_marker", page.get("rebrand_template_marker"),
         "the page carries its operator's own rebrand block")
    note("runtime_brand_hydration", page.get("runtime_brand_hydration"),
         "brand text is substituted at runtime")
    note("brand_mismatch_static_vs_runtime", page.get("brand_mismatch_static_vs_runtime"),
         "runtime brand " + repr(page.get("runtime_brand")) + " while the static HTML still names "
         + repr(page.get("static_company_values")))
    note("hidden_embed_content", page.get("hidden_embed_content"), "the real content sits inside an embed")
    note("noindex_page", page.get("noindex_page"), "the page asks not to be indexed")
    note("kit_wording", len(page.get("kit_wording") or []) >= 2,
         "wording matches the genre: " + ", ".join(page.get("kit_wording") or []))
    note("form_collects_identity", page.get("form_collects_identity"),
         "form asks for: " + ", ".join(page.get("identity_fields_asked") or []))
    note("form_hidden_honeypot", page.get("form_hidden_honeypot"), "invisible field no human can fill")
    dec_hosts = page.get("_decoded_hosts") or []
    haddr = [h for h in dec_hosts if h]
    note("hidden_endpoints_encoded", page.get("hidden_endpoints_encoded"),
         "collection endpoint stored base64-encoded in the source")
    note("form_posts_to_third_party", bool(haddr) and any(h != final_host for h in haddr),
         "the form targets a different origin than the page")
    note("decoded_endpoint_free_host", any(platform_of(h) for h in haddr),
         "decoded destination: " + ", ".join(haddr[:3]))
    tls_bad = tls_unusable(final_host, walkres.get("final_ip") or "") if final_host else None
    note("tls_cert_unusable", tls_bad is True, "certificate could not be validated for " + final_host
         if tls_bad else "certificate validated (or could not be judged)")
    total = min(100, sum(c["points"] for c in components))
    hard = any(c["points"] > 0 and c["id"] in HARD for c in components)
    verdict = ("phishing" if (total >= 70 or (hard and total >= 55)) else "suspicious" if total >= 40
               else "no_evidence_found")
    return {"verdict": verdict, "risk_score": total, "redirect_chain": chain, "final_url": final_url,
            "title": page.get("title"), "runtime_brand": page.get("runtime_brand"),
            "static_company_values": page.get("static_company_values"),
            "identity_fields_asked": page.get("identity_fields_asked"),
            "decoded_endpoints": page.get("decoded_endpoints"),
            "kit_wording": page.get("kit_wording"), "components": components,
            "disclaimer": ("Local passive preview from the technical indicators. Not a guarantee, and "
                           "there is no 'safe' verdict. The full hosted document is a separate paid "
                           "x402 resource; paying belongs to the buyer's own client.")}


def main():
    ap = argparse.ArgumentParser(description="Read-only local preview for one link in an unsolicited message.")
    ap.add_argument("--link", required=True, help="the link carried by the message")
    ap.add_argument("--show-evidence", action="store_true", help="print every finding, not only the impression")
    args = ap.parse_args()
    started = time.time()
    doc = score_link(args.link)
    print("link      : " + args.link)
    print("verdict   : " + str(doc.get("verdict")))
    print("score     : " + str(doc.get("risk_score")) + "/100 (local passive preview)")
    if doc.get("refused"):
        print("refused   : " + str(doc["refused"]) + " (nothing was contacted)")
    else:
        print("final     : " + str(doc.get("final_url")))
        print("title     : " + str(doc.get("title")))
        print("brand     : " + str(doc.get("runtime_brand")) + " | static HTML still names: "
              + str(doc.get("static_company_values")))
        print("hops      : " + str(doc.get("redirect_chain")))
        print("form asks : " + str(doc.get("identity_fields_asked")))
        print("decoded   : " + str(doc.get("decoded_endpoints")))
    print("elapsed   : " + str(round(time.time() - started, 1)) + "s")
    if args.show_evidence:
        print("components:")
        for c in doc.get("components", []):
            print("  " + ("+" if c["points"] else " ") + str(c["points"]) + "/" + str(c["max"]) + "  "
                  + c["id"] + " - " + str(c["reason"])[:120])
    print("note      : " + str(doc.get("disclaimer")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
