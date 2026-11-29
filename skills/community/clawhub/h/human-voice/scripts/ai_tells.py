#!/usr/bin/env python3
"""ai_tells.py: deterministic audit for machine-prose patterns (English, Italian, Spanish).

Usage:
    python3 ai_tells.py draft.txt [more.txt ...] [--lang auto|en|it|es] [--json]
    cat draft.txt | python3 ai_tells.py -

It counts and locates patterns. It does not rewrite, and it is not an AI-authorship
detector: a low score means fewer known tells, not "human". Read the text as well.
Exit code is 0 whenever analysis ran, unless --fail-over N is set and a file scores above N.
"""
import argparse
import json
import re
import statistics
import sys
from collections import Counter

H, M, L = "H", "M", "L"
WEIGHT = {H: 3, M: 2, L: 1}
I = re.I
IM = re.I | re.M


def P(code, sev, label, pattern, flags=I):
    return (code, sev, label, re.compile(pattern, flags))


# ---------------------------------------------------------------- English
EN = [
    # Contrastive binaries and negative parallelism
    P("CB", H, "contrastive binary (not just X but Y)",
      r"\bnot (?:just|only|merely|simply)\b[^.!?\n]{1,80}?(?:\bbut\b|\bit'?s\b|\bit is\b|\bthey'?re\b|—)"),
    P("CB", H, "contrastive binary (isn't X. It's Y)",
      r"\b(?:isn'?t|aren'?t|wasn'?t|weren'?t|is not|are not|was not|were not)\b[^.!?\n]{1,80}?[.;—–]\s*"
      r"(?:it'?s|it is|it was|they'?re|they are|that'?s|this is)\b"),
    P("CB", M, "contrastive binary (not X but Y)",
      r"\bnot (?!sure\b|certain\b|yet\b|only\b|just\b)[^.,;!?\n]{1,40}?,?\s+but\b"),
    P("CB", M, "contrastive tail (X, not Y.)", r",\s*not\s+[a-z][^,.;!?\n]{0,40}[.;]"),
    P("CB", L, "rather than", r"\brather than\b"),
    P("CB", H, "negative listing (Not a X. Not a Y.)",
      r"\b(?:not|no) (?:a|an|the)\b[^.\n]{1,40}\.\s+(?:not|no) (?:a|an|the)\b"),
    # Staging, significance, suspense
    P("SS", H, "significance signalling",
      r"\b(?:this|that|which|here'?s why (?:this|that|it)) matters\b|\bwhy (?:this|that|it) matters\b|"
      r"\bthe key (?:insight|takeaway|point|question|difference) (?:is|here)\b|"
      r"\bwhat'?s (?:interesting|important|striking|notable|remarkable) (?:is|here)\b|"
      r"\bthis is (?:important|significant|critical) because\b"),
    P("SH", H, "suspense hook (The result? / Here's the thing)",
      r"(?:^|[.!?]\s+)(?:the|my|your|our) (?:result|answer|catch|kicker|twist|truth|problem|reason|upshot|"
      r"bottom line|verdict|secret|lesson)\?|\bhere'?s the (?:thing|deal|kicker|catch|truth|problem|twist)\b"),
    P("SH", M, "colon reveal (The catch:)",
      r"\bthe (?:catch|kicker|twist|upshot|bottom line|short version|punchline)\s*:|\b(?:it|this) has a name\b"),
    P("SH", H, "staged truth", r"\bthe (?:uncomfortable|hard|simple|honest|real|brutal) truth\b"),
    P("SH", M, "it turns out", r"\bit turns out\b"),
    P("AE", H, "dramatic closer",
      r"\b(?:let that sink in|read that again|full stop|that distinction matters|"
      r"that'?s the (?:real )?(?:win|point|lesson|whole point)|that is the (?:real )?(?:win|point))\b"),
    P("DEEP", M, "saying that sounds deep",
      r"\b(?:the real (?:question|issue|problem|story|work|answer|win|test|reason)|at (?:its|the) core|"
      r"at the heart of|what really matters|the deeper (?:issue|question|point|problem)|in reality)\b"),
    P("SRC", M, "self-ranking",
      r"\b(?:the (?:single )?most important (?:thing|point|part|lesson)|the deepest|crucially|"
      r"most importantly|above all)\b"),
    P("MS", H, "meta-signposting",
      r"\blet'?s (?:dive|break|unpack|explore|take a (?:closer )?look|walk through)\b|"
      r"\bin this (?:post|article|piece|guide|section),? (?:I|we)\b|\bbelow,? (?:I|we)\b|\bto be clear\b|"
      r"\blet me be (?:clear|direct|honest|blunt)\b|"
      r"\bit'?s worth (?:noting|mentioning|flagging|pointing out|being clear|saying)\b|"
      r"\b(?:it is|it'?s) important to (?:note|remember|understand|recognise|recognize)\b|"
      r"\bneedless to say\b|\bwithout further ado\b|\bhere'?s what you need to know\b"),
    P("CDF", H, "candour flag",
      r"\b(?:honestly|frankly|candidly)\b|\bthe honest (?:answer|truth|take|version)\b|"
      r"\bto be (?:honest|frank|candid)\b|\bi'?ll be (?:direct|honest|blunt|straight)\b|\breal talk\b"),
    P("ARR", M, "arguing with no one",
      r"\byou might (?:think|assume|expect)\b|\bit would be (?:wrong|easy|tempting) to\b|"
      r"\b(?:i'?m not saying|don'?t get me wrong|this is not to say|that'?s not to say)\b|"
      r"\bone might be tempted\b|\ba tempting approach\b"),
    P("VP", H, "validation opener",
      r"\byou'?re (?:absolutely|completely|totally|exactly) (?:right|correct)\b|"
      r"\bgreat (?:question|point|catch)\b|\bexcellent (?:question|point)\b|"
      r"\b(?:sharp|astute|great) (?:observation|instinct)\b|"
      r"\bis (?:correct|right), and (?:it )?can be made (?:more )?precise\b"),
    P("RG", M, "restatement gloss",
      r"\bin other words\b|\bput (?:differently|simply|another way)\b|\bsimply put\b|\bthat is to say\b"),
    P("DT", M, "deflating tail", r",\s*(?:and|but)\s+(?:nothing|no) more\b|,\s*and that'?s (?:the point|it|all)\b"),
    P("CCC", M, "unearned inevitability",
      r"\bfalls? (?:straight |directly )?out of\b|\bfollows directly\b|\bit'?s no (?:coincidence|accident)\b"),
    P("VAGUE", H, "vague declarative",
      r"\bthe (?:implications|stakes|consequences|reasons|risks|benefits) are "
      r"(?:significant|high|real|structural|profound|enormous|clear|substantial)\b|"
      r"\bthis is (?:genuinely|really|truly) (?:hard|difficult|important)\b"),
    P("AGENCY", M, "false agency",
      r"\bthe (?:data|numbers|market|culture|conversation|decision|story|evidence) "
      r"(?:tells?|rewards?|shifts?|moves?|emerges?|speaks?|wants?)\b"),
    # Content patterns
    P("INFL", H, "inflated significance",
      r"\bpivotal\b|\btestament to\b|\b(?:enduring|lasting) legacy\b|"
      r"\bplays? an? (?:crucial|vital|key|pivotal|significant|important) role\b|"
      r"\bmarks? an? (?:significant|major|pivotal|new) (?:shift|moment|milestone|chapter)\b|"
      r"\bin today'?s (?:fast-paced|digital|ever-changing|rapidly evolving|modern|competitive)\b|"
      r"\bever-(?:changing|evolving)\b|\brapidly evolving\b|\bthe future (?:looks|is) bright\b|"
      r"\bexciting (?:times|new chapter)\b|\bonly time will tell\b|\bsetting the stage\b|\bindelible\b"),
    P("PROMO", H, "sales-pitch word",
      r"\bnestled\b|\bvibrant\b|\bseamless(?:ly)?\b|\bcutting-edge\b|\bworld-class\b|\bstate-of-the-art\b|"
      r"\bgame[- ]chang(?:er|ing)\b|\bunlock(?:s|ing)? (?:the|your|new|value|growth|potential)\b|"
      r"\belevate[sd]?\b|\bempower(?:s|ing)?\b|\bsupercharge\b|\brevolutioni[sz]e\b|\btransformative\b|"
      r"\bunparalleled\b|\bbest-in-class\b|\bbreathtaking\b|\bin the heart of\b"),
    P("PHANTOM", H, "phantom authority",
      r"\bexperts (?:say|argue|agree|believe|note|suggest)\b|\bstudies (?:show|suggest|have shown)\b|"
      r"\bresearch (?:shows|suggests|has shown)\b|\bmany (?:believe|argue|experts)\b|"
      r"\bit is widely (?:known|believed|recognised|recognized|accepted)\b|\bobservers (?:note|say)\b"),
    P("ING", H, "empty -ing rider",
      r",\s*(?:highlighting|underscoring|emphasi[sz]ing|reflecting|showcasing|demonstrating|illustrating|"
      r"signall?ing|symboli[sz]ing|paving the way|ensuring|fostering|reinforcing|cementing|"
      r"contributing to|cultivating|encompassing)\b"),
    P("ASSOC", L, "vague association", r"\b(?:associated with|in connection with|linked to|tied to)\b"),
    P("END", H, "generic ending",
      r"(?:^|[.!?]\s+)(?:in conclusion|in summary|to sum up|ultimately|overall|all in all)\b", IM),
    P("END", M, "stock phrase", r"\bat the end of the day\b|\bwhen it comes to\b|\bin a world where\b"),
    P("COPULA", M, "dressed-up copula", r"\b(?:serves|stands|acts|functions|operates) as\b|\bboasts\b"),
    P("RESID", H, "assistant residue",
      r"\bas an ai\b|\bi hope this helps\b|\blet me know if\b|\bfeel free to\b|\bhappy to help\b|"
      r"\bi'?d be happy to\b|\bwould you like me to\b|\bwant me to\b|^\s*(?:certainly|absolutely|of course)!", IM),
    P("RESID", H, "knowledge-limit disclaimer",
      r"\bas of my (?:last|latest) (?:update|training)\b|\bnot (?:widely|publicly|extensively) "
      r"(?:documented|available|disclosed)\b|\bbased on (?:the )?available information\b"),
    # Colon reveals and fake insight (from no-ai-slop)
    P("CR", H, "colon reveal (The best part: ...)",
      r"(?:^|[.!?]\s+)(?:the|my|our|your|one) (?:best|worst|real|key|hard|tricky|interesting|surprising|wild|crazy|fun|"
      r"clever|smart|simple|only|big|biggest|scary) (?:part|bit|thing|detail|trick|move|news|fix|answer|lesson|takeaway|win)"
      r"\b[^:\n.!?]{0,40}:\s|\bthe (?:detail|thing|part|trick|piece|move) that [^:\n.!?]{1,40}:\s", IM),
    P("FI", H, "fake insight (what nobody tells you)",
      r"\b(?:what|the (?:part|thing|bit)(?: that)?) (?:nobody|no one|most people|everyone|everybody|few people)\b"
      r"[^.!?\n]{0,20}?\b(?:tells?|talks? about|gets? wrong|miss(?:es)?|skips?|overlooks?|forgets?|realis|realiz)|"
      r"\bmost people (?:skip|miss|overlook|get (?:this|it) wrong|don'?t (?:realis|realiz|know|notice))"),
]

