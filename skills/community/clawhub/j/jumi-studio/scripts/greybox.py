#!/usr/bin/env python3
"""greybox.py — 一句話企劃 → 單檔可玩 HTML 灰盒（焗米 Skill 包）

用法:
  python3 greybox.py --idea "樓梯瀑布躲水桶" --mechanic dodge --out /tmp/game.html
  python3 greybox.py --idea "夜市撈罐頭" --mechanic collect --out game.html --seconds 30

mechanic: tap（點目標）| dodge（左右躲+接）| collect（移動收集）| timing（綠區出手）
產出: 手機 390px、觸控大按鈕、3 秒懂目標、計分、結算戰報。
真喵音效為 placeholder（WebAudio 合成短音 + HTML 註明），換真錄音時替換 playMeow()。
標準庫 only、零憑證、零成本。
"""
import argparse, html, json, sys
from pathlib import Path

GOALS = {
    "tap": "點掉所有罐頭！別點到水桶",
    "dodge": "左右滑躲水桶，接住罐頭",
    "collect": "左右滑接罐頭，越多越好",
    "timing": "指針到綠色區就按！",
}
CONTROLS = {
    "tap": "直接點畫面上的罐頭",
    "dodge": "滑動或按左右大按鈕移動焗米",
    "collect": "滑動或按左右大按鈕移動焗米",
    "timing": "按下方大按鈕出手",
}

TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>__TITLE__（灰盒）</title>
<style>
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;font-family:system-ui,sans-serif;background:#1a120b;color:#fff;
 display:flex;justify-content:center}
#wrap{width:100%;max-width:390px;padding:10px}
h1{font-size:22px;margin:4px 0}
#goal{font-size:19px;font-weight:700;background:#ff8c1a;color:#201203;
 border-radius:12px;padding:10px 12px;margin:8px 0}
