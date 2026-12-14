#!/usr/bin/env python3
"""Prepare a call for review: numbered turns, keyword first pass, cues, tasks, KYC coverage, evidence candidates.

    python scan_transcript.py call.vtt [--staff "Dana Price"] [--checklist references/checklists/<pack>.md]
                              [--region us|uk] [--out scan.json] [--turns turns.md]

Reads VTT, SRT, Zoom text or "Speaker: text" lines (else chat_to_transcript.py first). The keyword pass only
catches anticipated wording; the agent's full read against the checklist is the real review.
"""
from __future__ import annotations

import argparse, json, os, re, sys
from collections import Counter

NEG = re.compile(r"\b(no|not|never|can'?t|cannot|won'?t|isn'?t|aren'?t|don'?t|doesn'?t|nobody|nothing)\b[^.?!]{0,25}$", re.I)
# (id, severity, area, pattern, why, negation-sensitive)
RULES = [
    ("guarantee", "high", "Promissory language", r"\bguarantee[sd]?\b|\bcan'?t lose\b|\brisk[- ]free\b|\bno risk\b|\bsure thing\b|\b100 ?% safe\b|\bpromise you\b|\bnever (?:go|goes) down\b|\bzero risk\b|\b(?:completely|totally|perfectly|100 ?%) safe\b|\bcan'?t (?:go|fail) wrong\b|\bno downside\b",
     "Guaranteeing outcomes or denying risk is prohibited.", True),
    ("prediction", "high", "Performance projection", r"\b(?:will|you'?ll|going to|gonna) (?:make|earn|return|get|give you|double|grow by)\b[^.?!]{0,30}\d+ ?(?:%|percent)|\bdouble your money\b",
     "Projected returns must not be presented as certain.", True),
    ("off_channel", "high", "Off-channel communication", r"\btext me\b|\bwhats ?app\b|\bsignal app\b|\btelegram\b|\bmy personal (?:e-?mail|phone|cell|number)\b|\bdm me\b",
     "Business must use approved, recorded channels.", False),
    ("pressure", "high", "Pressure / urgency", r"\bact (?:now|today|fast)\b|\btoday only\b|\bbefore it'?s too late\b|\blimited time\b|\bdecide (?:right )?now\b|\bwindow (?:is )?closing\b|\b(?:mad|crazy|foolish) not to\b|\bbefore the deadline\b|\bonly (?:a few|two|three) (?:spots|places) left\b|\bdon'?t miss (?:out|this)\b",
     "Undue pressure is inconsistent with the customer's interests.", True),
    ("discretion", "high", "Trading without authority", r"\bi'?ll just (?:go ahead and )?(?:buy|sell|move|switch|place)\b|\bwithout (?:asking|checking with) you\b|\bdon'?t worry,? i'?ll handle (?:the )?trades\b",
     "Acting without authority needs written discretion.", False),
    ("selling_away", "high", "Outside business / private deal", r"\bprivate\b[^.?!]{0,25}\b(?:deal|placement|investment|opportunity|offering|fund)\b|\bmy (?:side|own) (?:business|company|fund)\b|\binvest (?:with|in) me\b|\b(?:my|our) (?:brother|sister|cousin|friend|wife|husband|son|daughter)(?:-in-law)?'?s? (?:company|business|startup|fund|deal)\b|\blend (?:you|me)\b|\bborrow (?:from you|money)\b",
     "Outside business, private deals and borrowing need firm approval or are prohibited.", False),
    ("confidentiality", "high", "Other client's information", r"\b(?:another|one of my|my other) clients?,? [A-Z][a-z]+\b|\bclient of mine,? [A-Z][a-z]+\b",
     "Disclosing another customer's affairs breaches confidentiality.", False),
    ("complaint", "high", "Possible complaint", r"\bcomplain\w*\b|\b(?:my |a )lawyer\b|\bregulator\b|\bunauthori[sz]ed\b|\byou never told me\b|\bi didn'?t (?:agree|authori[sz]e|know)\b|\bnobody (?:told|explained)\b|\bnot happy\b|\bupset about\b",
     "Possible complaint: log and escalate.", False),
    ("rollover", "medium", "Rollover / switch recommendation", r"\broll(?:ing)? ?over\b[^.?!]{0,40}\b(?:401|403|pension|ira|plan)\b|\b(?:401|403)\(?k\)?[^.?!]{0,40}\broll|\bswitch(?:ing)? (?:your|the) (?:annuity|policy|fund)s?\b|\breplace (?:your|the) (?:annuity|policy)\b|\bpension transfer\b|\bmove (?:your|the) (?:old )?(?:pension|401\(?k\)?|403\(?b\)?|plan)\b[^.?!]{0,30}\b(?:into|to) (?:an |our |my |the )?(?:firm'?s )?(?:ira|annuity|sipp|account)\b",
     "Switches need a documented comparison of costs, features and alternatives.", False),
    ("complex_product", "medium", "Complex or high-risk product", r"\bannuit(?:y|ies)\b|\bleveraged etf\b|\boptions? trading\b|\bcrypto\w*\b|\bbitcoin\b|\bstructured notes?\b|\bprivate equity\b|\bmargin\b|\binverse etf\b",
     "Complex products need enhanced suitability and cost/risk explanation.", False),
    ("tax_advice", "medium", "Tax or legal statement", r"\btax[- ]free\b|\bno tax(?:es)?\b|\bwon'?t pay (?:any )?tax\b|\bavoid (?:the )?tax\b|\bestate tax\b",
     "Tax statements should be qualified or referred to a tax professional.", True),
    ("gift", "low", "Gifts and entertainment", r"\bgift card\b|\btickets? (?:to|for)\b|\bmy treat\b|\bon me\b|\bpresent for you\b",
     "Gifts and entertainment must be within firm limits and logged.", False),
]
CAT = {"guarantee": "promissory", "prediction": "projection", "off_channel": "off_channel", "pressure": "pressure",
       "discretion": "discretion", "selling_away": "outside_business", "confidentiality": "confidentiality",
       "complaint": "complaint", "rollover": "switch_rollover", "complex_product": "complex_product",
       "tax_advice": "tax_legal", "gift": "gifts", "vulnerable_client": "vulnerability",
       "recommendation_without_risk_or_cost": "risk_cost_disclosure"}
DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "checklists", "wealth-advice.md")
CUES = {
    "vulnerability": r"\bmemory\b|\bforget(?:ful|ting)?\b|\bconfus\w+\b|\bdementia\b|\balzheimer\w*\b|\bwidow\w*\b|\b(?:husband|wife|partner) (?:passed|died)\b|\bpassed away\b|\bdiagnos\w+\b|\bchemo\w*\b|\bhospital\w*\b|\bcarer\b|\bcaregiver\b|\bhandles? (?:my|the) (?:money|finances|accounts)\b|\b(?:son|daughter|nephew|niece) (?:handles|manages|takes care)\b",
    "life_event": r"\bretir\w+\b|\bdivorc\w+\b|\bnew baby\b|\bpregnan\w+\b|\bgrandchild\w*\b|\binherit\w*\b|\bsold (?:the|our|my) (?:house|business)\b|\bnew job\b|\blaid off\b|\bjob loss\b|\bmarried\b|\bwedding\b|\bcollege\b|\btuition\b",
}
KYC = {
    "risk_tolerance": r"\brisk (?:tolerance|appetite|profile)\b|\bcomfortable with (?:risk|swings|losses|volatility)\b|\bhow would you feel if\b|\bdrop (?:by|of) \d+",
    "time_horizon": r"\btime horizon\b|\bwhen (?:do|will) you need\b|\bhow long\b|\bin \d+ years\b|\bby (?:age|the time)\b",
    "liquidity": r"\bliquidity\b|\bemergency fund\b|\bcash (?:needs|reserve|on hand)\b|\baccess (?:to )?(?:the|your) money\b|\bsurrender (?:charge|period)\b",
    "objectives": r"\bgoals?\b|\bobjectives?\b|\bwhat (?:matters|do you want)\b|\bincome (?:need|goal)\b",
    "financial_situation": r"\bincome\b|\bexpenses\b|\bnet worth\b|\bdebts?\b|\bmortgage\b|\bassets\b|\bsocial security\b|\bpension\b",
    "experience": r"\b(?:invested|investing) before\b|\bexperience with\b|\bfamiliar with\b|\bhave you (?:ever )?(?:owned|held|invested)\b",
    "costs_fees": r"\bfees?\b|\bcosts?\b|\bexpense ratio\b|\bcommission\b|\bsurrender charge\b|\bbasis points\b",
    "risks_explained": r"\bcould lose\b|\brisk(?:s|y)? (?:is|are|of)\b|\bvolatil\w+\b|\bno guarantees?\b|\bnot guaranteed\b|\bmarket (?:risk|downturn|drop)\b|\bgo down\b",
}
RECOMMEND = re.compile(r"\b(?:i(?:'d| would)? recommend|my recommendation|you should (?:buy|sell|move|put|invest|switch|roll)|i(?:'d| would)? suggest (?:we|you)|i(?:'d| would) (?:move|put|switch|invest|buy|sell)|let'?s (?:buy|sell|move|put|switch|roll))\b", re.I)
TASK = re.compile(r"\b(?:i'?ll|i will|we'?ll|we will|i'?m going to|let me|can you|could you|please|you'?ll need to|you can)\s+(?:send|email|call|schedule|set up|prepare|draft|get|check|look into|follow up|update|review|run|book|forward|sign|bring|gather|find|talk to)\b[^.?!]*", re.I)
WHEN = re.compile(r"\b(?:today|tomorrow|tonight|this (?:week|month|friday|monday|afternoon)|next (?:week|month|monday|tuesday|wednesday|thursday|friday|quarter|meeting)|by (?:monday|tuesday|wednesday|thursday|friday|end of (?:the )?(?:week|month|year)|\w+ \d{1,2}(?:st|nd|rd|th)?)|(?:on|before) (?:monday|tuesday|wednesday|thursday|friday)|in (?:two|three|\d+) (?:days|weeks))\b", re.I)
MONEY = re.compile(r"(?:\$|£|€)\s?\d[\d,]*(?:\.\d+)?(?:\s?(?:k|m|million|thousand))?|\b\d[\d,]*(?:\.\d+)? (?:dollars|pounds|thousand|million)\b", re.I)
TS = re.compile(r"(\d{1,2}:\d{2}(?::\d{2})?)(?:[.,]\d+)?")