EN_WORDS = {
    "gpt": r"delv(?:e|es|ed|ing)|tapestry|testament|intricate|meticulous(?:ly)?|realm|landscape|"
           r"navigat(?:e|es|ing)|multifaceted|underscor(?:e|es|ed|ing)|showcas(?:e|es|ed|ing)|"
           r"foster(?:s|ed|ing)?|bolster(?:s|ed|ing)?|garner(?:s|ed|ing)?|crucial|robust|"
           r"leverag(?:e|es|ed|ing)|holistic|synerg(?:y|ies|istic)|embark(?:s|ed|ing)?|journey|beacon|"
           r"resonat(?:e|es|ed|ing)|enhanc(?:e|es|ed|ing)|interplay|enduring|comprehensive|paramount|"
           r"myriad|plethora|commendable|nuances?",
    "claude": r"genuinely|actually|truly|really|quietly|deeply|structurally|fundamentally|load-bearing|"
              r"nuanced|substantive|straightforward|meaningful(?:ly)?|notably|importantly|essentially|"
              r"the shape of|(?:that|this|it) lands",
    "transition": r"moreover|furthermore|additionally|that said|that being said|in addition",
}

# ---------------------------------------------------------------- Italian
IT = [
    P("IT-SS", H, "formula di enfasi",
      r"\bè (?:importante|fondamentale|essenziale) (?:sottolineare|notare|ricordare|evidenziare|precisare)\b|"
      r"\bvale la pena (?:di )?(?:notare|ricordare|sottolineare|evidenziare)\b|\bsi può affermare che\b"),
    P("IT-INFL", H, "apertura gonfiata",
      r"\bin un mondo (?:sempre più|in continua)\b|\bnel (?:panorama|contesto|mondo) (?:attuale|odierno|di oggi)\b|"
      r"\bin un'epoca\b|\bnell'era (?:digitale|moderna)\b"),
    P("IT-CB", H, "contrasto binario (non si tratta solo di)",
      r"\bnon si tratta (?:solo|soltanto|semplicemente|tanto) di\b|"
      r"\bnon (?:è|era|sono|erano) (?:solo|soltanto|semplicemente)\b[^.!?\n]{1,80}?[,.;]\s*(?:ma|è|era|sono)\b"),
    P("IT-CB", M, "non solo... ma anche", r"\bnon solo\b[^.!?\n]{1,80}?\bma anche\b"),
    P("IT-STOCK", M, "formula fissa",
      r"\ba 360 gradi\b|\bun(?:a)? ver(?:o|a) e propri(?:o|a)\b|\bvalore aggiunto\b|\bsinergi[ae]\b|"
      r"\bnell'ambito d[ie]\b|\ba tal proposito\b|\bgioca(?:re)? un ruolo (?:chiave|fondamentale|cruciale)\b"),
    P("IT-END", H, "chiusa generica", r"(?:^|[.!?]\s+)(?:in conclusione|in sintesi|in definitiva|per concludere)\b", IM),
    P("IT-TRANS", M, "Inoltre in apertura", r"(?:^|[.!?]\s+)Inoltre\b", re.M),
    P("IT-CALQUE", M, "calco dall'inglese", r"\bimpattare\b|\bimpatta(?:to|no)?\b|\bsupportare\b"),
    P("IT-RESID", H, "residuo da assistente",
      r"\bspero (?:che )?(?:questo|ti|le) (?:sia|possa|aiuti)\b|\bnon esitare a\b|\bfammi sapere se\b"),
    P("CR", H, "rivelazione dopo i due punti",
      r"(?:^|[.!?]\s+)(?:il|la|lo|l')\s?(?:bello|vero vantaggio|vero problema|punto|trucco|segreto|dettaglio|"
      r"parte migliore|cosa migliore|novità)\b[^:\n.!?]{0,30}:\s", IM),
    P("FI", H, "falsa rivelazione",
      r"\b(?:quello|ciò|la cosa) che (?:nessuno|pochi|quasi nessuno) (?:ti |vi |ci )?(?:dice|dicono|racconta|raccontano|sa|sanno)\b|"
      r"\bl'errore che (?:fanno|commettono) (?:quasi )?tutti\b|"
      r"\bla maggior parte (?:delle persone|della gente) (?:sbaglia|ignora|salta|non sa)\b"),
]
IT_WORDS = {
    "it-stock": r"fondamentale|cruciale|essenziale|significativ[oaie]|sicuramente|assolutamente|decisamente|"
                r"innovativ[oaie]|ottimizzare|efficace|panorama|sfid[ae]|percorso|approfondire",
}

