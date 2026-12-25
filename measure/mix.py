import sys; sys.path[:0]=['../app/tools']
import render as R,numpy as np,soundfile as sf
from scipy import signal
R.build(); L=R.L(); import patterns as P
def kw(x):
    b,a=signal.butter(2,60/22050,'high'); y=signal.lfilter(b,a,x,axis=0); b,a=signal.butter(1,1600/22050,'high'); return y+.58*signal.lfilter(b,a,y,axis=0)
def lk(x): y=kw(x); e=(y**2).sum(1); c=np.r_[0,np.cumsum(e)]; q=((c[17640:]-c[:-17640])/17640)[::4410]; q=q[q>q.max()*.03]; return -.7+10*np.log10(q.mean()+1e-12) if len(q) else -99
def bands(x): m=x.mean(1); S=0; n=8192
for i,p in enumerate(P.P):
    sec=p.bars*4*60/p.bpm; x,v=L.song(i,sec+1.5); sf.write('/tmp/s%d.wav'%i,x,44100); o=[]
    for k in range(4):
        if k and not p.tone[k]: continue
        y,_=L.song(i,sec,255&~(1<<k)); o.append((k,round(lk(y),1),round(float(np.abs(y).max()),2)))
    m=x.mean(1); F,S=signal.welch(m,44100,nperseg=8192); b=[10*np.log10(S[(F>=a)&(F<c)].sum()+1e-15) for a,c in ((25,60),(60,120),(120,250),(250,500),(500,1000),(1000,2000),(2000,4000),(4000,8000),(8000,16000))]
    print(p.n,'LUFS %.1f'%lk(x),'peak %.2f'%np.abs(x).max(),'voices',v,'parts',o,'bands',[round(q-max(b)) for q in b])
for f in ('B-09 House Pattern 1','B-26 House Pattern 18','A-30 Trance Pattern 2','A-45 Trance Pattern 17','C-21 Trip Hop Pattern 3','C-25 Trip Hop Pattern 7'):
    x,r=sf.read('./ref/mp3/'+f+'.wav'); m=x.mean(1); F,S=signal.welch(m,44100,nperseg=8192); b=[10*np.log10(S[(F>=a)&(F<c)].sum()+1e-15) for a,c in ((25,60),(60,120),(120,250),(250,500),(500,1000),(1000,2000),(2000,4000),(4000,8000),(8000,16000))]; print('   orig',f,'LUFS %.1f'%lk(x),[round(q-max(b)) for q in b],'width %.2f'%(np.std(x[:,0]-x[:,1])/np.std(m)/2))
