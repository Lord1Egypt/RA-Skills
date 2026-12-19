"""Create a self-contained, real SQLite operation fixture; no external service."""
import argparse, sqlite3
from pathlib import Path
import studio as v
from PIL import Image,ImageDraw

def table(title,lines,hl=None):
    im=Image.new('RGB',(960,400),'#102e37'); d=ImageDraw.Draw(im);d.text((38,25),title,font=v.font(29),fill='#a6dfc4');d.line((38,76,915,76),fill='#57716e',width=2)
    for i,line in enumerate(lines):d.text((45,96+47*i),line,font=v.font(29),fill='#ffe59a' if i==hl else '#ecf3ed')
    return im

def build(path):
    out=v.fresh(path);db=sqlite3.connect(':memory:');db.execute('create table arrivals(seq integer primary key, code text not null)');rows=['A17','B04','A17','C21','B04'];db.executemany('insert into arrivals(code) values (?)',[(x,) for x in rows]);before=db.execute('select seq,code from arrivals order by seq').fetchall();logs=[]; db.set_trace_callback(logs.append);actual=db.execute('SELECT code, MIN(seq) FROM arrivals GROUP BY code ORDER BY MIN(seq)').fetchall();db.close(); assert [x[0] for x in actual]==['A17','B04','C21']; v.write(out/'trace.json',{'input':before,'statement':logs,'output':actual});
    tab=table('INPUT     /     ARRIVALS',[f'{n:02}     {code}' for n,code in before]);tab.save(out/'input.png');res=table('OUTPUT     /     UNIQUE IDs',[f'{i:02}     {row[0]}' for i,row in enumerate(actual,1)]);res.save(out/'result.png');
    # Reconstruct the actual trace into a short readable clip. Explicitly not live UI footage.
    cells=[table('QUERY     /     SQLite',['SELECT code, MIN(seq)','FROM arrivals','GROUP BY code','ORDER BY MIN(seq)'],i) for i in range(4)]; enc=v.subprocess.Popen(v.ff(['-f','rawvideo','-pix_fmt','rgb24','-s','960x400','-r','25','-i','pipe:0','-an','-c:v','libx264','-pix_fmt','yuv420p',out/'trace.mp4']),stdin=v.subprocess.PIPE)
    for k in range(125):enc.stdin.write(cells[min(3,k//30)].tobytes())
    enc.stdin.close();v.need(enc.wait()==0,'Cannot make fixture video'); brief=Path(__file__).resolve().parents[1]/'assets'/'example_asset.txt';(out/'brief.txt').write_bytes(brief.read_bytes()); assets={k:{'file':p,'usage':'usable','origin':o,'sample':'arrival-01','sha256':v.digest(out/p)} for k,p,o in [('in','input.png','actual-output'),('op','trace.mp4','actual-output'),('out','result.png','actual-output'),('log','trace.json','source'),('brief','brief.txt','source')]}
    def shot(i,role,kind,a,title,lbl,text,where):return dict(id=f'S{i}',role=role,kind=kind,asset=a,title=title,label=lbl,seconds=4.4,cues=[[0,4.32,text]],evidence=[{'asset':'log','where':where}])
    shots=[shot(1,'input','image','in','Five records, two repeats','Input list / synthetic records','Which IDs appear more than once?','input'),shot(2,'operation','video','op','Group records by identifier','SQLite / replay of the executed query','Group the IDs. Keep the first-seen order.','statement[0]'),shot(3,'result','image','out','Three IDs in their original order','Actual result / same input','A17, B04, C21. One of each.','output')];
    # Tall composition reframes the data, excluding empty right margin, not the actual fields.
    for s in shots:s['crop']={'tall':[0,0,.70,1]}
    m=dict(schema=1,intent='demo',title='Remove duplicate identifiers',description='An illustrated replay of an actual SQLite query on synthetic records.',audience='operations staff',brand='DATA LAB / QUERY EXAMPLE',fps=25,sound_mode='caption-led',cover_shot=2,assets=assets,shots=shots);v.write(out/'project.json',m);print(out/'project.json')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);build(p.parse_args().out)