# ---------------------------------------------------------------- Spanish
ES = [
    P("ES-SS", H, "fórmula de énfasis",
      r"\bes (?:importante|fundamental|crucial|clave|esencial) (?:destacar|señalar|mencionar|tener en cuenta|subrayar)\b|"
      r"\bcabe (?:destacar|señalar|mencionar|resaltar)\b"),
    P("ES-INFL", H, "apertura inflada",
      r"\ben (?:el mundo actual|un mundo cada vez más|la era digital|un entorno cada vez más)\b|"
      r"\bel futuro (?:es|se presenta|luce) (?:prometedor|brillante)\b"),
    P("ES-CB", H, "contraste binario (no se trata de... sino)",
      r"\bno (?:se trata|es) (?:solo |solamente |simplemente |únicamente )?(?:de )?[^.!?\n]{1,80}?,?\s*sino\b"),
    P("ES-CB", M, "no solo... sino también", r"\bno solo\b[^.!?\n]{1,80}?\bsino (?:también|que)\b"),
    P("ES-STOCK", M, "fórmula fija",
      r"\ben este sentido\b|\bsin lugar a dudas\b|"
      r"\b(?:juega|juegan|jugar|jugando) un (?:rol|papel) (?:clave|fundamental|crucial|importante|esencial)\b"),
    P("ES-END", H, "cierre genérico", r"(?:^|[.!?]\s+)(?:en conclusión|en resumen|en definitiva|para concluir)\b", IM),
    P("ES-CALQUE", M, "calco del inglés", r"\bhacer sentido\b|\baplicar para\b|\ben base a\b"),
    P("ES-RESID", H, "residuo de asistente", r"\bespero que (?:esto )?te (?:sea|ayude)\b|\bno dudes en\b"),
    P("CR", H, "revelación tras dos puntos",
      r"(?:^|[.!?]\s+)(?:lo mejor|la clave|el truco|el secreto|el detalle|lo bueno|lo interesante|el verdadero \w+)"
      r"\b[^:\n.!?]{0,30}:\s", IM),
    P("FI", H, "falsa revelación",
      r"\blo que (?:nadie|pocos|casi nadie) (?:te |os |nos )?(?:cuenta|dice|sabe)n?\b|"
      r"\bel error que (?:comete|cometen) (?:casi )?(?:todo el mundo|todos)\b|"
      r"\bla mayoría (?:de la gente )?(?:se equivoca|ignora|no sabe)\b"),
]
ES_WORDS = {
    "es-stock": r"fomentar|potenciar|transformar|clave|crucial|fundamental|impulsar|optimizar|"
                r"innovador(?:a|es)?|robust[oa]|integral|sinergia|panorama|desaf[ií]os?",
}

