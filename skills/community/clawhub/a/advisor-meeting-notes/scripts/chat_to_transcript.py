#!/usr/bin/env python3
"""Convert a chat, transcript or speech-to-text export into "Speaker: text" lines that scan_transcript.py reads.

    python chat_to_transcript.py export.json [--out call.txt] [--assistant-name "Assistant"] [--user-name "Customer"]
                                 [--speakers "spk_0=Leah Grant,spk_1=Sam Doyle"]

Accepts:
- JSON, JSON Lines or CSV/TSV message lists from chatbots and chat platforms (OpenAI-style messages with content
  parts, Intercom conversation_parts, Zendesk comments with a users list, Slack exports, any list of messages
  found inside the JSON), and speech-to-text output: WhisperX (speaker per word, so a segment that changes
  speaker is split), Whisper / OpenAI diarized_json segments, AWS Transcribe audio_segments, AssemblyAI or Deepgram
  utterances, Deepgram paragraphs, Rev.ai monologues and Speechmatics word results. Consecutive segments from the
  same speaker become one turn. Message fields: role / speaker / speaker_label / author / sender / from / user / name / participant;
  content / text / transcript / message / body / plain_body / utterance; optional timestamp / created_at / start.
  HTML in message bodies is reduced to text.
- Word .docx transcripts (Teams / Stream downloads) and text transcripts in other layouts: Otter or Teams style
  ("Name  0:03" on its own line, then the words), WhatsApp exports, Markdown (**Name:** text), SRT or VTT
  captions, "[Name] text" and "Name - text" lines.
Roles "assistant", "bot", "agent", "ai" map to --assistant-name; "user", "human", "customer", "end-user" to
--user-name; real names are kept. --speakers renames machine labels (SPEAKER_00, spk_0, A) or the mapped roles.
System and tool messages are skipped unless --keep-system is given. Standard library only.
"""
import argparse, csv, html, json, os, re, sys, zipfile
from datetime import datetime, timezone

ROLE_KEYS = ("role", "speaker", "speaker_label", "author", "sender", "from", "user_profile", "user", "name", "participant", "author_id", "type")
TEXT_KEYS = ("content", "text", "transcript", "message", "body", "plain_body", "html_body", "utterance", "value")
TIME_KEYS = ("timestamp", "time", "created_at", "ts", "date", "start_time", "start")
BOT = {"assistant", "bot", "agent", "ai", "chatbot", "virtual_agent", "model"}
USER = {"user", "human", "customer", "client", "visitor", "member", "end-user", "end_user", "contact", "lead"}
SKIP = {"system", "tool", "function", "developer"}
CLOCK = r"\(?(\d{1,2}:\d{2}(?::\d{2})?)\)?"


def clean(s):
    s = re.sub(r"(?i)<br\s*/?>|</p>|</div>", " ", s)
    s = re.sub(r"<[^>]+>", "", s) if re.search(r"</?[a-z][^>]*>", s) else s
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def text_of(v):
    if isinstance(v, str):
        return v
    if isinstance(v, list):  # content parts, e.g. [{"type": "text", "text": "..."}]
        return " ".join(text_of(x) for x in v)
    if isinstance(v, dict):
        for k in TEXT_KEYS:
            if k in v:
                return text_of(v[k])
    return ""


def pick(d, keys):
    for k in keys:
        if k in d and d[k] not in (None, ""):
            return k, d[k]
    return None, None


def is_msg(x):
    return isinstance(x, dict) and any(k.lower() in TEXT_KEYS for k in x)


