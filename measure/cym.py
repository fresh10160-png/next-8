"""cymbals anew: a public-domain recording whose grain is like the original's, then its bands led to die as the original's do. Full rate, no crushing, no shortening."""
import sys,os,glob,pickle,numpy as np,soundfile as sf
from scipy import signal
from multiprocessing import Pool
r=44100; T='./dl/tdm/machines/'; N3='RolandMC303/rolandmc303-'
TG={'CH909':(T+'RolandTR909/rolandtr909-hh/hh01.wav','hatc hato'),'OH909':(T+'RolandTR909/rolandtr909-oh/oh03.wav','hato crash'),'CR909':(T+'RolandTR909/rolandtr909-cr/cr01.wav','crash'),'RD909':(T+'RolandTR909/rolandtr909-rd/rd01.wav','ride crash'),
 '606ch':(T+N3+'hh/606ch.wav','hatc hato'),'707ch':(T+N3+'hh/707ch.wav','hatc hato'),'78ch':(T+N3+'hh/78ch.wav','hatc hato'),'Realch1':(T+N3+'hh/Realch1.wav','hatc hato'),'Roomch':(T+N3+'hh/Roomch.wav','hatc hato'),
 '707oh':(T+N3+'oh/707oh.wav','hato crash'),'78oh':(T+N3+'oh/78oh.wav','hato crash'),'Realoh1':(T+N3+'oh/Realoh1.wav','hato crash'),'Roomoh':(T+N3+'oh/Roomoh.wav','hato crash'),'Ridecymb':(T+N3+'rd/Ridecymb.wav','ride crash'),
 'Tambouri':(T+N3+'tb/Tambouri.wav','tamb sleigh'),'Shaketam':(T+N3+'tb/Shaketam.wav','tamb sleigh shaker'),'78tamb':(T+N3+'tb/78tamb.wav','tamb sleigh hatc'),'Cabasaup':(T+N3+'sh/Cabasaup.wav','shaker'),'Shaker':(T+N3+'sh/Shaker.wav','shaker'),'Maracas':(T+N3+'sh/Maracas.wav','shaker')}
def rd(f):
    x,q=sf.read(f); x=x.mean(1) if x.ndim>1 else x
    if q!=r: x=signal.resample_poly(x,r,q)
    x=x/np.abs(x).max(); i=int(np.argmax(np.abs(x)>.03)); return x[max(0,i-8):][:int(2.2*r)]
