"""Parse a WhatsApp chat export (iPhone or Android, any language and date format) into messages.

Message: {"ts": datetime, "sender": str|None (None = system line), "text": str, "files": [names],
          "omitted": bool (media left out of the export), "deleted": bool, "edited": bool, "line": int}
Standard library only."""
import os
import re
import zipfile
from datetime import datetime

IOS = re.compile(r"^[\u200e\u200f]?\[(?P<d>\d{1,4}[./-]\d{1,2}[./-]\d{1,4}),?\s+(?P<t>[^\]]+)\]\s(?P<rest>.*)$")
ANDROID = re.compile(r"^[\u200e\u200f]?(?P<d>\d{1,4}[./-]\d{1,2}[./-]\d{1,4}),?\s+(?P<t>\d{1,2}[:.]\d{2}(?:[:.]\d{2})?"
                     r"(?:[\s\u202f\u00a0]*(?:[AaPp]\.?\s?[Mm]\.?|午前|午後|ص|م|vorm\.|nachm\.))?)\s+[-–]\s(?P<rest>.*)$")
TIME = re.compile(r"(\d{1,2})[:.](\d{2})(?:[:.](\d{2}))?[\s\u202f\u00a0]*([AaPp])?\.?\s?[Mm]?\.?")
ATTACHED_IOS = re.compile(r"<(?:attached|adjunto|anexado|allegato|angehängt|pièce jointe|bijlage)\s*:\s*([^>]+)>", re.I)
ATTACHED_ANDROID = re.compile(r"^(?P<f>[^\n]+?\.\w{2,5})\s+\((?:file attached|datei angehängt|archivo adjunto|fichier joint|"
                              r"arquivo anexado|file allegato|bestand bijgevoegd|plik załączony|файл добавлен|dosya ekli)\)", re.I)
OMITTED = re.compile(r"^\u200e?(?:<Media omitted>|<Medien ausgeschlossen>|<Multimedia omitido>|<Médias omis>|<Mídia oculta>|"
                     r"<Media omessi>|<Media weggelaten>|(?:image|video|audio|sticker|document|GIF|Contact card) omitted|"
                     r"(?:imagen|video|audio|sticker|documento) omitido|(?:Bild|Video|Audio|Sticker|Dokument) weggelassen|"
                     r"(?:image|vidéo|audio|autocollant|document) absente?)$", re.I)
DELETED = re.compile(r"^\u200e?(?:This message was deleted|You deleted this message|Diese Nachricht wurde gelöscht|"
                     r"Du hast diese Nachricht gelöscht|Se eliminó este mensaje|Eliminaste este mensaje|"
                     r"Ce message a été supprimé|Vous avez supprimé ce message|Essa mensagem foi apagada|"
                     r"Você apagou esta mensagem|Questo messaggio è stato eliminato)\.?$", re.I)
EDITED = re.compile(r"\s*\u200e?<(?:This message was edited|Diese Nachricht wurde bearbeitet|Se editó este mensaje|"
                    r"Ce message a été modifié|Essa mensagem foi editada|Questo messaggio è stato modificato)>\s*$", re.I)
SYSTEM_HINTS = ("end-to-end encrypted", "Ende-zu-Ende-verschlüsselt", "cifrados de extremo a extremo", "chiffrés de bout en bout",
                "criptografia de ponta a ponta", "crittografia end-to-end", " created group ", " added ", " left", " removed ",
                " changed the subject", " changed this group", " changed the group", "joined using this group",
                "security code changed", "Missed voice call", "Missed video call", "is a contact", "pinned a message",
                "disappearing messages", "You're now an admin", " changed their phone number")


def read_export(path):
    """Return (chat_text, media_lookup, chat_name, raw_bytes). media_lookup(name) -> bytes or None."""
    name = os.path.splitext(os.path.basename(path.rstrip("/\\")))[0]
    if os.path.isdir(path):
        txts = [f for f in os.listdir(path) if f.lower().endswith(".txt")]
        pick = "_chat.txt" if "_chat.txt" in txts else (sorted(txts, key=lambda f: -os.path.getsize(os.path.join(path, f))) or [None])[0]
        if not pick:
            raise ValueError("no .txt chat file in that folder")
        raw = open(os.path.join(path, pick), "rb").read()

        def media(n, base=path):
            p = os.path.join(base, os.path.basename(n))
            return open(p, "rb").read() if os.path.isfile(p) else None
        return _decode(raw), media, _chat_name(pick, name), raw
    if zipfile.is_zipfile(path):
        z = zipfile.ZipFile(path)
        txts = [i for i in z.infolist() if i.filename.lower().endswith(".txt") and not i.is_dir()]
        if not txts:
            raise ValueError("no .txt chat file inside the zip")
        pick = next((i for i in txts if os.path.basename(i.filename) == "_chat.txt"), max(txts, key=lambda i: i.file_size))
        raw = z.read(pick)
        index = {os.path.basename(i.filename): i for i in z.infolist() if not i.is_dir()}

        def media(n):
            i = index.get(os.path.basename(n))
            return z.read(i) if i else None
        return _decode(raw), media, _chat_name(os.path.basename(pick.filename), name), raw
    raw = open(path, "rb").read()
    folder = os.path.dirname(os.path.abspath(path))

    def media(n):
        p = os.path.join(folder, os.path.basename(n))
        return open(p, "rb").read() if os.path.isfile(p) else None
    return _decode(raw), media, _chat_name(os.path.basename(path), name), raw