def find_messages(data, depth=0):
    """The longest list of message-like objects anywhere in the JSON (plus Intercom's opening message)."""
    if isinstance(data, list) and data and sum(is_msg(x) for x in data) >= max(1, len(data) // 2):
        return data
    best = []
    if isinstance(data, dict) and depth < 5:
        for k, v in data.items():
            if k in ("users", "participants", "members", "transcripts"):
                continue
            found = find_messages(v, depth + 1)
            if len(found) > len(best):
                best = found
        if best and isinstance(data.get("source"), dict) and is_msg(data["source"]):
            best = [data["source"]] + best
    elif isinstance(data, list) and depth < 5:
        for v in data:
            found = find_messages(v, depth + 1)
            best = found if len(found) > len(best) else best
    return best


def people(data):
    """id -> (name, role) from a users/participants list, e.g. Zendesk."""
    out = {}
    if isinstance(data, dict):
        for k in ("users", "participants", "members"):
            for u in data.get(k) or []:
                if isinstance(u, dict) and "id" in u:
                    out[str(u["id"])] = (u.get("name") or u.get("real_name") or "", str(u.get("role") or ""))
    return out


def clock(k, v):
    if isinstance(v, (int, float)) or re.fullmatch(r"\d+(?:\.\d+)?", str(v)):
        n = float(v)
        if n > 1e11:
            n /= 1000  # epoch milliseconds
        if n > 1e9:
            return datetime.fromtimestamp(n, timezone.utc).strftime("%H:%M:%S")
        if k == "start" and isinstance(v, int) and n >= 1000:
            n /= 1000  # milliseconds from the start (AssemblyAI)
        n = int(n)
        return f"{n // 3600:02d}:{n % 3600 // 60:02d}:{n % 60:02d}"
    m = re.search(r"(\d{1,2}:\d{2}(?::\d{2})?)", str(v))
    return m.group(1) if m else ""


def from_messages(msgs, who_ids, a):
    rows = []
    for m in msgs:
        if not isinstance(m, dict):
            continue
        d = {k.lower(): v for k, v in m.items()}
        k, role = pick(d, ROLE_KEYS)
        if isinstance(role, dict):  # {"author": {"type": "admin", "name": "Leah"}}, {"user_profile": {"real_name": ...}}
            role = role.get("name") or role.get("real_name") or role.get("display_name") or role.get("role") or role.get("type")
        role = str(role if role is not None else "Unknown")
        if k == "author_id" and role in who_ids:
            name, r = who_ids[role]; role = name or r or role
        _, txt = pick(d, TEXT_KEYS)
        txt = clean(text_of(txt or ""))
        r = role.strip().lower()
        if not txt or (r in SKIP and not a.keep_system):
            continue
        who = a.assistant_name if r in BOT else a.user_name if r in USER else role.strip()
        tk, tv = pick(d, TIME_KEYS)
        rows.append((clock(tk, tv) if tv is not None else "", who, txt))
    return rows


def from_text(lines):
    """Text transcripts in layouts the scanner doesn't read directly."""
    rows, t, pending = [], "", None
    for raw in lines:
        ln = raw.strip().replace("</v>", "")
        if not ln or ln == "WEBVTT" or ln.isdigit() or ln.startswith(("NOTE", "STYLE")) or re.match(r"^#{1,6} ", ln):
            continue
        if "-->" in ln:
            m = re.search(r"(\d{1,2}:\d{2}(?::\d{2})?)", ln); t = m.group(1) if m else t; continue
        m = re.match(r"^\[?(\d{1,2}[/.]\d{1,2}[/.]\d{2,4}),? (\d{1,2}:\d{2}(?::\d{2})?)(?:\s?[AaPp][Mm])?\]?(?:\s+-)?\s+(.*)$", ln)  # WhatsApp
        if m:
            t, ln = m.group(2), m.group(3)
        m = re.match(r"^\[?(\d{1,2}:\d{2}(?::\d{2})?)\]?\s+(.*)$", ln)
        if m:
            t, ln = m.group(1), m.group(2)
        ln = re.sub(r"^(?:[-–>]\s+)", "", ln)
        m = re.match(r"^([A-Z][\w.'\- ]{0,40}?)\s{2,}" + CLOCK + r"$", ln) or re.match(r"^([A-Z][\w.'\- ]{0,40}?)\s+" + CLOCK + r"$", ln)
        if m and len(ln) < 60:  # "Leah Grant  0:03": speaker header, words follow
            pending, t = m.group(1).strip(), m.group(2); continue
        m = (re.match(r"^<v ([^>]+)>(.*)$", ln) or re.match(r"^\*\*([^*]{1,40}?):?\*\*:?\s*(.+)$", ln) or re.match(r"^\[([A-Z][^\]]{0,40})\]\s+(.+)$", ln)
             or re.match(r"^([A-Za-z][\w.'\- ]{0,40}?)\s*:\s+(.+)$", ln) or re.match(r"^([A-Z][\w.' ]{0,40}?)\s+[-–—]\s+(.+)$", ln))
        if m and not pending:
            rows.append((t, m.group(1).strip(), m.group(2).strip()))
        elif pending:
            rows.append((t, pending, ln)); pending = None
        elif rows:
            rows[-1] = (rows[-1][0], rows[-1][1], rows[-1][2] + " " + ln)
        else:
            rows.append((t, "Unknown", ln))
    return rows


def docx_lines(path):
    xml = zipfile.ZipFile(path).read("word/document.xml").decode("utf-8")
    out = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S):
        txt = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p.replace("<w:tab/>", "<w:t>  </w:t>")))
        out.append(html.unescape(txt))
    return out