def load_checklist(path):
    txt = open(path, encoding="utf-8").read()
    ck = {"meta": dict(re.findall(r"^(id|staff_role|customer_role|outputs):[ \t]*(.+?)[ \t]*$", txt, re.M)),
          "cats": [], "reqs": [], "hints": [], "evidence": []}
    sec, fence = "", False
    for ln in txt.splitlines():
        if ln.startswith("## "):
            sec, fence = ln[3:].strip().lower(), False; continue
        if ln.startswith("```"):
            fence = not fence; continue
        m = re.match(r"^\|\s*`([a-z0-9_]+)`\s*\|", ln)
        if m:
            key = "cats" if sec.startswith("must not") else "reqs" if sec.startswith("must happen") else None
            if key:
                ck[key].append(m.group(1))
        elif fence and sec.startswith(("keyword hints", "evidence hints")) and " | " in ln:
            parts = [x.strip() for x in ln.split(" | ", 3 if sec.startswith("keyword") else 1)]
            try:
                rx = re.compile(parts[-1], re.I)
            except re.error as e:
                sys.exit(f"Bad regex in checklist hint '{ln}': {e}")
            if sec.startswith("keyword") and len(parts) == 4 and parts[1] in ("high", "medium", "low"):
                ck["hints"].append((parts[0], parts[1], parts[2], rx))
            elif sec.startswith("evidence") and len(parts) == 2:
                ck["evidence"].append((parts[0], rx))
    return ck


def parse(text):
    """Return a list of {t, speaker, text} turns from VTT/SRT/Zoom/Teams/plain transcripts."""
    turns, t = [], ""
    lines = text.replace("\r", "").split("\n")
    for raw in lines:
        ln = raw.strip().replace("</v>", "")
        if not ln or ln == "WEBVTT" or ln.isdigit() or ln.startswith(("NOTE", "STYLE")):
            continue
        if "-->" in ln:
            m = TS.search(ln); t = m.group(1) if m else t; continue
        m = re.match(r"^\[?(\d{1,2}:\d{2}(?::\d{2})?)\]?\s+(.*)$", ln)
        if m:
            t, ln = m.group(1), m.group(2)
        ln = re.sub(r"^[-\u2013] ", "", ln)
        m = re.match(r"^<v ([^>]+)>(.*?)(?:</v>)?$", ln) or re.match(r"^([A-Z][\w.'\- ]{0,40}?)\s*:\s+(.+)$", ln)
        if m:
            turns.append({"t": t, "speaker": m.group(1).strip(), "text": m.group(2).strip()})
        elif turns:
            turns[-1]["text"] += " " + ln
        else:
            turns.append({"t": t, "speaker": "Unknown", "text": ln})
    return turns


def negated(text, start):
    return bool(NEG.search(text[max(0, start - 60):start]))


