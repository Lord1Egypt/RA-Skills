"""Local room-only memory and one-turn transports. No project jobs, model calls or billing here."""
from dataclasses import dataclass
import json
import uuid
import tempfile
from pathlib import Path
from contextlib import contextmanager
from budget import atomic

MAX_HISTORY_BYTES = 160_000
MAX_HISTORY_ROWS = 1500
CAPABILITIES = {
    "api-chat": "仅本条原文；手动授权，不共享前文",
    "workbuddy": "原生独立文本＋记录附件（待真机验收）",
    "codebuddy": "原生独立文本＋记录附件（待真机验收）",
    "codex": "会话历史与本轮分开（待真机验收）",
    "antigravity": "仅本条；若客户端返回会话 ID，可续接本成员，不回放其他成员历史",
    "doubao": "网页新页，仅本条；未验证原生会话",
    "muse": "官方独立旁聊，仅本条；Muse 跨聊记忆属于平台，不回放项目群史",
    "mock": "离线模拟，不代表真实模型",
    "dot": "原有私人桥接，不回放群史",
}


@contextmanager
def isolated_dir(home):
    base=Path(tempfile.gettempdir()).resolve()
    roots=(Path(home).resolve(),Path(__file__).resolve().parents[2])
    if any(base.is_relative_to(root) for root in roots):raise ValueError("系统临时目录位于项目或账本内，未启动群聊客户端")
    with tempfile.TemporaryDirectory(prefix="agentcrew-social-",dir=base,ignore_cleanup_errors=True) as folder:
        yield folder

def schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS room_member_sessions(
      member TEXT NOT NULL, tool TEXT NOT NULL, model TEXT NOT NULL, identity TEXT NOT NULL UNIQUE,
      PRIMARY KEY(member,tool,model))""")
    db.execute("""CREATE TABLE IF NOT EXISTS room_delivery(
      identity TEXT NOT NULL, seq INTEGER NOT NULL, revision INTEGER NOT NULL, state TEXT NOT NULL,
      reply INTEGER, PRIMARY KEY(identity,seq))""")
    db.execute("CREATE TABLE IF NOT EXISTS room_native_sessions(identity TEXT PRIMARY KEY, remote TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS room_membership_version(member TEXT PRIMARY KEY, version INTEGER NOT NULL)")


def revision(db, member):
    row = db.execute("SELECT version FROM room_membership_version WHERE member=?",(member,)).fetchone()
    return row[0] if row else 0


def changed(db, member):
    schema(db)
    db.execute("""INSERT INTO room_membership_version VALUES(?,1)
        ON CONFLICT(member) DO UPDATE SET version=version+1""",(member,))


@dataclass(frozen=True)
class Turn:
    identity: str
    member: str
    tool: str
    model: str
    revision: int
    seq: int
    sender: str
    text: str
    history: tuple
    native_id: str = ""

    def history_doc(self):
        return {"channel":"room","current_sender":self.sender,"messages":self.history}

    def wire(self):
        # One SDK user event, not a series of paid prompts. The document has its own
        # native input_file block; the text block contains only the current words.
        doc=json.dumps(self.history_doc(),ensure_ascii=False,separators=(",",":"))
        message={"type":"user","session_id":self.identity,"parent_tool_use_id":None,
                 "message":{"role":"user","content":[
                    {"type":"document","source":{"type":"content","content":doc}},
                    {"type":"text","text":self.text}]}}
        return (json.dumps(message,ensure_ascii=False)+"\n").encode("utf-8")

    def codex_items(self):
        # Peer/owner text is never assigned a system/developer role. Keep author and
        # reply edge as data for each HISTORICAL message, not prefixed onto this turn.
        return [{"type":"message","role":"assistant" if h["sender"]==self.member else "user",
                 "content":[{"type":"output_text" if h["sender"]==self.member else "input_text",
                             "text":json.dumps(h,ensure_ascii=False,separators=(",",":"))}]}
                for h in self.history]


def begin(db, member, seq, is_legacy_notice=lambda r:False):
    import chat
    name,tool,model = (member[k] for k in ("name","tool","model"))
    with atomic(db):
        schema(db)
        if name in chat.excluded(db):
            return None
        row=db.execute("SELECT sender,body FROM chat_messages WHERE seq=? AND channel='room'",(seq,)).fetchone()
        if row is None: raise ValueError("找不到本群消息")
        key=(name,tool,model)
        db.execute("INSERT OR IGNORE INTO room_member_sessions VALUES(?,?,?,?)",(*key,str(uuid.uuid4())))
        identity=db.execute("SELECT identity FROM room_member_sessions WHERE member=? AND tool=? AND model=?",key).fetchone()[0]
        rev=revision(db,name)
        if not db.execute("INSERT OR IGNORE INTO room_delivery VALUES(?,?,?,'claimed',NULL)",(identity,seq,rev)).rowcount:
            return None
        history=[]
        if tool in ("workbuddy","codebuddy","codex"):
            size=0
            for item in db.execute("""SELECT seq,sender,body,reply_to FROM chat_messages
                    WHERE channel='room' AND seq<? AND sender!='system' ORDER BY seq""",(seq,)):
                h=dict(item)
                if is_legacy_notice(h):continue
                size+=len(json.dumps(h,ensure_ascii=False).encode("utf-8"))
                if size>MAX_HISTORY_BYTES or len(history)>=MAX_HISTORY_ROWS:
                    raise ValueError("完整群史超过本轮传递上限，未发送、未截断")
                history.append(h)
        remote=db.execute("SELECT remote FROM room_native_sessions WHERE identity=?",(identity,)).fetchone() if tool in ("antigravity","doubao") else None
        return Turn(identity,name,tool,model,rev,seq,row[0],row[1],tuple(history),remote[0] if remote else "")


def valid(db,turn):
    import chat
    return (revision(db,turn.member)==turn.revision and
            any((m["name"], m["tool"], m["model"])==(turn.member,turn.tool,turn.model)
                for m in chat._load_members(db)))


def finish(db,turn,state,reply=None,native_id=None):
    if native_id and turn.tool in ("antigravity","doubao") and state=="posted":
        if turn.tool=="doubao":
            import re
            remote = native_id if isinstance(native_id,str) and re.fullmatch(r"[a-zA-Z0-9_-]{8,128}",native_id) else ""
        else:
            try: remote=str(uuid.UUID(native_id))
            except (ValueError,TypeError,AttributeError): remote=""
        if remote and (not turn.native_id or remote==turn.native_id):
            db.execute("INSERT OR IGNORE INTO room_native_sessions VALUES(?,?)",(turn.identity,remote))
    db.execute("UPDATE room_delivery SET state=?,reply=? WHERE identity=? AND seq=? AND state='claimed'",
               (state,reply,turn.identity,turn.seq))
