import numpy as np
SR=44100; N=int(1.4*SR)//64*64
def bands(W,ED):
    F=np.fft.rfftfreq(W,1/SR); r=np.log(ED[1]/ED[0]); B=np.stack([np.clip(1-np.abs(np.log(np.maximum(F,15)/c))/r,0,1) for c in ED])
    for i in range(len(ED)):
        if B[i].sum()<.6: B[i]=0; B[i,np.argmin(np.abs(F-ED[i]))]=1
    return (B/B.sum(1,keepdims=True)).astype('f4')
W1=1024; T1=np.unique(np.round(np.geomspace(1,N/64,34)).astype(int))*64-64; E1=np.geomspace(35,17000,24); B1=bands(2048,E1); H1=np.hanning(W1).astype('f4'); H1a=np.where(np.arange(W1)<W1//2,1,np.hanning(W1)).astype('f4')
W2=256; T2=np.arange(0,14)*132; E2=np.geomspace(200,15000,9); B2=bands(256,E2); H2=np.hanning(W2).astype('f4'); H2a=np.where(np.arange(W2)<W2//2,1,np.hanning(W2)).astype('f4')
def course(x):
    x=np.concatenate([x[:N],np.zeros(max(0,N-len(x))+W1)]).astype('f4')
    f=np.stack([x[s:s+W1] for s in T1])*H1; f[0]=x[:W1]*H1a; a=(np.abs(np.fft.rfft(f,2048,axis=1))**2).astype('f4')@B1.T
    g=np.stack([x[s:s+W2] for s in T2])*H2; g[0]=x[:W2]*H2a; b=(np.abs(np.fft.rfft(g,axis=1))**2).astype('f4')@B2.T
    return a,b
def lev(e,fl=-52): m=e.max()+1e-20; return (10*np.log10(e/m+10**(fl/10))).astype('f4')
def wt(l,fl=-52): m=l.max(); return np.clip((l-m-fl)/-fl,0,1)**1.4+.02
