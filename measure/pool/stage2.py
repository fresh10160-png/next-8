"""for each of the 207: the nearest real one-shot, a gentle EQ, a decay, a push"""
import pickle,json,re,sys,numpy as np
from scipy import signal
from multiprocessing import Pool
from feat import *
from stage1 import allow,NM,SPD
P=pickle.load(open('pool.pkl','rb')); CL=np.array([p[1] for p in P]); A=np.load('A.npy',mmap_mode='r'); B=np.load('B.npy',mmap_mode='r')
def target(k):
    t=np.fromfile('../dfit/t%03d.f32'%k,'<f4').astype(float); t=t/np.abs(t).max()
    if NM[str(k)].startswith('Rev'): 
        e=np.where(np.abs(t)>.01)[0][-1]; t=t[:e+1][::-1]
    return t
nb=len(E1); D2=np.zeros((nb-2,nb)); 
for i in range(nb-2): D2[i,i:i+3]=1,-2,1
TT=T1/SR
def near(k):
    t=target(k); a,b=course(t); la,lb=lev(a),lev(b); wa,wb=wt(la),wt(lb); ix=np.where(np.isin(CL,allow(NM[str(k)])))[0]
    a_=A[ix].reshape(-1,len(T1),nb); b_=B[ix].reshape(-1,len(T2),len(E2)); 
    d=a_-la; W=wa/wa.sum(); wb_=W.sum(0)
    # per band offset, pulled to the mean; one slope in time
    best=None
    g=(d*W).sum(1)/(wb_+.004); m=(d*W).sum((1,2))[:,None]; g=m+(g-m)*(wb_/(wb_+.004)); g=np.clip(g-m,-10,10)+m
    r=d-g[:,None,:]; tt=TT[None,:,None]; tc=(tt*W).sum(); s=((r*(tt-tc))*W).sum((1,2))/((tt-tc)**2*W).sum(); s=np.clip(s,0,80)       # candidate rings longer: s>0
    r=r-s[:,None,None]*(tt-tc); e1=np.sqrt((np.clip(r,-25,25)**2*W).sum((1,2)))
    gg=(g-m); eqp=np.sqrt((gg**2*wb_).sum(1)); 
    db=b_-lb; w2=wb/wb.sum(); mb=(db*w2).sum((1,2)); g2=np.stack([np.interp(np.log(E2),np.log(E1),q) for q in gg]); r2=db-mb[:,None,None]-(g2-(g2*w2.sum(0)).sum(1,keepdims=True))[:,None,:]; e2=np.sqrt((np.clip(r2,-25,25)**2*w2).sum((1,2)))
    sp=np.abs(np.tile(SPD,len(ix))); sc=e1+.45*e2+.22*eqp+.10*sp
    o=np.argsort(sc)[:400]; out=[]; seen=set()
    for j in o:
        i=ix[j//len(SPD)]
        if i in seen: continue
        seen.add(i); out.append((float(sc[j]),int(i),float(SPD[j%len(SPD)]),gg[j].copy(),float(s[j])))
        if len(out)>=10: break
    return out,(la,lb,wa/wa.sum(),wb/wb.sum()),t
def eqfir(g,sc):
    f=np.concatenate([[0],E1,[SR/2]]); v=np.concatenate([[g[0]],g,[g[-1]]])*-sc; v=np.clip(v,-10,10); F=np.linspace(0,SR/2,1025); H=10**(np.interp(np.log(np.maximum(F,20)),np.log(np.maximum(f,20)),v)/20)
    L=np.log(H); c=np.fft.irfft(L); n=len(c); c[1:n//2]*=2; c[n//2+1:]=0; return np.fft.irfft(np.exp(np.fft.rfft(c)))[:900]*np.r_[np.ones(700),np.linspace(1,0,200)]
def make(i,sp,g,eq,dc,dr,n=None):
    x=P[i][2].astype(float); 
    if sp: x=signal.resample(x[:int(2.2*SR)],max(64,int(len(x)*2**(-sp/12))))
    if eq: x=signal.fftconvolve(x,eqfir(g,eq))[:len(x)]
    x=x/(np.abs(x).max()+1e-9)
    if dr>0: y=signal.resample_poly(x,2,1); y=np.tanh(y*(1+dr))/np.tanh(1+dr); x=signal.resample_poly(y,1,2)
    if dc: x=x*10**(-dc*np.arange(len(x))/SR/20)
    return x/(np.abs(x).max()+1e-9)
def score(x,T):
    la,lb,wa,wb=T; a,b=course(x); a,b=lev(a)-la,lev(b)-lb; a-=(a*wa).sum(); b-=(b*wb).sum(); return np.sqrt((np.clip(a,-25,25)**2*wa).sum())+.45*np.sqrt((np.clip(b,-25,25)**2*wb).sum())
def job(k):
    c,T,t=near(k); r=np.random.default_rng(k); res=[]
    for sc0,i,sp,g,s in c:
        p=[sp,.8,max(0,s*.8),0.]; f=lambda p:score(make(i,p[0],g,p[1],p[2],p[3]),T)+.10*abs(p[0])+.35*p[1]+.12*p[3]; b=f(p)
        for it in range(26):
            q=[p[0]+r.normal()*1.2*(r.random()<.6),np.clip(p[1]+r.normal()*.25*(r.random()<.5),0,1.2),max(0,p[2]+r.normal()*8*(r.random()<.6)),np.clip(p[3]+r.normal()*.8*(r.random()<.4),0,3.5)]; q[0]=np.clip(q[0],-7,7); v=f(q)
            if v<b: b,p=v,q
        res.append((b,i,p,g))
    res.sort(key=lambda z:z[0]); return k,res[:5]
if __name__=='__main__':
    ks=[int(a) for a in sys.argv[1:]] or list(range(1,208))
    with Pool(2) as po: R=po.map(job,ks,chunksize=2)
    pickle.dump(R,open('s2.pkl','wb'))
    for k,res in R: b,i,p,g=res[0]; print('%3d %-9s %4.1f  %+.1f eq%.1f dc%3.0f dr%.1f %s'%(k,NM[str(k)],b,p[0],p[1],p[2],p[3],P[i][0][-80:]))
    print('median',np.median([r[1][0][0] for r in R]))