W=512; H=128; F=np.fft.rfftfreq(W,1/r); ED=300*2**(np.arange(0,19)/3.); ED=ED[ED<19000]; BM=np.stack([np.interp(np.log2(np.maximum(F,40)),np.log2([c/1.26,c,c*1.26]),[0,1,0]) for c in ED]); BM/=np.maximum(BM.sum(1,keepdims=True),1e-9); hw=np.hanning(W)
def bands(x,n):
    x=np.r_[np.zeros(W//2),x,np.zeros(W)]; n=min(n,(len(x)-W)//H); S=np.stack([np.abs(np.fft.rfft(x[i*H:i*H+W]*hw))**2 for i in range(n)]); return S@BM.T
def grain(x):                                      # how lumpy the spectrum is inside each octave, and how lumpy the sound in time: a ringing metal, or sand
    o=[]
    for a in (0,.05):
        s=x[int(a*r):int(a*r)+4096]
        if len(s)<2500 or np.abs(s).max()<3e-3: o+= [np.nan]*4; continue
        P=np.abs(np.fft.rfft(s*np.hanning(len(s)),8192))**2; f=np.fft.rfftfreq(8192,1/r)
        for lo in (1200,2400,4800,9600): q=P[(f>=lo)&(f<min(2*lo,18000))]; o.append(10*np.log10(q.mean()/np.exp(np.log(q+1e-15).mean())))
    return np.array(o)
def lead(x,t):                                     # x's bands brought to t's, gently: at most 14 dB, smooth over time and frequency
    n=min((len(t))//H-1,(len(x))//H); Bt=bands(t,n); Bx=bands(x,n); fl=Bt.max()*10**-6.2; G=5*np.log10((Bt+fl)/(Bx+fl)); 
    G=signal.savgol_filter(G,5,1,axis=0,mode='nearest') if len(G)>8 else G; g0=np.median(G[:4],0); m=(G*Bt).sum()/Bt.sum(); G=np.clip(G-m,-16,14)
    y=np.r_[np.zeros(W//2),x,np.zeros(W)]; o=np.zeros(len(y)); K=(len(y)-W)//H; lf=np.log2(np.maximum(F,40)); le=np.log2(ED); sl=np.minimum(0,np.polyfit(np.arange(min(12,len(G))),G[-min(12,len(G)):].mean(1),1)[0]) if len(G)>4 else 0
    for i in range(K):
        q=G[min(i,len(G)-1)]+(sl*max(0,i-len(G)+1) if i>=len(G) else 0); o[i*H:i*H+W]+=np.fft.irfft(np.fft.rfft(y[i*H:i*H+W]*np.sqrt(hw))*10**(np.interp(lf,le,np.maximum(q,-60))/20))*np.sqrt(hw)
    o=o[W//2:W//2+len(x)]; return o/np.abs(o).max(),np.sqrt((np.clip(g0-g0.mean(),-30,30)**2).mean())
def dist(x,t):
    n=len(t)//H-1; a,b=bands(x,n),bands(t,n); k=min(len(a),len(b)); a,b=a[:k],b[:k]; fl=b.max()*10**-5.; la,lb=10*np.log10(a+fl),10*np.log10(b+fl); w=np.clip((lb-lb.max()+50)/50,.02,1); d=la-lb; d-=(d*w).sum()/w.sum(); return np.sqrt((w*d*d).sum()/w.sum())
P=None
def job(n):
    f,cl=TG[n]; t=rd(f); gt=grain(t); c=[]; cl=cl.split(); ln=len(t)/r
    for i,(nm,k,x) in enumerate(P):
        if k not in cl or 'circuit' in nm and k!='hatc' and k!='hato': continue
        x=x.astype(float)
        if len(x)<.5*len(t) and k!='shaker': continue
        S=np.abs(np.fft.rfft(x[:8192],8192))**2; fq=np.fft.rfftfreq(8192,1/r)
        if S[fq>15500].sum()/S.sum()<2e-4: continue                  # a recording that ends at 15 kHz sounds like a telephone
        for sp in (-3,0,3) if k!='shaker' else (0,):
            y=signal.resample_poly(x,int(round(1000*2**(-sp/12))),1000) if sp else x; gx=grain(y); q=np.nanmean(np.abs(gx-gt)) if np.isfinite(gx-gt).any() else 3.; c.append((dist(y,t)+1.6*q,i,sp,q))
    c.sort(); best=None; seen=set(); R=[]
    for s,i,sp,q in c[:60]:
        if i in seen or len(seen)>=14: continue
        seen.add(i); x=P[i][2].astype(float); y=signal.resample_poly(x,int(round(1000*2**(-sp/12))),1000) if sp else x; z,g0=lead(y,t); gz=grain(z); q2=np.nanmean(np.abs(gz-gt)) if np.isfinite(gz-gt).any() else 3.; e=dist(z,t)+1.6*q2+.10*g0+(0 if 'circuit' not in P[i][0] else .8); R.append((e,dist(z,t),q2,g0,P[i][0],sp,z))
    R.sort(key=lambda a:a[0]); return n,R[:3],t
if __name__=='__main__':
    P=[p for p in pickle.load(open('pool/pool.pkl','rb')) if p[1] in ('hatc','hato','crash','ride','tamb','sleigh','shaker')]; print(len(P),'candidates',flush=True); O={}
    with Pool(2) as po:
        for n,R,t in po.imap_unordered(job,sys.argv[1:] or list(TG)): O[n]=(R,t); print('%-9s %.2fs '%(n,len(t)/r),' || '.join('bands %.1f grain %.1f eq %.0f %+d %s'%(q[1],q[2],q[3],q[5],q[4][-52:]) for q in R[:2]),flush=True)
    pickle.dump(O,open('./cym.pkl','wb')); print('done')