def _decode(raw):
    for enc in ("utf-8-sig", "utf-16"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("cp1252", "replace")


def _chat_name(txt_name, fallback):
    for n in (txt_name, fallback):
        m = re.search(r"(?:WhatsApp Chat (?:with|-)|Chat de WhatsApp con|WhatsApp-Chat mit|Discussion WhatsApp avec|"
                      r"Conversa do WhatsApp com|Chat WhatsApp con)\s*(.+?)(?:\.txt)?$", n, re.I)
        if m:
            return m.group(1).strip(" -_")
    return "" if fallback.lower() in ("_chat", "chat") else fallback


def date_order(dates, times=None):
    """'dmy', 'mdy' or 'ymd' from all the date strings, and whether it was a guess. When every day is 12 or less,
    the order that keeps the messages in time order wins; if both do, a 12-hour (AM/PM) clock means MDY."""
    parts = [re.split(r"[./-]", d) for d in dates]
    if any(len(p[0]) == 4 for p in parts):
        return "ymd", False
    if any(int(p[0]) > 12 for p in parts):
        return "dmy", False
    if any(int(p[1]) > 12 for p in parts):
        return "mdy", False
    if not times:
        return "dmy", True
    back = {}
    for o in ("dmy", "mdy"):
        try:
            ts = [_ts(d, t, o) for d, t in zip(dates, times)]
            back[o] = sum(1 for a, b in zip(ts, ts[1:]) if b < a)
        except (ValueError, AttributeError):
            back[o] = len(dates)
    if back["dmy"] != back["mdy"]:
        return min(back, key=back.get), True
    twelve = any(re.search(r"[AaPp]\.?\s?[Mm]|午前|午後", t) for t in times)
    return ("mdy" if twelve else "dmy"), True


def _ts(d, t, order):
    p = [int(x) for x in re.split(r"[./-]", d)]
    y, m, dd = (p[0], p[1], p[2]) if order == "ymd" else (p[2], p[1], p[0]) if order == "dmy" else (p[2], p[0], p[1])
    if y < 100:
        y += 2000
    tm = TIME.search(t.replace("\u202f", " ").replace("\u00a0", " "))
    h, mi, s = int(tm.group(1)), int(tm.group(2)), int(tm.group(3) or 0)
    tl = t.lower()
    pm = tm.group(4) and tm.group(4).lower() == "p" or "午後" in t or "nachm" in tl or t.strip().endswith("م")
    am = tm.group(4) and tm.group(4).lower() == "a" or "午前" in t or "vorm" in tl or t.strip().endswith("ص")
    if pm and h < 12:
        h += 12
    if am and h == 12:
        h = 0
    return datetime(y, m, dd, h, mi, s)


def parse(text, order=None):
    """Return (messages, info). info: format, date_order, guessed, problems."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    heads = []
    for i, line in enumerate(lines):
        m = IOS.match(line) or ANDROID.match(line)
        if m:
            heads.append((i, m, "iPhone" if m.re is IOS else "Android"))
    if not heads:
        return [], {"format": None, "date_order": None, "guessed": False,
                    "problems": ["no WhatsApp message lines found (is this a WhatsApp 'Export chat' file?)"]}
    guessed = False
    if not order:
        order, guessed = date_order([m.group("d") for _, m, _ in heads], [m.group("t") for _, m, _ in heads])
    msgs, problems = [], []
    if heads[0][0] > 0 and any(l.strip() for l in lines[:heads[0][0]]):
        problems.append(f"{heads[0][0]} line(s) before the first message were skipped")
    for k, (i, m, fmt) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        body = "\n".join([m.group("rest")] + lines[i + 1:end]).rstrip("\n")
        try:
            ts = _ts(m.group("d"), m.group("t"), order)
        except (ValueError, AttributeError):
            problems.append(f"line {i + 1}: unreadable date {m.group('d')} {m.group('t')}")
            continue
        sender, text_ = None, body
        sm = re.match(r"^([^:\n]{1,80}?):\s(.*)$", body, re.S)
        if sm:
            cand, rest = sm.group(1).strip("\u200e\u200f "), sm.group(2)
            ios_system = fmt == "iPhone" and rest.startswith("\u200e") and not re.match(r"\u200e?<", rest) \
                and not OMITTED.match(rest.strip()) and not DELETED.match(rest.strip())
            if ios_system:
                text_ = rest  # iPhone system lines repeat the group name as a 'sender'
            elif not any(h in cand for h in SYSTEM_HINTS):
                sender, text_ = cand, rest
        msg = {"ts": ts, "sender": sender, "text": text_.strip("\u200e\u200f").strip(), "files": [], "omitted": False,
               "deleted": False, "edited": False, "line": i + 1}
        if sender:
            t = msg["text"]
            if EDITED.search(t):
                msg["edited"], t = True, EDITED.sub("", t)
            files = [f.strip() for f in ATTACHED_IOS.findall(t)]
            if files:
                t = ATTACHED_IOS.sub("", t).strip("\u200e ").strip()
            else:
                am = ATTACHED_ANDROID.match(t)
                if am:
                    files = [am.group("f").strip("\u200e ")]
                    t = t[am.end():].strip()
            msg["files"] = files
            if t == "null" and fmt == "Android":
                msg["view_once"], t = True, "[view-once media]"  # Android writes view-once photos and videos as "null"
            elif OMITTED.match(t):
                msg["omitted"], t = True, ""
            elif DELETED.match(t):
                msg["deleted"], t = True, ""
            msg["text"] = t
        msgs.append(msg)
    return msgs, {"format": heads[0][2], "date_order": order, "guessed": guessed, "problems": problems}


def media_kind(name):
    ext = os.path.splitext(name)[1].lower()
    if ext in (".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic"):
        return "photo"
    if ext in (".mp4", ".mov", ".3gp", ".m4v"):
        return "video"
    if ext in (".opus", ".ogg", ".m4a", ".mp3", ".aac", ".wav"):
        return "audio"
    if ext == ".vcf":
        return "contact"
    return "file"
