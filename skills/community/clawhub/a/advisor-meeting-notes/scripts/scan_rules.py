"""Data tables for scan_transcript.py (moved out to keep the script small; edit them here)."""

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
