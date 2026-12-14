#!/usr/bin/env python3
"""Find personal data inside free text without a language model: names, phone numbers, IBANs, IP addresses,
street addresses, ages, birth dates and ID numbers given after a label. Used by deidentify.py's scrub_text (names
already known from name columns are replaced as well, so a person in the table is always caught).

    python text_pii.py "My name is Ana Ruiz, call me on 0688 872 49 99"     # prints what it finds

Detection is by patterns and cues, so it misses names with no cue (a bare "Emily" in a list) and addresses written
without a number or a label; review free-text columns, and drop or redact any you can't trust. Standard library only.
"""
import re, sys

FIRST = set("""james john robert michael william david richard joseph thomas charles christopher daniel matthew anthony mark donald
steven paul andrew joshua kenneth kevin brian george timothy ronald jason edward jeffrey ryan jacob gary nicholas eric jonathan
stephen larry justin scott brandon benjamin samuel gregory alexander patrick frank raymond jack dennis jerry tyler aaron jose adam
nathan henry zachary douglas peter kyle noah ethan jeremy walter christian keith roger terry austin sean gerald carl harold dylan
arthur lawrence jordan jesse bryan billy bruce gabriel joe logan alan juan albert willie elijah wayne randy vincent mason roy ralph
bobby russell bradley philip eugene mary patricia jennifer linda elizabeth barbara susan jessica sarah karen lisa nancy betty
sandra margaret ashley kimberly emily donna michelle carol amanda melissa deborah stephanie dorothy rebecca sharon laura cynthia
amy kathleen angela shirley brenda emma anna pamela nicole samantha katherine christine helen debra rachel carolyn janet maria
catherine heather diane olivia julie joyce victoria ruth virginia lauren kelly christina joan evelyn judith andrea hannah megan
cheryl jacqueline martha madison teresa gloria sara janice ann kathryn abigail sophia frances jean alice judy isabella julia grace
amber denise danielle marilyn beverly charlotte natalie theresa diana brittany doris kayla alexis lori marie priya raj wei li
mohammed fatima aisha omar yusuf ahmed ali hassan chen ming jin sofia lucia carlos luis ana jorge miguel diego elena ivan olga
oliver harry george amelia isla ava mia freya poppy liam lucy chloe ella sienna ruby""".split())
LAST = set("""smith johnson williams brown jones garcia miller davis rodriguez martinez hernandez lopez gonzalez wilson anderson thomas
taylor moore jackson martin lee perez thompson white harris sanchez clark ramirez lewis robinson walker young allen king wright scott
torres nguyen hill flores green adams nelson baker hall rivera campbell mitchell carter roberts gomez phillips evans turner diaz
parker cruz edwards collins reyes stewart morris morales murphy cook rogers gutierrez ortiz morgan cooper peterson bailey reed kelly
howard ramos kim cox ward richardson watson brooks chavez wood james bennett gray mendoza ruiz hughes price alvarez castillo sanders
patel myers long ross foster jimenez powell jenkins perry russell sullivan bell coleman butler henderson barnes gonzales fisher
vasquez simmons romero jordan patterson alexander hamilton graham reynolds griffin wallace moreno west cole hayes bryant herrera
gibson ellis tran medina aguilar stevens murray ford castro marshall owens harrison fernandez mcdonald woods washington kennedy
wells vargas henry chen freeman webb tucker guzman burns crawford olson simpson porter hunter gordon mendez silva shaw snyder mason
dixon munoz hunt hicks holmes palmer wagner black robertson boyd rose stone salazar fox warren mills meyer rice schmidt garza daniels
ferguson nichols stephens soto weaver ryan gardner payne grant dunn kelley spencer hawkins arnold pierce hansen peters santos hart
bradley knight elliott cunningham duncan armstrong hudson carroll lane riley andrews alvarado ray delgado berry perkins hoffman
singh khan ali ahmed shah wang li zhang liu yang huang zhao wu zhou xu sun ma zhu hu guo lin he gao luo okafor adeyemi""".split())

