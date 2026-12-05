"""Per-eclipse mid-times for an EB from all available LCs; fits a Gaussian dip to each event.
Usage: python -I eb_times.py <tic> <t_ref_A> <P_guess> <dt_AB> <raw_dir>"""
import sys, glob, warnings; warnings.filterwarnings('ignore')
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from scipy.optimize import curve_fit
import multisector as ms
tic=int(sys.argv[1]); tA=float(sys.argv[2]); P=float(sys.argv[3]); dAB=float(sys.argv[4]); raw=Path(sys.argv[5])
files=sorted(glob.glob(str(raw/f'*{tic:016d}*'))+glob.glob(str(raw/f'*{tic}*')))
files=sorted(set(files))
def g(t,t0,d,s,c,m): return c+m*(t-t0)-d*np.exp(-0.5*((t-t0)/s)**2)
rows=[]
for fn in files:
    t,f,kind,sec=ms.load(fn)
    if 'qlp' in fn and sec>90: continue  # QLP SAP-only late sectors noisy
    k=np.isfinite(t)&np.isfinite(f); t,f=t[k],f[k]; f=f/np.nanmedian(f)
    for lab,t0 in (('A',tA),('B',tA+dAB)):
        n0=np.ceil((t.min()-0.3-t0)/P); n1=np.floor((t.max()+0.3-t0)/P)
        for n in range(int(n0),int(n1)+1):
            tc=t0+n*P; w=np.abs(t-tc)<0.5
            if w.sum()<20: continue
            win=np.abs(t[w]-tc)<0.12
            if win.sum()<3: continue
            try:
                p,cv=curve_fit(g,t[w],f[w],p0=[tc,0.008,0.04,1,0],maxfev=20000)
                e=np.sqrt(np.diag(cv))
                if p[1]<0.002 or not (0.01<abs(p[2])<0.15) or e[0]>0.02: continue
                res=f[w]-g(t[w],*p); e0=e[0]*max(1,np.std(res)/np.sqrt(np.mean(res**2)))
                rows.append((lab,int(n),sec,kind,'qlp' if 'qlp' in fn else 'spoc',p[0],e0,p[1],abs(p[2])*24*2.355))
            except Exception: pass
rows.sort(key=lambda r:r[5])
for r in rows: print(f'{r[0]} n={r[1]:4d} S{r[2]:<4} {r[4]:5s} {r[3]:7s} t={r[5]:.5f}±{r[6]*1440:.1f}min depth={r[7]*1e3:.2f}ppt fwhm={r[8]:.2f}h')
np.save(f'/tmp/eb_{tic}.npy',np.array([(0 if r[0]=='A' else 1,r[1],r[5],r[6],r[7]) for r in rows]))
for lab in (0,1):
    R=np.array([(r[1],r[5],r[6]) for r in rows if (r[0]=='A')==(lab==0)])
    # dedupe same epoch: prefer smaller error
    d={}
    for n,tt,ee in R:
        if n not in d or ee<d[n][1]: d[n]=(tt,ee)
    n=np.array(sorted(d)); tt=np.array([d[k][0] for k in n]); ee=np.array([d[k][1] for k in n])
    A=np.vstack([np.ones_like(n),n]).T/ee[:,None]; sol,*_=np.linalg.lstsq(A,tt/ee,rcond=None)
    cov=np.linalg.inv(A.T@A); res=tt-(sol[0]+sol[1]*n)
    print(f"{'AB'[lab]}: N={len(n)} T0={sol[0]:.5f}±{np.sqrt(cov[0,0]):.5f} P={sol[1]:.6f}±{np.sqrt(cov[1,1]):.6f} rms O-C={np.std(res)*1440:.1f}min chi2r={np.sum((res/ee)**2)/max(1,len(n)-2):.2f}")