#hud{display:flex;justify-content:space-between;font-size:18px;font-weight:700;margin:6px 0}
canvas{width:100%;height:440px;background:#2b1d10;border-radius:14px;touch-action:none;display:block}
#btns{display:flex;gap:10px;margin-top:10px}
button{flex:1;min-height:64px;font-size:22px;font-weight:800;border:0;border-radius:14px;
 background:#ffb347;color:#201203;cursor:pointer}
button:active{transform:scale(.97)}
#report{display:none;background:#fff;color:#201203;border-radius:14px;padding:14px;margin-top:10px}
#report pre{white-space:pre-wrap;font-size:16px}
small{opacity:.75}
</style></head><body><div id="wrap">
<h1>🐱 __TITLE__</h1>
<div id="goal">🎯 __GOAL__（__SECONDS__ 秒）</div>
<div id="hud"><span>分數 <span id="score">0</span></span><span>⏱ <span id="time">__SECONDS__</span></span><span>❤️ <span id="lives">3</span></span></div>
<canvas id="game" width="370" height="440" aria-label="遊戲畫面"></canvas>
<div id="btns"></div>
<div id="report"><h2>🏁 結算戰報</h2><pre id="reportText"></pre>
<button id="again">再玩一次</button></div>
<p><small>灰盒版：先證明好玩，再做美術。操作：__CONTROL__。
<!-- 真喵音效 placeholder：目前 playMeow() 是 WebAudio 合成短音，
     正式版換真焗米錄音（分類標記、去人聲），合成假喵不當預設音效。 --></small></p>
</div>
<script>
"use strict";
const MECHANIC=__MECHANIC_JSON__, SECONDS=__SECONDS__, IDEA=__IDEA_JSON__;
const cv=document.getElementById('game'),ctx=cv.getContext('2d');
const $=id=>document.getElementById(id);
let score=0,lives=3,timeLeft=SECONDS,playing=false,last=0,spawnT=0;
let player={x:185,y:395,r:26},items=[],needle=0,needleDir=1,hits=0,misses=0;
// 真喵音效 placeholder：合成短音，正式版替換為真錄音檔播放
let AC=null;
function playMeow(good){try{AC=AC||new(window.AudioContext||window.webkitAudioContext)();
 const o=AC.createOscillator(),g=AC.createGain();o.type='sine';
 o.frequency.setValueAtTime(good?880:220,AC.currentTime);
 o.frequency.exponentialRampToValueAtTime(good?1320:140,AC.currentTime+.15);
 g.gain.setValueAtTime(.18,AC.currentTime);
 g.gain.exponentialRampToValueAtTime(.001,AC.currentTime+.18);
 o.connect(g).connect(AC.destination);o.start();o.stop(AC.currentTime+.2);}catch(e){}}
function addScore(n){score+=n;$('score').textContent=score;}
function hurt(){lives--;$('lives').textContent=Math.max(lives,0);playMeow(false);
 if(lives<=0)finish('被水桶砸暈了');}
function spawn(){const bad=MECHANIC!=='collect'&&Math.random()<.35;
 items.push({x:30+Math.random()*310,y:-30,r:24,bad:bad,
  vy:130+Math.random()*130+ (SECONDS-timeLeft)*4});}
function drawCat(x,y){ctx.font='44px serif';ctx.textAlign='center';
 ctx.fillText('🐱',x,y+16);ctx.font='13px sans-serif';ctx.fillStyle='#ffd9a0';
 ctx.fillText('焗米（灰盒）',x,y+38);}
function draw(){ctx.clearRect(0,0,370,440);
 ctx.fillStyle='#3a2812';for(let i=0;i<6;i++)ctx.fillRect(0,i*76,370,8);
 if(MECHANIC==='timing'){ // 時機條：綠區出手
  ctx.fillStyle='#555';ctx.fillRect(25,190,320,44);
  ctx.fillStyle='#37d67a';ctx.fillRect(150,190,70,44);
  ctx.fillStyle='#fff';ctx.fillRect(25+needle*320-3,180,6,64);
  ctx.font='20px sans-serif';ctx.textAlign='center';ctx.fillStyle='#fff';
  ctx.fillText('指針進綠區就按大按鈕！',185,160);drawCat(185,320);return;}
 for(const it of items){ctx.font='40px serif';ctx.textAlign='center';
  ctx.fillText(it.bad?'🪣':'🥫',it.x,it.y+14);}
 if(MECHANIC!=='tap')drawCat(player.x,player.y);
 else{ctx.font='18px sans-serif';ctx.fillStyle='#fff';ctx.textAlign='center';
  ctx.fillText('點罐頭 +10，點水桶扣命！',185,425);}}
function step(ts){if(!playing)return;const dt=Math.min(.05,(ts-last)/1000||0);last=ts;
 timeLeft-=dt;$('time').textContent=Math.max(0,Math.ceil(timeLeft));
 if(timeLeft<=0)return finish('時間到');
 if(MECHANIC==='timing'){needle+=needleDir*dt*.9;
  if(needle>1){needle=1;needleDir=-1}if(needle<0){needle=0;needleDir=1}}
 else{spawnT-=dt;if(spawnT<=0){spawn();spawnT=MECHANIC==='tap'?.65:.55}
  for(const it of items)it.y+=it.vy*dt;
  items=items.filter(it=>{
   if(MECHANIC!=='tap'&&Math.abs(it.x-player.x)<44&&Math.abs(it.y-player.y)<44){
     if(it.bad){misses++;hurt()}else{hits++;addScore(10);playMeow(true)}return false}
   if(it.y>470){if(!it.bad&&MECHANIC!=='tap'){misses++}return false}
   return true});}
 draw();requestAnimationFrame(step);}
function pressTiming(){if(!playing)return;
 const pos=25+needle*320;
 if(pos>=150&&pos<=220){hits++;addScore(15);playMeow(true)}
 else{misses++;addScore(-5);playMeow(false)}}
function finish(why){if(!playing)return;playing=false;draw();
 const grade=score>=150?'S 罐頭王':score>=100?'A 很吵但很強':score>=50?'B 有吃到':'C 餓著回家';
 const text=IDEA+'（灰盒）\n結局：'+why+'\n分數：'+score+'　評級：'+grade+
  '\n命中 '+hits+'／失誤 '+misses+'\n挑戰連結：'+location.href.split('?')[0]+'?beat='+score;
 $('reportText').textContent=text;$('report').style.display='block';
 $('btns').innerHTML='';const b=document.createElement('button');
 b.textContent='▶ 開始';b.onclick=start;$('btns').appendChild(b);}
function start(){score=0;lives=3;timeLeft=SECONDS;items=[];hits=0;misses=0;
 player.x=185;$('score').textContent=0;$('lives').textContent=3;
 $('time').textContent=SECONDS;$('report').style.display='none';
 playing=true;last=performance.now();buildButtons();requestAnimationFrame(step);}
function move(dx){player.x=Math.max(30,Math.min(340,player.x+dx));}
function buildButtons(){const box=$('btns');box.innerHTML='';
 const mk=(label,fn)=>{const b=document.createElement('button');
  b.textContent=label;b.addEventListener('pointerdown',e=>{e.preventDefault();fn()});
  box.appendChild(b);return b};
 if(!playing){mk('▶ 開始玩',start);return}
 if(MECHANIC==='timing')mk('🎯 出手！',pressTiming);
 else if(MECHANIC==='tap')mk('👆 直接點畫面上的罐頭',()=>{});
 else{mk('⬅ 左',()=>move(-46));mk('右 ➡',()=>move(46));}}
// 觸控：滑動移動 / 點目標（pointer + touch 雙保險）
let touchX=null;
cv.addEventListener('pointerdown',e=>{const r=cv.getBoundingClientRect();
 const x=(e.clientX-r.left)*370/r.width,y=(e.clientY-r.top)*440/r.height;
 touchX=x;
 if(MECHANIC==='tap'&&playing){for(let i=items.length-1;i>=0;i--){const it=items[i];
   if(Math.hypot(it.x-x,it.y-y)<46){items.splice(i,1);
     if(it.bad){misses++;hurt()}else{hits++;addScore(10);playMeow(true)}break}}draw();}
 if(MECHANIC==='timing')pressTiming();});
cv.addEventListener('pointermove',e=>{if(touchX===null||MECHANIC==='tap')return;
 const r=cv.getBoundingClientRect(),x=(e.clientX-r.left)*370/r.width;
 move(x-touchX);touchX=x;});
cv.addEventListener('touchstart',e=>e.preventDefault(),{passive:false});
cv.addEventListener('touchmove',e=>e.preventDefault(),{passive:false});
document.addEventListener('keydown',e=>{if(e.key==='ArrowLeft')move(-46);
 if(e.key==='ArrowRight')move(46);if(e.key===' ')pressTiming();});
$('again').onclick=start;
buildButtons();draw();
</script></body></html>
"""


def render(idea: str, mechanic: str, seconds: int) -> str:
    return (TEMPLATE
            .replace("__TITLE__", html.escape(idea))
            .replace("__GOAL__", GOALS[mechanic])
            .replace("__CONTROL__", CONTROLS[mechanic])
            .replace("__SECONDS__", str(seconds))
            .replace("__MECHANIC_JSON__", json.dumps(mechanic))
            .replace("__IDEA_JSON__", json.dumps(idea, ensure_ascii=False)))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="一句話企劃 → 單檔 HTML 灰盒")
    ap.add_argument("--idea", required=True, help='一句話企劃，如 "樓梯瀑布躲水桶"')
    ap.add_argument("--mechanic", choices=sorted(GOALS), default="dodge")
    ap.add_argument("--out", required=True, help="輸出 HTML 路徑")
    ap.add_argument("--seconds", type=int, default=30, help="一局秒數（預設 30）")
    a = ap.parse_args(argv)
    if not a.idea.strip():
        ap.error("--idea 不可為空")
    if not 5 <= a.seconds <= 300:
        ap.error("--seconds 需在 5..300")
    out = Path(a.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    doc = render(a.idea.strip(), a.mechanic, a.seconds)
    out.write_text(doc, encoding="utf-8")
    checks = {k: (k in doc) for k in
              ("<canvas", "pointerdown", "touchstart", "score", "結算戰報", "placeholder")}
    print(f"OK greybox idea={a.idea.strip()!r} mechanic={a.mechanic} "
          f"seconds={a.seconds} bytes={len(doc.encode())} out={out}")
    print("checks " + " ".join(f"{k}={'Y' if v else 'N'}" for k, v in checks.items()))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