U = r"A-ZÀ-ÖØ-ÞĀ-ſ"  # capital letters, including accented Latin
L = r"a-zß-öø-ÿĀ-ſ"
CAP = rf"[{U}][{L}'’]+(?:-[{U}][{L}'’]+)?"  # Anne-Marie, O'Brien, Šušulić
NAME = rf"{CAP}(?:[ \t]+(?:[{U}]\.|{CAP}|(?:de|da|van|von|der|del|di|le|la|du|bin|al)[ \t]+{CAP})){{0,3}}"  # one line only
STOP = set("""i im i'm the a an this that we you he she they it my our your their hi hello dear sir madam team customer client support
monday tuesday wednesday thursday friday saturday sunday january february march april may june july august september october november
december mr mrs ms dr bank thanks thank regards please sorry not just here there yes no ok okay good fine new old personal info
contact details account billing shipping home work office mobile desk phone email website address subject date time note notes summary
re fw fwd""".split())
CUE_NAME = re.compile(rf"(?:(?<![\w])(?:Mr|Mrs|Ms|Miss|Mx|Dr|Prof|Sir|Dame|Madam|Herr|Frau|Mme|Mlle|Sra?|Sig\.?ra?)\.?\s+|"
                      rf"\b(?:[Mm]y name is|[Nn]ame:|[Nn]amed|[Cc]alled|I'm|I am|[Tt]his is|[Ss]igned|[Ss]poke (?:to|with)|[Dd]ear|[Hh]i|[Hh]ello|"
                      rf"[Rr]egards,|[Cc]ontact(?: person)?:?|[Cc]ustomer:?|[Cc]lient:?|[Pp]atient:?|[Aa]pplicant:?|[Mm]y (?:wife|husband|son|daughter|"
                      rf"mother|father|brother|sister|partner|grand(?:mother|father)|friend|colleague|manager|lawyer|advisor) (?:is |was )?)\s*)({NAME})")
LIST_NAME = re.compile(rf"(?<![\w])({NAME})")
VERB_NAME = re.compile(rf"\b(?:said|asked|told|replied|wrote|emailed|phoned|directed by|starring|founded by|assistant to|follow(?:ed)? up with|"
                       rf"speak (?:to|with)|talk(?:ed)? to|met with|married|maiden name is|signed by|on behalf of|care of|c/o|attention:?|attn:?|"
                       rf"cc:?|to:|from:)\s+({NAME})")
SENT_NAME = re.compile(rf"(?:^|(?<=[.!?\n]\s)|(?<=[.!?]\s\s)|(?<=\n))({CAP}(?:[ \t]+(?:[{U}]\.|{CAP})){{1,3}})(?:'s)?[ \t]+(?:is|was|has|had|"
                       rf"spent|listed|lives|lived|says|said|called|wrote|works|worked|joined|left|went|told|asked|gave|got|paid|owes|opened|"
                       rf"closed|signed|agreed|refused|complained|reported|requested|wants|needs|will|would|can|could)\b")
ASK_NAME = re.compile(rf"(?i:your name\??|full name\??|name on the (?:account|card)(?: is)?:?|it'?s under|put it under|change it to)\s+({NAME})")
LABEL_NAME = re.compile(rf"(?m)^[^\w\n]{{0,4}}({CAP}(?:[ \t]+(?:[{U}]\.|{CAP})){{0,3}})[ \t]*:\s")  # chat or script speaker labels
ORGISH = re.compile(r"(?i)\b(?:inc|ltd|llc|plc|gmbh|corp|co|company|bank|group|university|college|school|hospital|street|road|avenue|"
                    r"city|county|state|republic|kingdom|united|new|north|south|east|west|saint|st|san|santa|los|las|el|la|le|weekly|daily|"
                    r"times|news|journal|records|music|band|club|hotel|airport|station|park|lake|river|mount|island|islands|zealand|"
                    r"america|europe|asia|africa|google|apple|microsoft|amazon|facebook|twitter)\b")
IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]){11,30}\b")
IPV4 = re.compile(r"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])")
IPV6 = re.compile(r"(?<![\w:])(?:[0-9a-fA-F]{1,4}:){2,7}[0-9a-fA-F]{1,4}(?![\w:])")
PHONE = re.compile(r"(?<![\w.+])(?:\+\d{1,3}[ .-]?)?(?:\(0\)[ .-]?)?\(?\d{2,5}\)?(?:[ .-]?\d{2,5}){1,4}(?![\w])")
PHONE_CUE = re.compile(r"(?i)\b(?:phone|mobile|mob|cell|tel|telephone|fax|desk|whatsapp|call(?:ed)? (?:me )?(?:on|at)|text (?:me )?(?:on|at)|"
                       r"reach (?:me )?(?:on|at)|answering at|messages to|number is)\b[:.]?\s*$")
AGE = re.compile(r"(?i)\b(\d{1,3})(?=[ -](?:years?|yrs?)[ -]old\b|\s?y/?o\b)|\b(?:turned|aged|age:?) (\d{1,3})\b")
DATE = r"(?:\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|\d{4}-\d{2}-\d{2}|\d{1,2}(?:st|nd|rd|th)? [A-Z][a-z]+,? \d{4}|[A-Z][a-z]+ \d{1,2}(?:st|nd|rd|th)?,? \d{4})"
DOB = re.compile(rf"(?i)\b(?:born(?: on)?|d\.?o\.?b\.?:?|date of birth:?|birthday(?: is)?:?)\s*({DATE})")
ID_CUE = re.compile(r"(?i:\b(?:driver'?s? licen[cs]e|licen[cs]e|passport|national (?:id|insurance)|ni|nhs|ssn|social security|tax (?:id|number|code)|"
                    r"account|policy|member(?:ship)?|customer|client|patient|employee|student|reference|ref|card|iban|routing|sort code|"
                    r"vat|id)(?: (?:no\.?|num(?:ber)?|#|id|code))?(?: is|:)?)\s*([A-Z0-9](?:[A-Z0-9]|[ -](?=[A-Z0-9])){3,24}[A-Z0-9])\b")
STREET = (r"(?:street|st|road|rd|avenue|ave|lane|ln|drive|dr|court|ct|boulevard|blvd|way|place|pl|close|crescent|terrace|square|sq|"
          r"highway|hwy|parkway|pkwy|row|walk|strasse|straße|str|weg|gasse|platz|allee|ring|rue|avenue|chemin|via|viale|piazza|calle|"
          r"avenida|rua|praça|laan|straat|plein|gracht|vej|gata|gatan|katu|tie|ulica|ul|utca|odos)")
ADDR = re.compile(rf"(?i)(?<![\w])(?:\d{{1,5}}[A-Za-z]?,? (?:[{U}{L}'’.-]+ ){{0,4}}{STREET}\b\.?|(?:{STREET})\.? (?:de |del |des |di |da |do )?"
                  rf"(?:[{U}{L}'’.-]+ ?){{1,4}},? ?\d{{1,5}}[A-Za-z]?)(?:,? (?:apt|apartment|suite|ste|unit|flat|floor|fl)\.? ?#?\w+)?")
ADDR_BLOCK = re.compile(r"(?mi)^[^\w\n]{0,4}(\d{1,6}[A-Za-z]?[ ,][^\n]{2,60}\n[^\w\n]{0,4}(?:apt|apartment|suite|ste|unit|flat|floor|fl|"
                        r"room|rm|po box|p\.o\. box|building|bldg)\.?[^\n]{0,20}(?:\n[^\w\n]{0,4}[^\n.!?]{1,40}){0,3})")
ADDR_CUE = re.compile(r"(?i)\b(?:(?:billing |postal |home |shipping |mailing |delivery )?address(?:es)?(?: is| with)?:?|here they are:|live[sd]? (?:at|on)|"
                      r"living at|located at|sent to|send (?:it |a new one |them )?to|ship (?:it )?to|deliver(?:ed)? to|moved to|meet(?: me| you)? at|"
                      r"office is at|(?:taxi|return|drive|come|go) to|drops? (?:you|me) off at|it is)\s+(?=\d)")
