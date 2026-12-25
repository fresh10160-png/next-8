"""each part heard alone and set to its place"""
import os,sys,json,numpy as np; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__))]
import patterns as P,render as R
from scipy import signal
def kw(x): b,a=signal.butter(2,60/22050,'high'); y=signal.lfilter(b,a,x,axis=0); b,a=signal.butter(1,1600/22050,'high'); return y+.58*signal.lfilter(b,a,y,axis=0)
def lk(x): e=(kw(x)**2).sum(1); c=np.r_[0,np.cumsum(e)]; q=((c[17640:]-c[:-17640])/17640)[::4410]; q=q[q>q.max()*.03]; return -.7+10*np.log10(q.mean()+1e-12)
f=os.path.dirname(os.path.abspath(__file__))+'/levels.json'; LV={p.n:[1.,1.,1.,1.,1.,1.,1.,1.] for p in P.P}
for it in range(3):
    json.dump(LV,open(f,'w')); assert not os.system(f'{sys.executable} '+os.path.dirname(os.path.abspath(__file__))+'/patterns.py >/dev/null'); R.so='/tmp/n8lv%d.so'%it; R.build(); L=R.L()
    for i,p in enumerate(P.P):
        for k,g in enumerate(P.GOAL[p.n]):
            y,_=L.song(i,p.bars*240/p.bpm,255&~(1<<k),0.); d=g-lk(y); LV[p.n][k]=round(LV[p.n][k]*10**(d/20),3)
json.dump(LV,open(f,'w')); os.system(f'{sys.executable} '+os.path.dirname(os.path.abspath(__file__))+'/patterns.py'); print(LV)