def hms(sec):
    try:
        n = int(float(sec))
    except (TypeError, ValueError):
        return ""
    return f"{n // 3600:02d}:{n % 3600 // 60:02d}:{n % 60:02d}"


def joinw(words):
    out = ""
    for w in words:
        w = str(w).strip()
        out += w if (not out or re.match(r"^[.,!?;:%)'’]", w)) else " " + w
    return out


def merge(chunks):
    """[(t, speaker, text)] -> consecutive chunks from the same speaker joined into one turn."""
    rows = []
    for t, who, txt in chunks:
        txt = re.sub(r"\s+", " ", txt).strip()
        if not txt:
            continue
        if rows and rows[-1][1] == who:
            rows[-1] = (rows[-1][0], who, rows[-1][2] + " " + txt)
        else:
            rows.append((t, who, txt))
    return rows


def from_stt(data):
    """Speech-to-text JSON with timed segments or words: WhisperX / Whisper / OpenAI diarized_json (segments), Rev.ai
    (monologues), Deepgram (paragraphs), Speechmatics (word results). None if it isn't one of these."""
    if not isinstance(data, dict):
        return None
    segs = data.get("segments")
    if isinstance(segs, list) and segs and isinstance(segs[0], dict) and "start" in segs[0] and "text" in segs[0]:
        chunks, prev = [], None
        for sg in segs:
            words = [w for w in sg.get("words") or [] if isinstance(w, dict) and "word" in w]
            if words and any("speaker" in w for w in words):  # WhisperX: speakers per word; a segment can change speaker
                cur, buf, t0 = None, [], sg.get("start")
                for w in words:
                    sp = w.get("speaker") or cur or sg.get("speaker") or prev
                    if buf and sp != cur:
                        chunks.append((hms(t0), cur, joinw(buf))); buf, t0 = [], w.get("start", t0)
                    cur = sp; buf.append(w["word"])
                if buf:
                    chunks.append((hms(t0), cur, joinw(buf)))
                prev = cur
            else:
                sp = sg.get("speaker") or prev
                chunks.append((hms(sg.get("start")), sp, sg["text"])); prev = sp
        if not any(c[1] for c in chunks):
            sys.exit("This transcript has no speaker labels (run diarization, e.g. WhisperX with --diarize, or OpenAI diarized_json).")
        return merge([(t, str(w) if w is not None else "Unknown", x) for t, w, x in chunks])
    if isinstance(data.get("monologues"), list):  # Rev.ai
        return merge([(hms((m.get("elements") or [{}])[0].get("ts")), m.get("speaker_name") or f"Speaker {m.get('speaker')}",
                       "".join(e.get("value", "") for e in m.get("elements") or [])) for m in data["monologues"]])
    res = data.get("results")
    if isinstance(res, dict):  # Deepgram paragraphs (when utterances weren't requested)
        try:
            paras = res["channels"][0]["alternatives"][0]["paragraphs"]["paragraphs"]
            return merge([(hms(p.get("start")), f"Speaker {p.get('speaker')}", " ".join(x["text"] for x in p.get("sentences", []))) for p in paras])
        except (KeyError, IndexError, TypeError):
            return None
    if isinstance(res, list) and res and isinstance(res[0], dict) and "alternatives" in res[0] and "type" in res[0]:  # Speechmatics
        chunks, cur, buf, t0 = [], None, [], None
        for r in res:
            alt = (r.get("alternatives") or [{}])[0]
            sp = alt.get("speaker") or cur
            if buf and sp != cur and r.get("type") == "word":
                chunks.append((hms(t0), cur, joinw(buf))); buf = []
            if not buf:
                t0 = r.get("start_time")
            cur = sp; buf.append(alt.get("content", ""))
        if buf:
            chunks.append((hms(t0), cur, joinw(buf)))
        return merge(chunks)
    return None


