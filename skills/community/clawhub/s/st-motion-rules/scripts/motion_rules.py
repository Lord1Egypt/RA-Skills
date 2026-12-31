#!/usr/bin/env python3
"""motion-rules: токены и правила анимации интерфейса."""
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))
import argparse, json, sys
TOKENS={"--dur-fast":"120ms","--dur-base":"200ms","--dur-slow":"320ms","--dur-scene":"600ms",
 "--ease-out":"cubic-bezier(0.16,1,0.3,1)","--ease-in-out":"cubic-bezier(0.65,0,0.35,1)",
 "--ease-spring":"cubic-bezier(0.34,1.56,0.64,1)"}
RULES=[("Появление","fade + translateY(8px), 200ms, ease-out; не более одного источника движения"),
 ("Hover","только цвет/тень/масштаб 1.02, 120ms; без прыжков"),
 ("Наведение на карточку","подъём тени, без сдвига layout"),
 ("Появление списка","stagger 40ms, максимум 8 элементов, дальше — без задержек"),
 ("Слайдер/аккордеон","высота через grid-template-rows или max-height, 200ms"),
 ("Модальное окно","fade 120ms + scale 0.98→1, 160ms"),
 ("Цифры/счётчик","600–900ms, ease-out, один раз"),
 ("Видео/появление баннера","только fade, без зума поверх текста"),
 ("Полоса прогресса","width 200ms linear, без дерганий")]
def main():
    ap=argparse.ArgumentParser(description="Правила и токены анимации")
    ap.add_argument("--demo",action="store_true",help="оффлайн-демо")
    ap.add_argument("--format",choices=["text","css","json"],default="text")
    ap.add_argument("--css-out",help="файл для CSS-переменных")
    a=ap.parse_args()
    if a.format=="json":
        print(json.dumps({"tokens":TOKENS,"rules":[{"case":c,"rule":r} for c,r in RULES]},ensure_ascii=False,indent=2)); return 0
    if a.format=="css":
        css=":root{\n"+"\n".join("  %s: %s;"%(k,v) for k,v in TOKENS.items())+"\n}\n@media (prefers-reduced-motion: reduce){*{animation-duration:.01ms!important;transition-duration:.01ms!important}}\n"
        if a.css_out:
            open(a.css_out,"w",encoding="utf-8").write(css); print("Записан: %s"%a.css_out)
        else: print(css)
        return 0
    print("ТОКЕНЫ")
    for k,v in TOKENS.items(): print("  %-14s %s"%(k,v))
    print("\nПРАВИЛА")
    for c,r in RULES: print("  %-26s %s"%(c,r))
    print("\nОбщее: анимировать 1–2 свойства, не layout-свойства, уважать prefers-reduced-motion.")
    return 0
if __name__=="__main__": sys.exit(main())

import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))