STOP = {
    "en": r"\b(?:the|and|is|of|to|that|with|for|this|you)\b",
    "it": r"\b(?:il|che|di|è|per|non|una|della|con|sono|gli)\b",
    "es": r"\b(?:el|que|de|los|las|por|una|para|con|es|del)\b",
}


def detect_lang(text):
    scores = {k: len(re.findall(v, text, I)) for k, v in STOP.items()}
    return max(scores, key=scores.get)


def mask_code(text):
    """Blank out fenced and inline code, keeping line structure."""
    def blank(m):
        return re.sub(r"[^\n]", " ", m.group(0))
    text = re.sub(r"```.*?```", blank, text, flags=re.S)
    return re.sub(r"`[^`\n]+`", blank, text)


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def snippet(text, start, end, pad=30):
    s = text[max(0, start - pad):min(len(text), end + pad)].replace("\n", " ")
    return re.sub(r"\s+", " ", s).strip()


def sentences(text):
    plain = re.sub(r"^\s*(?:#+|[-*•]|\d+\.)\s*", "", text, flags=re.M)
    parts = re.split(r"(?<=[.!?])\s+|\n{2,}", plain)
    return [p.strip() for p in parts if len(p.strip().split()) >= 1 and re.search(r"\w", p)]


def analyse(raw, lang="auto"):
    text = mask_code(raw.lstrip("\ufeff"))  # Windows editors and PowerShell pipes add a BOM
    words = re.findall(r"\b[\w'’-]+\b", text)
    n = max(len(words), 1)
    if lang == "auto":
        lang = detect_lang(text)
    rules = {"en": EN, "it": IT, "es": ES}[lang]
    wordsets = {"en": EN_WORDS, "it": IT_WORDS, "es": ES_WORDS}[lang]
    findings = []

    for code, sev, label, rx in rules:
        for m in rx.finditer(text):
            findings.append({"code": code, "sev": sev, "label": label, "line": line_of(text, m.start()),
                             "text": snippet(text, m.start(), m.end())})

    # Lexical density: flag repeats and clusters
    lexical = {}
    for setname, pattern in wordsets.items():
        hits = Counter(m.group(0).lower() for m in re.finditer(r"\b(?:%s)\b" % pattern, text, I))
        if hits:
            lexical[setname] = dict(hits.most_common())
            for word, count in hits.items():
                if count >= 2:
                    findings.append({"code": "LEX", "sev": M, "label": f"repeated stock word ({setname})",
                                     "line": 0, "text": f"{word} x{count}"})
            total = sum(hits.values())
            if total * 100 / n > 1.5 and total >= 3:
                findings.append({"code": "LEX", "sev": M, "label": f"stock-word density ({setname})",
                                 "line": 0, "text": f"{total} hits, {total * 100 / n:.1f} per 100 words"})

    # Dashes
    em = len(re.findall(r"—", text))
    spaced = len(re.findall(r"\s[–]\s|\s--\s", text))
    dash_total = em + (spaced if lang == "en" else 0)
    per300 = dash_total * 300 / n
    if lang == "it" and em:
        findings.append({"code": "DASH", "sev": H, "label": "em dash in Italian (use comma, parentheses or spaced –)",
                         "line": 0, "text": f"{em} found"})
    elif dash_total and (per300 > 1 or (lang == "en" and dash_total >= 2)):
        findings.append({"code": "DASH", "sev": H if per300 > 1 else M, "label": "dash density",
                         "line": 0, "text": f"{dash_total} dashes, {per300:.1f} per 300 words"})

    # Triads
    triads = re.findall(r"\b[\w'-]+(?: [\w'-]+){0,2}, [\w'-]+(?: [\w'-]+){0,2},? (?:and|or|e|o|y) [\w'-]+", text, I)
    if len(triads) >= 2 and len(triads) * 100 / n > 0.8:
        findings.append({"code": "TRIAD", "sev": M, "label": "rule of three as habit",
                         "line": 0, "text": f"{len(triads)} triads, e.g. '{triads[0][:60]}'"})

    # Formatting residue
    for rx, label in [(r"\*\*[^*\n]+\*\*", "bold markdown"), (r"^#{1,6}\s", "markdown heading"),
                      (r"^\s*[-*•]\s+\*\*[^*]+\*\*:", "bold lead-in bullet")]:
        c = len(re.findall(rx, text, re.M))
        if c:
            findings.append({"code": "FMT", "sev": H, "label": label, "line": 0, "text": f"{c} found"})
    emoji = re.findall(r"[\U0001F300-\U0001FAFF✅✨⭐➡]", text)
    if emoji:
        findings.append({"code": "FMT", "sev": H, "label": "emoji", "line": 0, "text": f"{len(emoji)} found"})
    if re.search(r"[“”]", text) and re.search(r'"', text):
        findings.append({"code": "FMT", "sev": L, "label": "mixed curly and straight quotes", "line": 0, "text": ""})

    # Rhythm
    sents = sentences(text)
    lengths = [len(s.split()) for s in sents]
    rhythm = {}
    if len(lengths) >= 6:
        mean = statistics.mean(lengths)
        cv = statistics.pstdev(lengths) / mean if mean else 0
        rhythm = {"sentences": len(lengths), "mean_words": round(mean, 1), "cv": round(cv, 2)}
        if cv < 0.35:
            findings.append({"code": "RHYTHM", "sev": M, "label": "uniform sentence length",
                             "line": 0, "text": f"CV {cv:.2f} (people usually > 0.45)"})
    run = 0
    for i, ln in enumerate(lengths):
        run = run + 1 if ln <= 4 else 0
        if run == 3:
            findings.append({"code": "FRAG", "sev": H, "label": "staccato fragments",
                             "line": 0, "text": " / ".join(sents[i - 2:i + 1])[:90]})
    firsts = [re.sub(r"\W", "", s.split()[0].lower()) if s.split() else "" for s in sents]
    for i in range(2, len(firsts)):
        if firsts[i] and firsts[i] == firsts[i - 1] == firsts[i - 2] and (i < 3 or firsts[i - 3] != firsts[i]):
            findings.append({"code": "OPEN", "sev": M, "label": "three sentences open the same way",
                             "line": 0, "text": f"'{firsts[i]}'"})

    score = sum(WEIGHT[f["sev"]] for f in findings) * 100 / n
    band = "clean" if score < 2 else "noticeable" if score < 5 else "heavy"
    sev_count = Counter(f["sev"] for f in findings)
    return {"lang": lang, "words": len(words), "tell_index": round(score, 2), "band": band,
            "counts": {k: sev_count.get(k, 0) for k in (H, M, L)}, "rhythm": rhythm,
            "lexical": lexical, "findings": findings}


