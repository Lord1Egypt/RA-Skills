"""Localize first-party template copy before inserting snapshots. Never rewrite user data."""
import json, re
from pathlib import Path
from functools import lru_cache
ROOT=Path(__file__).parent
RX=re.compile(r'[\u3400-\u9fff][\w \u3400-\u9fff，。！？、（）：；·…→＋/%≤≥：\-@]*')

@lru_cache(maxsize=1)
def strings(): return json.loads((ROOT/'dashboard.en.json').read_text(encoding='utf8'))

def english_line(line):
    if line.lstrip().startswith(("//","/*","*","<!--")): return line
    # These literals compare against the wire protocol, or parse stored text.
    saved=[]
    def hold(m):
        saved.append(m[0]);return "__AC_KEEP_"+str(len(saved)-1)+"__"
    line=re.sub(r'''(?:===|!==)\s*['"][^'"\n]*[\u3400-\u9fff][^'"\n]*['"]|/@\([^/\n]+/g|/\^\(所有人[^/\n]+/i|/（交付结果：[^/\n]+/g|data-m="@所有人"''',hold,line)
    def tr(m):
        txt=m[0];k=txt.rstrip(" ·/:@-"); return strings().get(k,k)+txt[len(k):]
    line=RX.sub(tr,line)
    for idx,s in enumerate(saved): line=line.replace("__AC_KEEP_"+str(idx)+"__",s)
    return line

@lru_cache(maxsize=4)
def page(template,lang):
    if lang=="en":
        intro,body=template.split('<div class="shell">',1)
        template=intro.replace('lang="zh-CN"','lang="en"')+'<div class="shell">'+'\n'.join(english_line(line) for line in body.split('\n'))
        template=template.replace("'zh-CN'","'en-US'").replace('「','“').replace('」','”')
        template=template.replace('/*systemLocale*/{}',json.dumps(strings(),ensure_ascii=True))
    return template.replace('<!--AC_SETTINGS_PANEL-->',(ROOT/'dashboard-settings.html').read_text(encoding='utf8'))
