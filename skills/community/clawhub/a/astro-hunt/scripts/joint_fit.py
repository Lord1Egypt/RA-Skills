"""Joint batman fit of all transits across sectors/cadences (local quadratic baselines).
Usage: python -I joint_fit.py <raw_dir> <tic> <P> <T0> <teff> <out_png> [glob_filter]
Fits T0, P, k, a/R*, b (circular), quadratic LD fixed by Teff; profile over b; reports rho*."""
import sys, glob, warnings; warnings.filterwarnings('ignore')
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, batman
from scipy.optimize import least_squares
import multisector as ms
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
raw=Path(sys.argv[1]); tic=int(sys.argv[2]); P0=float(sys.argv[3]); T00=float(sys.argv[4]); teff=float(sys.argv[5]); outp=sys.argv[6]
filt=sys.argv[7] if len(sys.argv)>7 else ''
u=[0.30,0.24] if teff>6000 else ([0.36,0.24] if teff>5000 else [0.45,0.2])
segs=[]
seen=set()
for fn in sorted(glob.glob(str(raw/f'*{tic}*'))):
    if filt and filt not in fn: continue
    t,f,kind,sec=ms.load(fn)
    if kind!='PDCSAP' and ('qlp' not in fn): continue
    k=np.isfinite(t)&np.isfinite(f); t,f=t[k],f[k]/np.nanmedian(f[k])
    cad=np.median(np.diff(t))
    n0=np.ceil((t.min()-T00)/P0); n1=np.floor((t.max()-T00)/P0)
    for n in range(int(n0),int(n1)+1):
        tc=T00+n*P0; w=np.abs(t-tc)<0.45
        if w.sum()<15 or (np.abs(t[w]-tc)<0.05).sum()<2: continue
        key=(n, 'qlp' in fn)
        # prefer SPOC/TESS-SPOC PDCSAP; keep QLP only if no PDCSAP for this epoch
        segs.append(dict(n=n,sec=sec,kind=kind,src='qlp' if 'qlp' in fn else 'spoc',t=t[w],f=f[w],cad=cad))
best={}
for s in segs:
    if s['n'] not in best or (best[s['n']]['src']=='qlp' and s['src']=='spoc') or (s['src']==best[s['n']]['src'] and s['cad']<best[s['n']]['cad']): best[s['n']]=s
segs=[best[k] for k in sorted(best)]
print('epochs used:',[(s['n'],s['sec'],s['src'],round(s['cad']*1440,1)) for s in segs])
def lc(t,T0,P,k,aR,b,cad):
    pr=batman.TransitParams(); pr.t0=T0; pr.per=P; pr.rp=k; pr.a=aR; pr.inc=np.degrees(np.arccos(np.clip(b/aR,0,1))); pr.ecc=0; pr.w=90; pr.u=u; pr.limb_dark='quadratic'
    ss=max(1,int(round(cad*1440/2)))
    return batman.TransitModel(pr,t,supersample_factor=ss,exp_time=cad).light_curve(pr)
for s in segs:
    oot=np.abs(s['t']-(T00+s['n']*P0))>0.15; s['sig']=np.std(s['f'][oot]-np.polyval(np.polyfit(s['t'][oot]-s['t'].mean(),s['f'][oot],2),s['t'][oot]-s['t'].mean()))
def resid(p,bfix=None):
    T0,P,k,laR=p[:4]; b=bfix if bfix is not None else p[4]; aR=np.exp(laR); out=[]
    for s in segs:
        m=lc(s['t'],T0,P,k,aR,b,s['cad']); x=s['t']-s['t'].mean()
        A=np.vstack([m,m*x,m*x*x]).T; c,*_=np.linalg.lstsq(A,s['f'],rcond=None)
        out.append((s['f']-A@c)/s['sig'])
    return np.concatenate(out)
prof=[]
for b in np.arange(0,1.15,0.05):
    bestr=None
    for aR0 in (5,10,20,40):
        try:
            r=least_squares(lambda p: resid(p,b),[T00,P0,0.065,np.log(aR0)],bounds=([T00-0.05,P0-0.002,0.01,np.log(1.5)],[T00+0.05,P0+0.002,0.5,np.log(300)]))
            if bestr is None or r.cost<bestr.cost: bestr=r
        except Exception: pass
    prof.append((b,2*bestr.cost,bestr.x))
cmin=min(c for _,c,_ in prof)
G=6.674e-8
for b,c,x in prof:
    aR=np.exp(x[3]); rho=3*np.pi/(G*(x[1]*86400)**2)*aR**3/1.41
    print(f'b={b:.2f} dchi2={c-cmin:6.2f} k={x[2]:.4f} a/R*={aR:6.2f} rho*={rho:.3f} rho_sun')
bb,cc,xx=min(prof,key=lambda z:z[1])
fig,ax=plt.subplots(figsize=(8,5))
for s in segs:
    m=lc(s['t'],*xx[:3],np.exp(xx[3]),bb,s['cad']); x=s['t']-s['t'].mean(); A=np.vstack([m,m*x,m*x*x]).T; c,*_=np.linalg.lstsq(A,s['f'],rcond=None)
    base=c[0]+c[1]*x+c[2]*x*x; ph=(s['t']-xx[0]-s['n']*xx[1])*24
    ax.plot(ph,(s['f']/base-1)*1e3,'.',ms=3,alpha=.6,label=f"S{s['sec']} {s['src']}")
tt=np.linspace(-0.4,0.4,800); ax.plot(tt*24,(lc(tt+xx[0],xx[0],xx[1],xx[2],np.exp(xx[3]),bb,2/1440)-1)*1e3,'k-')
ax.set_xlabel('horas'); ax.set_ylabel('ppt'); ax.legend(fontsize=7); ax.set_title(f'TIC {tic} P={xx[1]:.5f} d, b={bb:.2f}, k={xx[2]:.4f}')
plt.tight_layout(); plt.savefig(outp,dpi=90)
print('best', bb, xx)
