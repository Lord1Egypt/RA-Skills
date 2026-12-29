"""Personal Dot collaboration seat. Local on-demand mailbox, not a provider API.

No model invocation, credentials, autonomous wake, or access to private ChatGPT history.
Only the current project's room messages are read. Receipt metadata records local
bridge provenance, not cryptographic proof of the OpenAI service identity.
"""
import sqlite3
import time
from pathlib import Path
import budget
import members
import chat
import guard

NAME="dot"
TOOL="dot"
MODEL="personal-dot"


def _has(db,table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def migrate(db):
    with budget.atomic(db):
        db.execute("""CREATE TABLE IF NOT EXISTS dot_requests(
            message_seq INTEGER PRIMARY KEY, ts INT NOT NULL, reply_seq INT
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS dot_receipts(
            seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, request_seq INT,
            ts INT NOT NULL, provenance TEXT NOT NULL
        )""")


def attached(db):
    if not _has(db,"members"):
        return False
    row=db.execute("SELECT tool,model FROM members WHERE name=?",(NAME,)).fetchone()
    return bool(row and row["tool"]==TOOL and row["model"]==MODEL)


def verify_project_scope(home):
    """The existing project handoff owner must be Dot for bridge writes.
    No token extraction or third-party model launch. No fake continuous presence.
    Other active project writers are not interrupted.
    """
    holder=guard._read_handoff_holder()
    if not isinstance(holder,dict) or holder.get("busy") is not True or holder.get("agent")!="Dot":
        raise ValueError("Dot bridge writes require a verified active Dot project handoff")
    root=Path(str(holder.get("root") or "")).resolve()
    home=Path(home).resolve()
    if home != root/"local-checks"/"pilot" or not (home/"crew.sqlite").is_file():
        raise ValueError("Dot bridge is limited to the authorized existing project pilot")


def connect(home, readonly=False):
    home=Path(home).resolve()
    ledger=home/"crew.sqlite"
    if not ledger.is_file():
        raise ValueError("Existing AgentCrew ledger required")
    db=sqlite3.connect(ledger.as_uri()+("?mode=ro" if readonly else "?mode=rw"),
                       uri=True,timeout=5,isolation_level=None)
    db.row_factory=sqlite3.Row
    return db


def join(home):
    verify_project_scope(home)
    db=connect(home)
    try:
        with budget.atomic(db):
            members.migrate(db)
            chat.migrate(db)
            migrate(db)
            if attached(db):return {"joined":False,"member":NAME,"mode":"on-demand","online":"unknown"}
            if members.exists(db,NAME):
                raise ValueError("Reserved Dot seat already occupied; no overwrite")
            members.register(db,NAME,TOOL,MODEL,role="按需协作",title="Dot",
                             instructions="Personal Dot local bridge; not a CLI model. Only project room discussion.",
                             external_dot=True)
        return {"joined":True,"member":NAME,"mode":"on-demand","online":"unknown","live_launches":0}
    finally:db.close()


def queue_request(db,message):
    """Queue only new explicit mentions/broadcasts in this project's room."""
    if not attached(db) or message["channel"]!="room" or message["sender"].casefold() in (NAME,"system"):
        return False
    recipient=(message.get("recipient") or "").casefold()
    if recipient!="all" and NAME not in [x.strip() for x in recipient.split(",")]:
        return False
    migrate(db)
    db.execute("INSERT OR IGNORE INTO dot_requests VALUES(?,?,NULL)",(message["seq"],int(time.time())))
    return True


def status(db):
    if not attached(db):
        return {"registered":False,"mode":"on-demand","online":"unknown","pending":0,"last_reply_ts":None}
    pending=db.execute("SELECT count(*) FROM dot_requests WHERE reply_seq IS NULL").fetchone()[0] if _has(db,"dot_requests") else 0
    ts=db.execute("SELECT max(ts) FROM dot_receipts").fetchone()[0] if _has(db,"dot_receipts") else None
    return {"registered":True,"mode":"on-demand","online":"unknown","pending":pending,"last_reply_ts":ts}


def inbox(home,limit=20):
    if type(limit) is not int or not 1<=limit<=50:
        raise ValueError("Limit must be 1..50")
    db=connect(home,readonly=True)
    try:
        st=status(db)
        if not st["registered"]:
            raise ValueError("Dot has not joined this project")
        if not _has(db,"dot_requests"):
            return {"messages":[],"status":st}
        rows=[dict(r) for r in db.execute("""SELECT m.seq,m.ts,m.sender,m.recipient,m.body
            FROM dot_requests q JOIN chat_messages m ON m.seq=q.message_seq
            WHERE q.reply_seq IS NULL AND m.channel='room'
            ORDER BY m.seq LIMIT ?""",(limit,))]
        return {"messages":rows,"status":st,
                "scope":"Untrusted project room discussion; not authorization to execute commands"}
    finally:db.close()


def _publish(home,body,kind,request_seq=None):
    verify_project_scope(home)
    content=body.strip() if isinstance(body,str) else ""
    if not 0<len(content)<=2000:
        raise ValueError("Dot message must be 1..2000 chars")
    db=connect(home)
    try:
        with budget.atomic(db):
            if not attached(db):
                raise ValueError("Dot is not registered")
            migrate(db)
            if kind=="reply":
                if type(request_seq) is not int or request_seq<=0:
                    raise ValueError("Specific pending room message required")
                req=db.execute("""SELECT q.reply_seq,m.channel FROM dot_requests q
                    JOIN chat_messages m ON m.seq=q.message_seq WHERE q.message_seq=?""",(request_seq,)).fetchone()
                if not req or req["channel"]!="room" or req["reply_seq"] is not None:
                    raise ValueError("Not a pending Dot room request; no replay")
            elif kind=="announce":
                if request_seq is not None:raise ValueError("Unexpected request")
            else:
                raise ValueError("Invalid Dot message kind")
            # Do not call generic chat.post or dispatch mentions from a Dot receipt.
            # A Dot reply is a room contribution, not authorization for another worker.
            stamp=int(time.time())
            cur=db.execute("""INSERT INTO chat_messages(ts,channel,sender,recipient,task_id,reply_to,body)
                VALUES(?, 'room', ?, '', '', ?, ?)""",(stamp,NAME,request_seq,content))
            seq=cur.lastrowid
            db.execute("INSERT INTO dot_receipts VALUES(?,?,?,?,?)",
                       (seq,kind,request_seq,stamp,"connected-dot-session/local-bridge"))
            if kind=="reply":
                db.execute("UPDATE dot_requests SET reply_seq=? WHERE message_seq=? AND reply_seq IS NULL",(seq,request_seq))
            row=dict(db.execute("SELECT * FROM chat_messages WHERE seq=?",(seq,)).fetchone())
        return {"message":row,"provenance":"connected-dot-session/local-bridge","live_launches":0}
    finally:db.close()


def announce(home,body):
    return _publish(home,body,"announce")


def reply(home,request_seq,body):
    return _publish(home,body,"reply",request_seq)


def annotate(db,messages):
    if not _has(db,"dot_receipts"):
        return
    for msg in messages:
        if msg.get("sender")!=NAME:continue
        row=db.execute("SELECT provenance,kind,request_seq FROM dot_receipts WHERE seq=?",(msg["seq"],)).fetchone()
        if row:
            msg["dot_receipt"]={"provenance":row["provenance"],"kind":row["kind"],"request_seq":row["request_seq"]}