ZIP_CUE = re.compile(r"(?i)\b(?:zip(?: code)?|post ?code|postal code|plz|cap|code postal)(?: is)?:?\s*([A-Z0-9]{2,5}(?:[ -][A-Z0-9]{2,4})?)\b")


def iban_ok(v):
    v = v.replace(" ", "").upper()
    return 15 <= len(v) <= 34 and int("".join(str(int(c, 36)) for c in v[4:] + v[:4])) % 97 == 1


_ENGINE = {}
PRESIDIO_MAP = {"PERSON": "PERSON", "PHONE_NUMBER": "PHONE", "IBAN_CODE": "IBAN", "IP_ADDRESS": "IP", "AGE": "AGE", "US_DRIVER_LICENSE": "ID",
                "US_PASSPORT": "ID", "US_BANK_NUMBER": "ID", "US_ITIN": "ID", "UK_NHS": "ID", "UK_NINO": "ID", "MEDICAL_LICENSE": "ID",
                "DATE_TIME": "DOB", "LOCATION": "PLACE"}


def presidio_spans(text, cfg):
    """Optional second detector: Microsoft Presidio's analyzer, if installed. cfg: true or {"model", "threshold", "entities"}."""
    cfg = cfg if isinstance(cfg, dict) else {}
    if "engine" not in _ENGINE:
        try:
            from presidio_analyzer import AnalyzerEngine
            from presidio_analyzer.nlp_engine import NlpEngineProvider
            nlp = NlpEngineProvider(nlp_configuration={"nlp_engine_name": "spacy", "models": [
                {"lang_code": "en", "model_name": cfg.get("model", "en_core_web_lg")}]}).create_engine()
            _ENGINE["engine"] = AnalyzerEngine(nlp_engine=nlp)
        except Exception as e:  # not installed or model missing: say so once, carry on without it
            print(f"note: Presidio not used ({type(e).__name__}: {str(e)[:80]})", file=sys.stderr); _ENGINE["engine"] = None
    eng = _ENGINE["engine"]
    if eng is None:
        return []
    want = cfg.get("entities") or [k for k in PRESIDIO_MAP if k != "LOCATION"]
    out = []
    for r in eng.analyze(text, language="en", score_threshold=cfg.get("threshold", 0.5), entities=want):
        k = PRESIDIO_MAP.get(r.entity_type, "ID")
        v = text[r.start:r.end]
        if k == "DOB" and not re.search(r"\d{4}|\d{1,2}[/.-]\d{1,2}", v):
            continue  # "Friday morning" is not personal data; full dates and years are
        if k == "AGE" and not re.fullmatch(r"\d{1,3}", v.strip()):
            m = re.search(r"\d{1,3}", v)
            if not m:
                continue
            out.append((r.start + m.start(), r.start + m.end(), "AGE")); continue
        out.append((r.start, r.end, k))
    return out


