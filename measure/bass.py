import numpy as np,ctypes as C,soundfile as sf,pickle,sys
from multiprocessing import Pool
L=C.CDLL('/tmp/n8a.so'); r=44100
FL='w0 w1 s0 s1 c0 c1 l0 l1 p0 p1 cut res key fenv fa fd fs fr slope aa ad as_ ar vcut vamp lrate ldel lpit lcut lamp porta mono rev cho lev'.split()
def tone(**k): d=dict.fromkeys(FL,0.); d.update(l0=1,cut=8,fs=1,as_=1,lrate=1,lev=1,ar=.05,fd=.3,ad=.3,fr=.1); d.update(k); return np.array([d[f] for f in FL],'f4')
def note(t,n,g,sec,v=110): o=np.zeros(int(sec*r)//32*32,'f4'); L.one(t.ctypes.data_as(C.c_void_p),C.c_float(n),C.c_float(g),C.c_float(v),o.ctypes.data_as(C.c_void_p),len(o)); return o.astype(float)
x,_=sf.read('./ref/mp3/F-14 House Bass Line.wav'); x=x.mean(1); a=int(.516*r); e=np.abs(x[a:a+3000]); a+=int(np.argmax(e>.1*e.max())); T=x[a:a+int(.44*r)]
def feats(y,f=55.):
    o=[]
    for t0,ln in ((0.,.045),(.03,.075),(.06,.075),(.128,.05)):
        s=y[int(t0*r):int((t0+ln)*r)]; n=1<<15; S=np.abs(np.fft.rfft(s*np.hanning(len(s)),n))*2/len(s); F=np.fft.rfftfreq(n,1/r)
        o.append([20*np.log10(np.sqrt((S[(F>f*(h-.5))&(F<f*(h+.5))]**2).mean())+2e-6) for h in list(range(1,17))+[20,25,31,40]])
    return np.array(o),np.array([20*np.log10(np.sqrt((y[int(t*r):int((t+.018)*r)]**2).mean())+3e-4) for t in np.arange(0,.4,.02)])
TF,TE=feats(T)
W=np.array([1.6,1.5,1.3,1.2]+[1]*12+[.7]*4)*np.clip((TF-TF.max()+72)/60,.05,1)
def cost(y): f,e=feats(y); d=f-TF; g=(d*W).sum()/W.sum(); d=d-g; ee=e-TE; ee=ee-ee[1:6].mean(); return np.sqrt((W*np.clip(d,-20,20)**2).sum()/W.sum())+.35*np.sqrt((np.clip(ee,-15,15)**2).mean()),g
P=[('l1',0,1),('cut',2,8),('res',0,.8),('fenv',0,5),('fd',.01,.6),('fs',0,1),('ad',.02,1.),('as_',.3,1),('ar',.004,.12),('c1',-14,14),('rev',0,.5)]
def job(a):
    w0,w1,s1,sl,seed=a; g=np.random.default_rng(seed); mk=lambda u:tone(w0=w0,w1=w1,s1=s1,slope=sl,mono=1,**{n:lo+q*(hi-lo) for (n,lo,hi),q in zip(P,u)}); f=lambda u:cost(note(mk(u),33,.133,.44))[0]
    X=g.random((18,len(P))); E=np.array([f(u) for u in X])
    for _ in range(650):
        i=g.integers(18); p,q,s=X[g.integers(18,size=3)]; y=np.clip(np.where(g.random(len(P))<.75,.5*X[E.argmin()]+.5*p+.6*(q-s)+g.normal(0,.015,len(P)),X[i]),0,1); e=f(y)
        if e<E[i]: X[i],E[i]=y,e
    return E.min(),a,mk(X[E.argmin()])
if __name__=='__main__':
    J=[(w0,w1,s,sl,1) for w0 in (0,1,2,3,5,6) for w1,s in ((0,0),(2,0),(6,0),(0,12),(5,0),(2,12)) for sl in (0,1) if (w0,0)!=(w1,s) and not(w0==6 and w1==6)]
    with Pool(2) as po: R=sorted(po.map(job,J,chunksize=2),key=lambda z:z[0])
    for e,a,t in R[:8]: print('%.2f'%e,a,{f:round(float(v),3) for f,v in zip(FL,t) if v})
    pickle.dump(R[:8],open('./bass.pkl','wb')); y=note(R[0][2],33,.133,.44); f,_=feats(y); g=cost(y)[1]
    for i in range(4): print('orig',' '.join('%d'%v for v in TF[i])); print('ours',' '.join('%d'%v for v in f[i]-g))
