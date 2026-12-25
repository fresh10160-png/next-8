"""the waves: cycles of analog circuits worked out harmonic by harmonic, cut below half the rate, three tables to the octave -> dsp/waves.c
(the sampled ones: rom.py)"""
import numpy as np
B=4096*4; t=np.arange(B)/B
def spec(x): X=np.fft.rfft(x)/B*2; X[0]=0; return X
def hpass(X,f0,fc): h=np.arange(len(X))*f0; return X*(1j*h/fc)/(1+1j*h/fc)          # coupling capacitors tilt a wave, that is half of an old synth's shape
def lpass(X,f0,fc): h=np.arange(len(X))*f0; return X/(1+1j*h/fc)
saw=1-2*t; duty=lambda w:np.where(t<w,1.,-1.)
C={}
C['SAWA']=lpass(hpass(spec(saw+.10*np.sin(2*np.pi*t)),110,18),110,15000)                       # full, a little round
x=np.exp(-t*2.2); x=(x-x.min())/(x.max()-x.min())*2-1; C['SAWB']=hpass(spec(x),65,42)           # bent: a capacitor's own curve, thin below
C['SQUA']=lpass(hpass(spec(duty(.5)),110,14),110,14000)
u=np.where(t<.47,1.,-1.)*(.62+.38*np.exp(-((t%.5))*7)); C['SQUB']=hpass(spec(u),65,60)           # sagging after each edge, not quite half
C['P25']=hpass(spec(duty(.24)),110,12); C['TRI']=lpass(spec(2*np.abs(2*((t+.25)%1)-1)-1+.06*duty(.5)),110,9000); C['SIN']=spec(np.sin(2*np.pi*t))
C['ORG']=sum(a*spec(np.sin(2*np.pi*h*t+p)) for h,a,p in ((1,1,0),(2,.8,1),(3,.55,2),(4,.35,.5),(6,.28,2.2),(8,.2,1.1)))
F=[32.703*2**(k/3) for k in range(25)]; H=[min(int(16500/(f*2**(1/6))),255) for f in F]; N=[max(64,int(2**np.ceil(np.log2(4*h)))) for h in H]
C.pop('ORG')
# the digital ones: few overtones, so little room. A voice's formants stay where they are whatever the note: each table has its own
FX={}
def few(n,a,top): X=np.zeros(B//2+1,complex); [X.__setitem__(h,v*np.exp(1j*(h*h*.7+h*.3))) for h,v in a.items() if h<=top]; C[n]=X; DIG[n]=top
DIG={}
few('ORG',{1:1,2:.75,3:.5,4:.33,6:.24,8:.18},8)
few('KEY',{h:(1/h**1.05)*abs(np.sin(np.pi*h/7.3))*(1.6 if h==2 else 1)/(1+(h/9)**2) for h in range(1,33)},32)
from scipy.special import jv
few('FMB',{h:abs(sum(jv(k,2.1)*(1 if 1+k==h else -1 if 1+k==-h else 0) for k in range(-40,41))) for h in range(1,17)},16)
few('FMM',{h:abs(sum(jv(k,1.7)*(1 if 1+7*k==h else -1 if 1+7*k==-h else 0) for k in range(-9,10))) for h in range(1,58)},57)
few('DIG',{h:[1,.2,.7,.1,.6,.55,.1,.45,.05,.4,.36,.08,.3,.28,.05,.25][(h-1)%16]/(1+h/18) for h in range(1,49)},48)
for n,fo in (('VOA',((730,1,90),(1090,.6,110),(2440,.22,160),(3300,.12,220))),('VOO',((380,1,70),(840,.35,100),(2300,.10,160),(3200,.05,220)))):
    FX[n]=lambda f,h,fo=fo:sum(g/(1+((f*h-c)/(w*1.7))**2) for c,g,w in fo)+.06/h
    C[n]=np.zeros(B//2+1,complex); DIG[n]=40
o=['/* SPDX-License-Identifier: MPL-2.0 */','/* made by tools/waves.py */','#include "n8.h"']; tot=0
TOP={'TRI':96,'SIN':1,**DIG}                          # what lies over these is under -80 dB: tables as long as the wave needs, no longer
TAB={}; NN={}
for n,X in C.items():
    full=np.fft.irfft(np.r_[X[:300],np.zeros(1025-300)])*1024; g=.72/max(1e-9,np.abs(full).max())*(1.12 if n in('SAWA','SAWB') else 1.)
    if n=='SIN': g=.8
    seen={}; TAB[n]=[]; NN[n]=[]
    for k,h in enumerate(H):
        if n in FX: X=np.zeros(B//2+1,complex); [X.__setitem__(j,FX[n](F[k-k%2]*1.12,j)*np.exp(1j*(j*j*.7+j*.3))) for j in range(1,41)]; y=np.fft.irfft(np.r_[X[:300],np.zeros(725)])*1024; g=.30/np.sqrt((y**2).mean())
        h=min(h,TOP.get(n,9999)); m=256 if n=='SIN' else max(64,int(2**np.ceil(np.log2(4*h)))); key=(h,m) if n not in FX else k//2
        if key not in seen:
            Y=np.zeros(m//2+1,complex); q=min(h,m//2-1); w=np.ones(q+1); e=max(1,q//6); w[-e:]*=.5+.5*np.cos(np.linspace(0,np.pi*.8,e)) if q>8 else 1; Y[:q+1]=X[:q+1]*w; y=np.fft.irfft(Y)*m/2*g; y=np.clip(np.round(y*26000),-32767,32767).astype(int); tot+=2*(m+3)
            seen[key]=k; o.append('static const int16_t %s_%d[%d] = {%s};'%(n,k,m+3,','.join(map(str,np.r_[y[-1],y,y[:2]]))))
        TAB[n].append('%s_%d'%(n,seen[key])); NN[n].append(m)
o.append('const uint16_t CYC_N[NCYC][25] = {%s};'%', '.join('{'+','.join(map(str,NN[n]))+'}' for n in C))
o.append('const int16_t *const CYC[NCYC][25] = {%s};'%', '.join('{'+', '.join(TAB[n])+'}' for n in C))
open('dsp/waves.c','w').write('\n'.join(o)+'\n'); print(sum(int(x.split('[')[1].split(']')[0]) for x in o if x.startswith('static const int16_t'))*2,'bytes',N)