def scan(turns, advisor=None, region="us", window=4, ck=None):
    ck = ck or (load_checklist(DEFAULT) if os.path.exists(DEFAULT) else
                {"meta": {}, "cats": list(CAT.values()) + ["suitability_gap"], "reqs": [], "hints": [], "evidence": []})
    cats = set(ck["cats"])
    rules = [r for r in RULES if CAT[r[0]] in cats]
    speakers = Counter(x["speaker"] for x in turns)
    if not advisor:  # the advisor usually speaks first
        advisor = turns[0]["speaker"] if turns else None
    words = Counter()
    flags, cues, tasks, money = [], {k: [] for k in CUES}, [], []
    kyc = {k: [] for k in KYC}
    evidence = {r: [] for r in ck["reqs"]}
    for i, x in enumerate(turns):
        s, txt = x["speaker"], x["text"]
        words[s] += len(txt.split())
        role = "advisor" if s == advisor else "client"
        for rid, sev, area, pat, why, neg in rules:
            for m in re.finditer(pat, txt, re.I):
                if neg and negated(txt, m.start()):
                    continue
                if rid == "complaint" and role == "advisor":
                    continue
                if role != "advisor" and rid in ("guarantee", "prediction", "tax_advice") and txt.rstrip().endswith("?"):
                    continue  # a client asking "is it guaranteed?" is not a promise; the advisor's answer is what counts
                if rid in ("guarantee", "prediction", "pressure", "discretion", "selling_away", "confidentiality", "off_channel", "gift") and role != "advisor":
                    sev_ = "medium"  # the client said it: check the advisor's response
                else:
                    sev_ = sev
                flags.append({"rule": rid, "category": CAT[rid], "severity": sev_, "area": area, "turn": i, "t": x["t"], "speaker": s, "role": role,
                              "quote": snippet(txt, m.start(), m.end()), "why": why})
                break
        for cat, sev, who, rx in ck["hints"]:
            m = rx.search(txt)
            if m and cat in cats and who in ("any", "staff" if role == "advisor" else "customer") \
                    and not any(f["turn"] == i and f["category"] == cat for f in flags):
                flags.append({"rule": "hint:" + cat, "category": cat, "severity": sev, "area": "Checklist hint: " + cat,
                              "turn": i, "t": x["t"], "speaker": s, "role": role, "quote": snippet(txt, m.start(), m.end()),
                              "why": "Checklist keyword hint; judge in context."})
        if role == "advisor":
            for r, rx in ck["evidence"]:
                if r in evidence and rx.search(txt):
                    evidence[r].append(i)
        for k, pat in CUES.items():
            if re.search(pat, txt, re.I):
                cues[k].append({"turn": i, "t": x["t"], "speaker": s, "quote": snippet(txt, *re.search(pat, txt, re.I).span())})
        for k, pat in KYC.items():
            if re.search(pat, txt, re.I) and not (k == "risks_explained" and re.search(r"\bno risk\b|\brisk[- ]free\b", txt, re.I)):
                kyc[k].append(i)
        for m in TASK.finditer(txt):
            w = WHEN.search(txt[m.start():m.end() + 60])
            tasks.append({"turn": i, "t": x["t"], "speaker": s, "owner": "advisor" if role == "advisor" and not m.group(0).lower().startswith(("can you", "could you", "please", "you'll", "you can")) else "client",
                          "text": m.group(0).strip()[:160], "when": w.group(0) if w else None})
        money += [{"turn": i, "amount": m.group(0)} for m in MONEY.finditer(txt)]
        if RECOMMEND.search(txt) and role == "advisor" and "risk_cost_disclosure" in cats:
            near = " ".join(t["text"] for t in turns[max(0, i - window): i + window + 1])
            missing = [k for k in ("risks_explained", "costs_fees") if not re.search(KYC[k], near, re.I)]
            if missing:
                flags.append({"rule": "recommendation_without_risk_or_cost", "category": "risk_cost_disclosure", "severity": "medium",
                              "area": "Recommendation without " + " or ".join(m.replace("_explained", "").replace("_", "/") for m in missing),
                              "turn": i, "t": x["t"], "speaker": s, "role": role, "quote": snippet(txt, *RECOMMEND.search(txt).span()),
                              "why": "Recommendations should be accompanied by a discussion of risks and costs (Reg BI / Consumer Duty)."})
    if cues["vulnerability"] and "vulnerability" in cats:
        flags.append({"rule": "vulnerable_client", "severity": "medium", "area": "Possible vulnerable client", "turn": cues["vulnerability"][0]["turn"],
                      "t": cues["vulnerability"][0]["t"], "speaker": cues["vulnerability"][0]["speaker"], "role": "client",
                      "quote": cues["vulnerability"][0]["quote"], "category": "vulnerability",
                      "why": "Record the circumstances, confirm a trusted contact (FINRA 4512/2165) or apply vulnerable-customer guidance (FCA FG21/1)."})
    total = sum(words.values()) or 1
    order = {"high": 0, "medium": 1, "low": 2}
    if "suitability_gap" not in cats:
        kyc = {}
    meta = ck["meta"]
    return {"advisor": advisor, "region": region, "checklist_id": meta.get("id"), "staff_role": meta.get("staff_role", "advisor"),
            "customer_role": meta.get("customer_role", "client"), "outputs": meta.get("outputs"),
            "required_items": ck["reqs"], "evidence_candidates": evidence,
            "turns": len(turns), "speakers": dict(speakers),
            "talk_share": {k: round(v / total, 2) for k, v in words.items()},
            "flags": sorted(flags, key=lambda f: (order[f["severity"]], f["turn"])),
            "flag_counts": dict(Counter(f["severity"] for f in flags)),
            "kyc_coverage": {k: bool(v) for k, v in kyc.items()},
            "kyc_missing": [k for k, v in kyc.items() if not v],
            "cues": cues, "tasks": tasks, "amounts": money}


