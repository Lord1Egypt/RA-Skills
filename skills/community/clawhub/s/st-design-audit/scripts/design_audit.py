#!/usr/bin/env python3
"""design-audit: ищет типичные шаблонные паттерны дизайна в HTML/CSS."""
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))
import argparse, json, re, sys
from pathlib import Path

RULES = {
 "gradient-text":("high","Градиентный текст (background-clip:text)"),
 "glass-card":("medium","Glassmorphism-карточки (backdrop-filter)"),
 "empty-section":("high","Пустая секция: заголовок без текста"),
 "duplicate-cta":("medium","Одинаковый CTA у нескольких кнопок"),
 "huge-radius":("low","Скругление больше 24px"),
 "emoji":("low","Эмодзи в тексте"),
 "lorem":("high","Заглушки lorem ipsum"),
 "shadow-spam":("medium","Слишком много разных теней"),
 "tiny-font":("medium","Шрифт меньше 12px"),
 "no-width":("low","Нет ограничения ширины контейнера"),
 "weak-anchor":("low","Ссылка без осмысленного текста"),
 "card-wall":("medium","Три одинаковых карточки подряд"),
}
def norm(t): return re.sub(r"\s+"," ",t).strip().lower()
def audit(text,name):
    out=[]
    def add(rule,line,snip,why):
        out.append({"rule":rule,"severity":RULES[rule][0],"file":name,"line":line,"snippet":snip[:120],"why":why})
    lines=text.splitlines()
    for i,l in enumerate(lines,1):
        if "background-clip" in l and "text" in l: add("gradient-text",i,l.strip(),"Градиентный текст теряет читаемость при печати")
        if "backdrop-filter" in l: add("glass-card",i,l.strip(),"Размытие фона ухудшает читаемость")
        if "lorem ipsum" in l.lower(): add("lorem",i,l.strip()[:80],"Заглушка вместо продающего текста")
        if re.search(r"[\U0001F300-\U0001FAFF☀-➿]",l): add("emoji",i,l.strip()[:80],"Эмодзи выглядят как шаблон")
    for m in re.finditer(r"<(section|div)[^>]*>(.*?)</\1>",text,re.S|re.I):
        body=re.sub(r"<[^>]+>"," ",m.group(2))
        w=re.findall(r"[А-Яа-яA-Za-z0-9]{3,}",body)
        if 0<len(w)<=2: add("empty-section",text[:m.start()].count("\n")+1,body.strip()[:80],"Секция выглядит заглушкой")
    ctas=[norm(c) for c in re.findall(r"<(?:a|button)[^>]*>([^<>]{2,40}?)</(?:a|button)>",text,re.I) if c.strip()]
    seen={}
    for c in ctas: seen[c]=seen.get(c,0)+1
    for c,n in seen.items():
        if n>=3: add("duplicate-cta",0,c,"Один и тот же призыв %d раз — шаги не различаются"%n)
    rad=[int(x) for x in re.findall(r"border-radius:\s*(\d+)px",text)]
    if rad and max(rad)>24: add("huge-radius",0,"radius %dpx"%max(rad),"Скругление > 24px съедает площадь")
    sh=set(re.findall(r"box-shadow:\s*([^;]+);",text))
    if len(sh)>3: add("shadow-spam",0,"%d разных теней"%len(sh),"Тени без системы")
    for m in re.finditer(r"font-size:\s*(\d+)px",text):
        if int(m.group(1))<12: add("tiny-font",text[:m.start()].count("\n")+1,m.group(0),"Минимум 12–14px")
    if "max-width" not in text and "container" not in text.lower(): add("no-width",0,"","Нет ограничения ширины")
    for m in re.finditer(r">\s*(подробнее|click here|читать больше|узнать больше)\s*<",text,re.I):
        add("weak-anchor",text[:m.start()].count("\n")+1,m.group(1),"Ссылка не говорит, куда ведёт")
    cards=re.findall(r'class="([^"]*(?:card|feature|tile)[^"]*)"',text,re.I)
    if len(cards)>=3: add("card-wall",0,"%d карточек"%len(cards),"Монотонная стена одинаковых блоков")
    return out
def main():
    ap=argparse.ArgumentParser(description="Аудит HTML/CSS на типичные паттерны сгенерированного дизайна")
    ap.add_argument("target",nargs="?",help="файл или каталог")
    ap.add_argument("--demo",action="store_true",help="оффлайн-демо")
    ap.add_argument("--json",action="store_true")
    ap.add_argument("--fail-on",choices=["none","low","medium","high"],default="none")
    a=ap.parse_args()
    demo="""<html><head><style>
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))
h1{background:linear-gradient(90deg,#f00,#00f);-webkit-background-clip:text;background-clip:text}
.card{backdrop-filter:blur(12px);border-radius:32px;box-shadow:0 4px 20px #0001}
p{font-size:10px}</style></head><body>
<section><h2>Возможности</h2><p>lorem ipsum dolor</p></section>
<a href="#">Подробнее</a><a href="#">Подробнее</a><a href="#">Подробнее</a>
<div class="card">A</div><div class="card">B</div><div class="card">C</div></body></html>"""
    if a.demo or not a.target: files=[("<demo>",demo)]
    else:
        p=Path(a.target)
        files=([(str(f),f.read_text("utf-8","ignore")) for f in sorted(p.rglob("*")) if f.suffix.lower() in(".html",".htm",".css",".jsx",".tsx",".vue")]
               if p.is_dir() else [(str(p),p.read_text("utf-8","ignore"))])
    fs=[]
    for n,t in files: fs+=audit(t,n)
    order={"high":0,"medium":1,"low":2}
    fs.sort(key=lambda f:(order[f["severity"]],f["rule"]))
    if a.json:
        print(json.dumps({"files_scanned":len(files),"findings":fs},ensure_ascii=False,indent=2))
    else:
        print("Файлов проверено: %d, замечаний: %d\n"%(len(files),len(fs)))
        cur=None
        for f in fs:
            if f["severity"]!=cur: cur=f["severity"]; print("-- %s --"%cur.upper())
            loc="%s:%d"%(f["file"],f["line"]) if f["line"] else f["file"]
            print("[%s] %s\n    %s\n    почему: %s\n"%(f["rule"],loc,f["snippet"],f["why"]))
    if a.fail_on!="none" and any(order[f["severity"]]<=order[a.fail_on] for f in fs): return 1
    return 0
if __name__=="__main__": sys.exit(main())
