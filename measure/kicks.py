"""kicks: the circuits' numbers searched until their bands move as the original's do"""
import sys; sys.path[:0]=['.']
import drums as DD, numpy as np, pickle
from multiprocessing import Pool
S=DD.S; import models as M
R={'bd99':(M.bd99,dict(f=(38,75),amt=(.3,7),tp=(.006,.09),d=(.08,.9),shape=(0,1),click=(0,1.4),snap=(.001,.012))),
 'bd88':(M.bd88,dict(f=(38,85),d=(.12,1.6),tone=(0,.9),bend=(0,4))),
 'sweep':(M.sweep,dict(a=(80,1200),b=(36,90),tp=(.004,.12),d=(.1,1.),fm=(0,1.5),fr=(.5,3)))}
def post(x,dr,lpf,cl):                        # pushed, darkened, and a knock
    if dr>.05: x=M.sat(x,1+dr*3)
    n=len(x); t=np.arange(n)/44100; r=np.random.default_rng(3).standard_normal(n); x=x+cl*.35*np.exp(-t/.003)*M.bp(r,900,5000,1)
    x=M.lp(x,lpf,1); return M.norm(x)
def job(k):
    t=DD.target(k); a,b=S.course(t); la,lb=S.lev(a),S.lev(b); wa,wb=S.wt(la),S.wt(lb); T=(la,lb,wa/wa.sum(),wb/wb.sum()); best=None; rng=np.random.default_rng(k)
    for n,(fn,rg) in R.items():
        ks=list(rg); lo=np.array([rg[q][0] for q in ks]+[0,200,0.]); hi=np.array([rg[q][1] for q in ks]+[1.6,14000,1.]); lg=np.array([q in('f','tp','d','snap','a','b') for q in ks]+[0,1,0],bool)
        l2=np.where(lg,np.log(lo+1e-9),lo); h2=np.where(lg,np.log(hi),hi)
        def mk(u): v=l2+u*(h2-l2); v=np.where(lg,np.exp(v),v); return post(fn(**dict(zip(ks,v)),ln=min(1.4,max(.3,len(t)/44100+.1))),*v[len(ks):]),v
        f=lambda u:S.score(mk(u)[0],T); P=rng.random((22,len(lo))); E=np.array([f(u) for u in P])
        for g in range(900):
            i=rng.integers(22); a_,b_,c_=P[rng.integers(22,size=3)]; q=np.clip(np.where(rng.random(len(lo))<.8,P[E.argmin()]*.4+a_*.6+.6*(b_-c_)+rng.normal(0,.012,len(lo)),P[i]),0,1); e=f(q)
            if e<E[i]: P[i],E[i]=q,e
        u=P[E.argmin()]
        if best is None or E.min()<best[0]: x,v=mk(u); best=(float(E.min()),n,dict(zip(ks+['drive','lp','knock'],v.round(4).tolist())),x.astype('f4'),t.astype('f4'))
    return k,best
if __name__=='__main__':
    ks=[int(k) for k,n in DD.NM.items() if DD.CLS[n]=='kick']; O=pickle.load(open('./drums.pkl','rb')); N={}
    with Pool(2) as po:
        for k,b in po.imap_unordered(job,ks): n=DD.NM[str(k)]; N[n]=b; print('%-9s was %4.1f now %4.1f %s %s'%(n,O[n][0],b[0],b[1],b[2]),flush=True)
    pickle.dump(N,open('./kicks.pkl','wb')); print('done')
