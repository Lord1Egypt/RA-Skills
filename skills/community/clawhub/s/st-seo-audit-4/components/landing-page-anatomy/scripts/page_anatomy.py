#!/usr/bin/env python3
"""landing-landing-page-anatomy: карта страницы под задачу + чек-лист перед публикацией."""
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))
import argparse, json, re, sys
BLOCKS=[("hero","Заголовок + один CTA + один визуал",40),
 ("problem","Как сейчас выглядит проблема клиента",70),
 ("solution","Что делаем и чем отличаемся",90),
 ("how","3 шага",70),
 ("benefits","4–6 выгод с доказательством",120),
 ("proof","Отзывы/кейсы/цифры",90),
 ("pricing","2–3 тарифа",80),
 ("faq","6–8 вопросов",120),
 ("cta","Форма + контакты",40)]
CHECK=["title ≤ 60 символов","description ≤ 160 символов","canonical","og:image 1200×630","alt у всех img",
 "один H1","нет градиентного текста","контраст текста ≥ 4.5:1","CTA виден на первом экране","форма с одним полем",
 "проверка на 375px","prefers-reduced-motion","404 и privacy","schema.org"]
def build(task):
    return {"task":task,"blocks":[{"n":i+1,"id":b,"purpose":p,"words":w} for i,(b,p,w) in enumerate(BLOCKS)],
            "meta":{"title":"%s — описание в одну строку"%task,"description":"Одно предложение о результате для клиента.","canonical":"/","og_image":"1200x630"},
            "checklist":CHECK}
def main():
    ap=argparse.ArgumentParser(description="Карта страницы и чек-лист")
    ap.add_argument("task",nargs="?",help="задача страницы")
    ap.add_argument("--demo",action="store_true")
    ap.add_argument("--json",action="store_true")
    ap.add_argument("--out",help="файл для сохранения")
    a=ap.parse_args()
    task=a.task or ("Лендинг AI-скиллов" if a.demo else "")
    r=build(task)
    if a.json: out=json.dumps(r,ensure_ascii=False,indent=2)
    else:
        out="ЗАДАЧА: %s\n\nБЛОКИ\n"%r["task"]
        for b in r["blocks"]: out+="  %02d %-9s ~%d слов — %s\n"%(b["n"],b["id"],b["words"],b["purpose"])
        out+="\nМЕТА\n"+"\n".join("  %s: %s"%(k,v) for k,v in r["meta"].items())
        out+="\n\nЧЕК-ЛИСТ\n"+"\n".join("  [ ] %s"%c for c in r["checklist"])
    if a.out: open(a.out,"w",encoding="utf-8").write(out); print("Записан: %s"%a.out)
    else: print(out)
    return 0
if __name__=="__main__": sys.exit(main())

import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))
