#!/usr/bin/env python3
"""brand-system: дизайн-токены из референсов и брифа."""
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))
import argparse, json, re, sys
from pathlib import Path
def hex_to_hsl(h):
    h=h.strip().lstrip("#")
    if len(h)==3: h="".join(c*2 for c in h)
    if len(h)!=6: return None
    r,g,b=(int(h[i:i+2],16)/255 for i in (0,2,4))
    mx,mn=max(r,g,b),min(r,g,b); l=(mx+mn)/2
    if mx==mn: return (0,0,round(l*100))
    d=mx-mn; s=d/(2-mx-mn) if l>0.5 else d/(mx+mn)
    if mx==r: h_=((g-b)/d)%6
    elif mx==g: h_=(b-r)/d+2
    else: h_=(r-g)/d+4
    return (round(h_*60),round(s*100),round(l*100))
def pick(colors,bg="#ffffff"):
    def lum(c):
        c=c.strip().lstrip("#")
        if len(c)!=6: return 0
        r,g,b=(int(c[i:i+2],16)/255 for i in (0,2,4))
        f=lambda x: x/12.92 if x<=0.03928 else ((x+0.055)/1.055)**2.4
        return 0.2126*f(r)+0.7152*f(g)+0.0722*f(b)
    return max(colors,key=lambda c: abs(lum(c)-lum(bg)))
def build(spec):
    spec=spec if isinstance(spec,dict) else {}
    colors=spec.get("colors") or ["#0B1220","#1F6FEB","#F5F7FA","#F0B429","#E5484D"]
    primary=pick([c for c in colors if c.upper() not in("#FFFFFF","#F5F7FA","#FFF")], colors[-1]) if colors else "#1F6FEB"
    sizes={"xs":"12px","sm":"14px","md":"16px","lg":"20px","xl":"28px","2xl":"40px","3xl":"56px"}
    scale=[8,12,16,24,32,48,64]
    return {"colors":{"primary":primary,"surface":"#FFFFFF","ink":"#0B1220","muted":"#6B7280","accent":colors[3] if len(colors)>3 else "#F0B429","danger":colors[4] if len(colors)>4 else "#E5484D"},
            "type":{"scale":sizes,"base":"16px","lh":1.5},
            "space":{"base":8,"scale":[4,8,12,16,24,32,48,64]},
            "radius":{"sm":"8px","md":"12px","lg":"16px","pill":"999px"},
            "shadow":{"sm":"0 1px 2px rgba(11,18,32,.08)","md":"0 8px 24px rgba(11,18,32,.10)"}}
def to_css(t):
    out=[":root{"]
    for k,v in t["colors"].items(): out.append("  --c-%s: %s;"%(k,v))
    for k,v in t["type"]["scale"].items(): out.append("  --fs-%s: %s;"%(k,v))
    for k,v in t["radius"].items(): out.append("  --r-%s: %s;"%(k,v))
    for k,v in t["shadow"].items(): out.append("  --sh-%s: %s;"%(k,v))
    out.append("  --lh: %s;"%t["type"]["lh"]); out.append("}")
    return "\n".join(out)+"\n"
def main():
    ap=argparse.ArgumentParser(description="Собирает дизайн-токены бренда")
    ap.add_argument("spec",nargs="?",help="JSON со списком цветов/референсов")
    ap.add_argument("--demo",action="store_true")
    ap.add_argument("--out",help="каталог для tokens.json и tokens.css")
    ap.add_argument("--format",choices=["text","json","css"],default="text")
    a=ap.parse_args()
    spec={}
    if a.spec and not a.demo:
        spec=json.loads(Path(a.spec).read_text(encoding="utf-8"))
    t=build(spec)
    if a.format=="json": print(json.dumps(t,ensure_ascii=False,indent=2)); return 0
    if a.format=="css": print(to_css(t)); return 0
    print("ЦВЕТА"); [print("  %-8s %s"%(k,v)) for k,v in t["colors"].items()]
    print("ТИПОГРАФИКА: база %s, интерлиньяж %s, шкала %s"%(t["type"]["base"],t["type"]["lh"],", ".join(t["type"]["scale"].values())))
    print("РАДИУСЫ:",", ".join(t["radius"].values()))
    print("ОТСТУПЫ: шаг %dpx"%t["space"]["base"])
    if a.out:
        p=Path(a.out); p.mkdir(parents=True,exist_ok=True)
        (p/"tokens.json").write_text(json.dumps(t,ensure_ascii=False,indent=2),encoding="utf-8")
        (p/"tokens.css").write_text(to_css(t),encoding="utf-8")
        print("Записано: %s"%p)
    return 0
if __name__=="__main__": sys.exit(main())

import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))