def find(text, presidio=None):
    """Spans [(start, end, type)] of personal data, longest first where they overlap."""
    out = presidio_spans(text, presidio) if presidio else []
    for m in CUE_NAME.finditer(text):
        words = m.group(1).split()
        while words and words[-1].lower().strip(".") in STOP:
            words.pop()
        if words and words[0].lower() not in STOP:
            out.append((m.start(1), m.start(1) + len(" ".join(words)) if len(words) < len(m.group(1).split()) else m.end(1), "PERSON"))
    for rx in (VERB_NAME, LABEL_NAME, SENT_NAME, ASK_NAME):
        for m in rx.finditer(text):
            ws = m.group(1).split()
            if rx is LABEL_NAME and len(ws) == 1 and ws[0].lower() not in FIRST:
                continue  # "Phone:", "Address:" are field labels, not speakers
            if ws[0].lower() not in STOP and not ORGISH.search(m.group(1)):
                out.append((m.start(1), m.end(1), "PERSON"))
    for m in LIST_NAME.finditer(text):  # a capitalised run that contains a known first or last name
        ws = [w.lower().strip(".") for w in m.group(1).split()]
        if len(ws) >= 2 and (ws[0] in FIRST or ws[-1] in LAST) and ws[0] not in STOP:
            out.append((m.start(1), m.end(1), "PERSON"))
    for m in IBAN.finditer(text):
        if iban_ok(m.group(0)):
            out.append((m.start(), m.end(), "IBAN"))
    for rx in (IPV4, IPV6):
        out += [(m.start(), m.end(), "IP") for m in rx.finditer(text)]
    for m in PHONE.finditer(text):
        dg = re.sub(r"\D", "", m.group(0))
        cue = PHONE_CUE.search(text[max(0, m.start() - 30):m.start()])
        if (9 <= len(dg) <= 15 and (m.group(0).startswith(("+", "0", "(")) or cue)) or (cue and 7 <= len(dg) <= 15):
            if not re.fullmatch(r"\d{4}-\d\d-\d\d|\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}", m.group(0).strip()):
                out.append((m.start(), m.end(), "PHONE"))
    for m in ADDR_CUE.finditer(text):  # everything after "address:" up to the end of the line or sentence
        end = re.search(r"\n\s*\n|[.!?](?:\s|$)|$", text[m.end():]).start() + m.end()
        out.append((m.end(), end, "ADDRESS"))
    out += [(m.start(), m.end(), "ADDRESS") for m in ADDR.finditer(text)]
    for m in ADDR_BLOCK.finditer(text):
        out.append((m.start(1), m.end(1), "ADDRESS"))
        prev = text[:m.start()].rstrip("\n").rsplit("\n", 1)[-1]  # a name line just above the block
        pm = re.fullmatch(rf"[^\w\n]{{0,4}}({CAP}(?:\s+(?:[{U}]\.|{CAP})){{1,3}})\s*", prev)
        if pm:
            st = m.start() - len(text[:m.start()]) + len(text[:m.start()].rstrip("\n")) - len(prev) + pm.start(1)
            out.append((st, st + len(pm.group(1)), "PERSON"))
    for m in AGE.finditer(text):
        g = 1 if m.group(1) else 2
        if 0 < int(m.group(g)) < 120:
            out.append((m.start(g), m.end(g), "AGE"))
    out += [(m.start(1), m.end(1), "DOB") for m in DOB.finditer(text)]
    for m in ID_CUE.finditer(text):
        v = m.group(1)
        if sum(c.isdigit() for c in v) >= 4:
            out.append((m.start(1), m.end(1), "ID"))
    out += [(m.start(1), m.end(1), "POSTCODE") for m in ZIP_CUE.finditer(text) if any(c.isdigit() for c in m.group(1))]
    out.sort(key=lambda s: (s[0], -(s[1] - s[0])))
    keep, end = [], -1
    for s in out:
        if s[0] >= end and s[1] > s[0]:
            keep.append(s); end = s[1]
    return keep


def replace(text, fk, presidio=None):
    """Replace what find() returns using deidentify.py's Faker, so the same value gets the same fake everywhere."""
    for a, b, k in reversed(find(text, presidio)):
        v = text[a:b]
        if k == "PERSON":
            new = fk.name("fake_full_name", v)
        elif k == "AGE":
            new = f"{int(v) // 10 * 10}-{int(v) // 10 * 10 + 9}"
        elif k == "IP" and ":" in v:
            new = "fd00::" + fk.h("ip6", v, 4)
        else:
            new = {"PHONE": lambda: fk.apply("fake_phone", v, "phone"), "IBAN": lambda: fk.apply("fake_iban", v, "iban"),
                   "IP": lambda: fk.apply("fake_ip", v, "ip"), "ADDRESS": lambda: fk.apply("fake_address", v, "addr"),
                   "DOB": lambda: "[DATE]", "POSTCODE": lambda: "[POSTCODE]", "PLACE": lambda: "[PLACE]", "ID": lambda: fk.shape("text_id", v)}[k]()
        text = text[:a] + new + text[b:]
    return text


if __name__ == "__main__":
    t = " ".join(sys.argv[1:]) or sys.stdin.read()
    for a, b, k in find(t):
        print(f"{k:8} {t[a:b]!r}")
