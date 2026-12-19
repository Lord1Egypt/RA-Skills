"""Edit a shot list in a spreadsheet. Publish only a selected shot or clip."""
import csv
import io
import re
import base64
from decimal import Decimal
from hashlib import sha256
from html import escape
from auth import require
from safety import picture, label, local, stage_output, OUTPUT

FIELDS = "shot,clip,seconds,source,purpose,visual,camera,dialogue,sound".split(",")


def read_board(file):
    raw = local(file, (".csv",), 1024*1024)
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    require(rows.fieldnames==FIELDS, "Use the exact nine-column header in the example.")
    groups, shots, seen = {}, {}, set()
    previous = None
    for row in rows:
        require(None not in row and all(isinstance(v,str) and len(v)<=4000 and
                not v.lstrip().startswith(("=","+","-","@")) for v in row.values()),
                "Check missing or extra fields, long cells and formula prefixes.")
        s, c = label(row["shot"]),label(row["clip"])
        require(s.casefold() not in seen and (c==previous or c.casefold() not in seen)
                and s.casefold()!=c.casefold(), "Duplicate ID or non-adjacent group.")
        seen.update((s.casefold(),c.casefold()))
        require(all(row[k].strip() for k in FIELDS[:7]) and
                re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,3})?",row["seconds"]) and Decimal(row["seconds"])>0,
                "Check required fields and positive seconds.")
        shots[s]=row
        groups.setdefault(c,[]).append(row)
        previous=c
    require(0<len(shots)<=500,"Choose 1–500 shots.")
    return shots,groups,sha256(raw).hexdigest()


def length(rows):
    return sum(Decimal(r["seconds"]) for r in rows)


def options(sub):
    p = sub.add_parser("review",allow_abbrev=False)
    p.add_argument("board")
    p.add_argument("--html",metavar="NAME")
    p.add_argument("--still",nargs=2,action="append",default=[],metavar=("SHOT","FILE"))


def review(args):
    shots,groups,rev = read_board(args.board)
    times = {c:length(rows) for c,rows in groups.items()}
    result = dict(revision=rev,shots=len(shots),seconds=str(sum(times.values())),
                  clips={k:str(v) for k,v in times.items()},generation_tasks=0,
                  adjust=[c for c,n in times.items() if n!=int(n) or not 3<=n<=45],
                  needs_45=[c for c,n in times.items() if 30<n<=45 and n==int(n)])
    require(args.html or not args.still,"Choose an HTML review name.")
    if args.html:
        images = {}
        size=0
        for shot,path in args.still:
            require(shot in shots and shot not in images,"Check preview shot IDs.")
            data=picture(path)
            size+=len(data)
            require(size<=30*1024*1024,"Limit embedded stills to 30 MiB total.")
            mime="png" if data[0]==137 else "jpeg"
            images[shot]=f'<img alt="{shot}" src="data:image/{mime};base64,{base64.b64encode(data).decode()}">'
        doc = render(shots,times,images,rev)
        name = label(args.html)+".html"
        with stage_output(name,".html") as (_,f):
            f.write(doc.encode())
        result["file"]=OUTPUT+"/"+name
    return result


def render(shots,times,images,revision):
    page = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">
<title>Shot review · Kling</title><style>
*{box-sizing:border-box}body{max-width:1100px;margin:4vw auto;padding:0 3%;font:16px/1.55 system-ui;color:#142e29;background:#f8f9f5}
header,section{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
header{border-bottom:3px solid;padding-bottom:1.2em}h1,h2,p{margin:0}h1{font-size:clamp(23px,4vw,44px);letter-spacing:-.04em}
section{margin-top:32px;background:#163c34;color:white;padding:8px 16px}section b{color:#b1ffba}
article{display:grid;grid-template-columns:32% 1fr;gap:22px;padding:20px 0;border-bottom:1px solid #becdc4;break-inside:avoid}
figure{margin:0;background:#e6ede7;display:grid;place-items:center;min-height:140px;font:600 23px monospace;color:#53766b}
img{width:100%;max-height:320px;object-fit:contain}small{color:#446c60}p{white-space:pre-wrap;overflow-wrap:anywhere;margin:.3em 0}
@media(max-width:600px){article{grid-template-columns:1fr}}@media print{section{break-after:avoid;color:black;background:white;border:1px solid}section b{color:black}}
</style>"""
    page+=f'<header><div><small>KLING / STORYBOARD &nbsp; {revision[:10]}</small><h1>Shot review</h1></div><b>{len(shots)} shot{"" if len(shots)==1 else "s"} · {len(times)} clip{"" if len(times)==1 else "s"} · {sum(times.values())} s</b></header>'
    previous=None
    for s,row in shots.items():
        c=row["clip"]
        if previous!=c:
            offset=Decimal(0)
            page+=f'<section><b>{c}</b><span>{times[c]} s</span></section>'
        end=offset+Decimal(row["seconds"])
        page+=f'<article><figure>{images.get(s,s)}</figure><div><small>{s} &nbsp; {offset} – {end} s</small>'
        for key,title in zip(FIELDS[3:],("Source","Purpose","Visual","Camera","Dialogue","Sound")):
            if row[key]:
                page+=f'<p><small>{title}&nbsp;&nbsp;</small>{escape(row[key])}</p>'
        page+='</div></article>'
        previous,offset=c,end
    return page


def prepare(spec):
    shots,groups,revision=read_board(spec.get("board"))
    require(spec.get("approved")==revision,"Review the current board and obtain approval.")
    common={"board","approved","style","model"}
    style=spec.get("style","")
    require(isinstance(style,str),"Use a short style note.")
    refs=[]
    if "shot" in spec:
        require(set(spec)<=common|{"shot","aspect_ratio","refs"} and spec["shot"] in shots,
                "Choose a single listed shot.")
        row=shots[spec["shot"]]
        prompt="\n".join((style,row["visual"],row["camera"])).strip()
        extra=spec.get("refs",[])
        require(isinstance(extra,list) and len(extra)<=10,"Check image references.")
        for i,file in enumerate(extra,1):
            require("@r"+str(i) in prompt,"Explain each @r1, @r2 reference in style.")
            refs.append(("refer_image","r"+str(i),picture(file)))
        return "image",prompt,refs,revision
    require(set(spec)<=common|{"clip","first","last","resolution"} and spec.get("clip") in groups,
            "Choose a single listed clip, with first and optional last frame.")
    rows=groups[spec["clip"]]
    total=length(rows)
    require(total==int(total) and 3<=total<=45,"Regroup to 3–45 whole seconds per clip.")
    spec["duration"]=int(total)
    refs.append(("first_frame","start",picture(spec.get("first"))))
    lines=["Begin on @start.",style]
    cursor=Decimal(0)
    for row in rows:
        end=cursor+Decimal(row["seconds"])
        lines.append(f'[{cursor}–{end}s] '+row["visual"]+" / "+row["camera"])
        for key in ("dialogue","sound"):
            if row[key]:
                lines.append(key+" — "+row[key])
        cursor=end
    if "last" in spec:
        refs.append(("last_frame","end",picture(spec["last"])))
        lines.append("End on @end.")
    return "video","\n".join(lines),refs,revision