def load(path, a):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docx":
        return from_text(docx_lines(path))
    raw = open(path, "rb").read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
    if ext in (".csv", ".tsv"):
        first = text.splitlines()[0] if text else ""
        delim = max(",;\t|", key=first.count)
        return from_messages(list(csv.DictReader(text.splitlines(), delimiter=delim)), {}, a)
    if ext in (".json", ".jsonl", ".ndjson") or text.lstrip()[:1] in "[{":
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            data = [json.loads(l) for l in text.splitlines() if l.strip()]
        stt = from_stt(data)
        if stt is not None:
            return stt
        msgs = find_messages(data)
        if not msgs:
            sys.exit("Couldn't find a list of messages in the JSON.")
        return from_messages(msgs, people(data), a)
    return from_text(text.splitlines())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export"); ap.add_argument("--out")
    ap.add_argument("--assistant-name", default="Assistant"); ap.add_argument("--user-name", default="Customer")
    ap.add_argument("--speakers", help='rename speakers: "SPEAKER_00=Leah Grant,SPEAKER_01=Sam Doyle"')
    ap.add_argument("--keep-system", action="store_true")
    a = ap.parse_args()
    ren = dict(x.split("=", 1) for x in a.speakers.split(",")) if a.speakers else {}
    ren = {k.strip(): v.strip() for k, v in ren.items()}
    rows = load(a.export, a)
    head = next((i for i, r in enumerate(rows) if r[1] != "Unknown"), 0)
    if head and len(rows) > head + 1:  # title, date and duration lines above the first speaker
        print(f"skipped {head} header line(s) before the first speaker: {rows[0][2][:60]!r}", file=sys.stderr); rows = rows[head:]
    lines = []
    for t, who, txt in rows:
        who = ren.get(who, who)
        who = re.sub(r"[:\n]", " ", who).strip()[:40] or "Unknown"
        lines.append(f"{'[' + t + '] ' if t else ''}{who[0].upper() + who[1:]}: {txt}")
    if not lines:
        sys.exit("No messages found.")
    out = "\n".join(lines) + "\n"
    names = sorted({l.split("] ", 1)[-1].split(":", 1)[0] for l in lines})
    if a.out:
        open(a.out, "w", encoding="utf-8").write(out)
        print(f"{len(lines)} turns written to {a.out}; speakers: {', '.join(names)}. Pass the staff member's name to scan_transcript.py with --staff.")
    else:
        sys.stdout.write(out)


if __name__ == "__main__":
    main()