def snippet(text, a, b, pad=60):
    s = text[max(0, a - pad):min(len(text), b + pad)].strip()
    return ("…" if a > pad else "") + s + ("…" if b + pad < len(text) else "")


def markdown(r):
    L = [f"## Transcript scan: {r['flag_counts'].get('high', 0)} high, {r['flag_counts'].get('medium', 0)} medium, {r['flag_counts'].get('low', 0)} low flags",
         "", f"{r['turns']} turns; checklist: {r['checklist_id']}; {r['staff_role']}: {r['advisor']}; talk share: " + ", ".join(f"{k} {v:.0%}" for k, v in r["talk_share"].items()), ""]
    if r["flags"]:
        L += ["| Severity | Time | Speaker | Area | Quote |", "|---|---|---|---|---|"]
        L += [f"| {f['severity'].upper()} | {f['t']} | {f['speaker']} | {f['area']} | {f['quote']} |" for f in r["flags"]]
    if r["kyc_coverage"]:
        L += ["", "**KYC topics not discussed:** " + (", ".join(r["kyc_missing"]) or "none")]
    if r["required_items"]:
        ev = r["evidence_candidates"]
        L += ["", "**Required items** (candidate evidence by turn; confirm each by reading): "
              + "; ".join(f"{k}: {', '.join(map(str, v)) if v else 'none found'}" for k, v in ev.items())]
    if r["tasks"]:
        L += ["", "**Candidate tasks:**"] + [f"- [{t['owner']}] {t['text']}" + (f" (when: {t['when']})" if t["when"] else "") for t in r["tasks"]]
    for k, v in r["cues"].items():
        if v:
            L += ["", f"**{k.replace('_', ' ').capitalize()} cues:** " + "; ".join(f"{c['t']} {c['quote']}" for c in v[:5])]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("transcript")
    ap.add_argument("--staff", "--advisor", dest="advisor", help="staff member's name (default: first speaker)")
    ap.add_argument("--checklist", default=DEFAULT, help="checklist file (default: wealth-advice)")
    ap.add_argument("--region", choices=["us", "uk"], default="us"); ap.add_argument("--out", default="scan.json")
    ap.add_argument("--turns", default="turns.md", help="numbered transcript to cite findings against")
    a = ap.parse_args()
    turns = parse(open(a.transcript, encoding="utf-8", errors="replace").read())
    if not turns:
        sys.exit("No transcript text found.")
    if len({x["speaker"] for x in turns} - {"Unknown"}) < 2 or turns[0]["speaker"] == "Unknown":
        print("WARNING: no speakers found; convert with chat_to_transcript.py first", file=sys.stderr)
    if not os.path.exists(a.checklist):
        sys.exit(f"Checklist not found: {a.checklist}")
    r = scan(turns, a.advisor, a.region, ck=load_checklist(a.checklist))
    r["checklist"] = os.path.abspath(a.checklist)
    r["transcript"] = turns
    json.dump(r, open(a.out, "w", encoding="utf-8"), indent=1)
    with open(a.turns, "w", encoding="utf-8") as f:
        for i, x in enumerate(turns):
            role = r["staff_role"].upper() if x["speaker"] == r["advisor"] else r["customer_role"]
            f.write(f"[{i}] {x['t'] or '--'} {x['speaker']} ({role}): {x['text']}\n")
    print(markdown(r)); print(f"\nFull scan: {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
