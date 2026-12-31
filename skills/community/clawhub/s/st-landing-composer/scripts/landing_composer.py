#!/usr/bin/env python3
"""landing-composer: собирает одностраничный лендинг из брифа."""
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))
import argparse, json, re, sys
from pathlib import Path

SECTIONS=[("hero","Заголовок, подзаголовок, один CTA, один визуал"),
 ("promise","Обещание результата в одну строку + 3–4 пункта выгоды"),
 ("proof","Факты/цифры/логотипы: чем доказываем"),
 ("how","Как работает: 3 шага"),
 ("features","Что входит: 4–6 конкретных пунктов"),
 ("pricing","Тарифы: 2–3 варианта + что входит"),
 ("faq","6–8 вопросов с короткими ответами"),
 ("cta","Финальный CTA: форма (одно поле) и контакты")]
def parse_brief(text):
    d={}
    for line in text.splitlines():
        if ":" in line:
            k,v=line.split(":",1); k=k.strip().lower(); v=v.strip()
            if k: d.setdefault(k,v)
    return d
def plan(b):
    p=[]
    for i,(name,desc) in enumerate(SECTIONS,1):
        p.append("%02d %-9s %s"%(i,name,desc))
    return p
def build_html(b,lang="ru"):
    title=b.get("product") or b.get("title") or "Продукт"
    h=b.get("headline") or b.get("value") or "Заголовок"
    s=b.get("subheadline") or b.get("lead") or "Подзаголовок"
    cta=b.get("cta") or "Оставить заявку"
    price=b.get("price") or "—"
    feats=b.get("features") or "Пункт 1|Пункт 2|Пункт 3|Пункт 4"
    faq=b.get("faq") or "Вопрос?|Ответ?|Вопрос?|Ответ?|Вопрос?|Ответ?|Вопрос?|Ответ?|Вопрос?|Ответ?|Вопрос?|Ответ?|Вопрос?|Ответ?"
    items=[]
    for name,desc in SECTIONS:
        if name=="hero":
            body='<h1>%s</h1><p class="lead">%s</p><a class="btn" href="#cta">%s</a>'%(h,s,cta)
        elif name=="promise":
            body="".join("<li>%s</li>"%x for x in feats.split("|"))
            body="<ul>%s</ul>"%body
        elif name=="pricing":
            body='<div class="price">%s</div><p>Цена: %s</p>'%(b.get("plan") or "Тариф",price)
        elif name=="faq":
            qa=[x for x in faq.split("|") if x.strip()]
            body="".join("<details><summary>%s</summary><p>%s</p></details>"%(qa[i],qa[i+1] if i+1<len(qa) else "") for i in range(0,len(qa)-1,2))
        elif name=="cta":
            body='<form action="/f/lead" method="POST"><input type="tel" name="phone" placeholder="+7 900 000-00-00" required><button type="submit">%s</button></form>'%cta
        else:
            body="<h2>%s</h2><p>%s</p>"%(name.title(),desc)
        items.append('<section id="%s" class="sec"><div class="wrap">%s</div></section>'%(name,body))
    head='<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%s</title>'%title
    return "<!doctype html>\n<html lang=\"%s\">\n<head>%s</head>\n<body>\n%s\n</body>\n</html>\n"%(lang,head,"\n".join(items))
def main():
    ap=argparse.ArgumentParser(description="Сборка лендинга из брифа")
    ap.add_argument("brief",nargs="?",help="файл брифа (ключ: значение)")
    ap.add_argument("--demo",action="store_true",help="оффлайн-демо")
    ap.add_argument("--out",help="каталог для index.html")
    ap.add_argument("--plan",action="store_true",help="только план секций")
    ap.add_argument("--lang",default="ru",choices=["ru","en"])
    a=ap.parse_args()
    demo="product: S.T. Skills\nheadline: 22 навыка для агентов\nsubheadline: Установка одной командой, работают офлайн\ncta: Получить доступ\nprice: 300 ₽\nfeatures: Работают без интернета|Есть MCP-эндпоинты|Лицензия на 30 дней"
    text=open(a.brief,encoding="utf-8").read() if a.brief and not a.demo else demo
    b=parse_brief(text)
    if a.plan:
        for l in plan(b): print(l)
        return 0
    html=build_html(b,a.lang)
    if a.out:
        p=Path(a.out); p.mkdir(parents=True,exist_ok=True)
        (p/"index.html").write_text(html,encoding="utf-8")
        print("Записан: %s"%(p/"index.html"))
    else:
        print(html)
    return 0
if __name__=="__main__": sys.exit(main())

import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))