def report(name, r):
    out = [f"== {name} ({r['lang'].upper()}, {r['words']} words) ==",
           f"tell index {r['tell_index']} per 100 words: {r['band']}  |  "
           f"H {r['counts']['H']}  M {r['counts']['M']}  L {r['counts']['L']}"]
    if r["rhythm"]:
        rh = r["rhythm"]
        out.append(f"rhythm: {rh['sentences']} sentences, mean {rh['mean_words']} words, CV {rh['cv']}")
    if r["lexical"]:
        out.append("stock words: " + "; ".join(", ".join(f"{w} x{c}" for w, c in d.items())
                                              for d in r["lexical"].values()))
    order = {H: 0, M: 1, L: 2}
    for f in sorted(r["findings"], key=lambda f: (order[f["sev"]], f["line"])):
        loc = f"L{f['line']:<4}" if f["line"] else "     "
        out.append(f"  {f['sev']} {loc} {f['label']:<42} {f['text']}")
    if not r["findings"]:
        out.append("  no known patterns found; still read it aloud")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Audit prose for machine-writing patterns.")
    ap.add_argument("files", nargs="+", help="text files, or - for stdin")
    ap.add_argument("--lang", default="auto", choices=["auto", "en", "it", "es"])
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--fail-over", type=float, metavar="N",
                    help="exit 1 if any file's tell index exceeds N (for CI, e.g. --fail-over 3)")
    a = ap.parse_args()
    results = {}
    for f in a.files:
        raw = sys.stdin.read() if f == "-" else open(f, encoding="utf-8").read()
        results[f] = analyse(raw, a.lang)
    if a.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        print("\n\n".join(report(k, v) for k, v in results.items()))
    if a.fail_over is not None and any(r["tell_index"] > a.fail_over for r in results.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()
