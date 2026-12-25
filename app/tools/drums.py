"""the kits: one-shots (public-domain recordings, circuits worked out here) -> dsp/drums.c"""
import sys,os,json,numpy as np,soundfile as sf
D=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[D]
from adpcm import encode
from scipy import signal,ndimage
import models as M
from fractions import Fraction
SR=44100; LOUD=json.load(open(D+'/loud.json'))      # shots/: every sound as it goes in, where from: shots/SOURCES.tsv. loud.json: how loud each cymbal is set
def shot(n): return sf.read(D+'/shots/%s.wav'%n)[0]
def got(n): return shot(n) if n not in LOUD else None           # a cymbal comes later, whole
M.rng=np.random.default_rng(5)
S={}   # name: sound, rate, seconds, level, pan, reverb, choke, decay
def put(n,x,rate,sec,lev,pan=0,rev=12,choke=0,dec=0): S[n]=(None if x is None else M.fade(M.norm(np.asarray(x,float)),sec),rate,lev,pan,rev,choke,dec)
put('k_club',M.norm(M.sat(M.bd99(f=55,amt=2.7,tp=.030,d=.40,shape=.62,click=.42,ln=.7,snap=.004),1.25)),22050,.50,112,0,3)
put('k_boom',M.bd88(f=47,d=1.25,tone=.35,bend=1.3,ln=1.4),16000,1.0,112,0,3)
for n,l,s in (('k_small',104,.26),('k_dry',112,.22),('k_wood',112,.35),('k_elec',108,.2),('k_dirt',96,.3),('k_break',108,.22),('k_cave',108,.26)): put(n,got(n),22050,s,l,0,4)
put('s_club',M.sd99(f=192,tone=.6,snap=.95,d=.17,dn=.24),32000,.26,84,0,16)
for n,l,s in (('s_fat',88,.26),('s_snap',86,.3),('s_dry',86,.34),('s_break',84,.25),('s_clip',84,.2),('s_tight',84,.16),('s_hyper',84,.36)): put(n,got(n),32000,s,l,0,18)
put('c_club',M.clap(1150,1.45,.0104,.26,3,.4),32000,.28,82,6,26)
for n,l,s in (('c_hard',82,.27),('c_short',82,.14),('c_box',82,.18)): put(n,got(n),32000,s,l,6,24)
put('h_club',None,44100,.08,60,10,4,1); put('o_club',None,32000,.34,56,10,6,1)
for n,l,s,c in (('h_thin',52,.09,1),('h_box',56,.07,1),('h_old',50,.14,1),('h_real',54,.09,1),('h_room',56,.2,1),('o_box',52,.32,1),('o_old',48,.36,1),('o_real',54,.8,1),('o_room',52,.42,1)): put(n,got(n),44100 if s<.15 else 32000,s,l,12,6,c)
for n,l,s,p in (('r_shot',62,.1,-10),('r_tiny',58,.12,-10),('tamb',50,.3,-26),('tamb_shake',46,.28,-26),('tamb_old',46,.2,26),('cabasa',44,.16,30),('shaker',46,.08,30),('maracas',44,.14,-30),('conga_hi',62,.17,-24),('conga_lo',66,.34,24),('bongo_hi',58,.13,-30),('bongo_lo',60,.22,-18),('cowbell',46,.16,20),('cowbell_old',46,.1,20),('ride_',46,.8,-14)): put(n,got(n),44100 if s<.1 else 32000 if s<.6 else 22050,s,l,p,12)
CY=['h_thin','h_box','o_box','h_old','tamb_old','h_club','crash_','cabasa','maracas','o_club','ride','h_real','o_real','shaker','tamb_shake','tamb']
def loud(x):
    b,a=signal.butter(2,60/22050,'high'); y=signal.lfilter(b,a,x); b,a=signal.butter(1,1600/22050,'high'); y=y+.58*signal.lfilter(b,a,y); e=np.convolve(y**2,np.ones(1323)/1323)[::100]; return np.sqrt(e.max())
put('crash',None,32000,1.0,58,-8,14)
LV={}; S['ride']=S['ride_']
# the cymbals made softer: single partials that stand over their neighbours are drawn down to them and a little noise of the same shape is laid
# between (that is the difference between a clang and a hiss), the clang's own band and the very top are lowered. name: noise, dip at Hz, dB
SOFT={'crash':(.38,3900,-5),'ride':(.34,4600,-5),'o_club':(.30,3200,-4),'o_box':(.30,3000,-3),'o_real':(.36,5200,-4),'h_club':(.22,2600,-2),'h_thin':(.25,5000,-2),'h_box':(.28,5800,-3),'h_old':(0,7500,0),'h_real':(.28,2000,-3),'tamb':(.18,9800,-4),'tamb_shake':(.18,9800,-4),'cabasa':(.1,8000,-2),'shaker':(.1,3500,-2),'maracas':(.1,5000,-1)}
# and quieter, by the owner's ear (25 December): dB under where the measured ones stood; a shorter crash
DOWN={'h_club':-1.,'h_box':-2.7,'h_thin':-1.5,'h_old':-3.9,'o_club':-4.6,'o_real':.5,'crash':-3.,'ride':-5.5,'tamb':-4.4,'tamb_shake':-4.,'cabasa':-5.5,'shaker':-1.,'maracas':-2.}
def soften(x,mix,f0,db,seed=9):
    r=np.random.default_rng(seed); y=np.r_[np.zeros(2048),x,np.zeros(4096)]
    for n,over in ((2048,1.9),(4096,2.2),(1024,2.0)):       # long rings first, then what is left of them
        f,t,X=signal.stft(y,SR,nperseg=n,noverlap=n*3//4); m=np.abs(X); k=max(9,int(900/(SR/n)))|1; q=np.maximum(ndimage.median_filter(m,size=(k,1),mode='nearest'),1e-9); g=np.minimum(1,over*q/np.maximum(m,1e-12)); Y=X*g
        if n==1024: Y=(1-mix)*Y+mix*1.2*q*r.rayleigh(.8,q.shape)*np.exp(1j*r.uniform(0,2*np.pi,q.shape))
        z=signal.istft(Y,SR,nperseg=n,noverlap=n*3//4)[1][:len(y)]; z=np.r_[z,np.zeros(len(y)-len(z))]
        h=np.clip((np.arange(len(y))-2048-120)/500,0,1); y=y*(1-h)+z*h       # the stroke itself stays
    y=y[2048:2048+len(x)]
    if db: y=M.rbj(y,'pk',f0,db,.7)
    return M.rbj(y,'hs',11500,-3,.6)
for n in CY:                                    # the cymbals: whole, at the full rate; as loud as the ones they replace
    k='crash' if n=='crash_' else n; x=shot('cym-'+n.rstrip('_')); o,ro,lev,pan,rev,ch,dec=S[k]; y=M.hp(np.asarray(x,float),240); y=soften(y,*SOFT[k]) if k in SOFT and SOFT[k][0] else y; y=M.hp(y,480) if k=='crash' else y; e=np.sqrt(np.convolve(y**2,np.ones(441)/441,'same')); q=np.where(e>e.max()*10**(-46/20))[0][-1]+1; sec=min(q/44100,1.45 if k=='crash' else 1.3 if k=='ride' else .80 if k=='o_real' else .75); y=M.norm(M.fade(y,sec,ms=min(60,sec*250)))
    y=y*np.exp(-np.arange(len(y))/SR/(.8 if k=='crash' else 1.5 if k=='ride' else 9.)); LV[k]=.80*LOUD[k]/loud(y)*10**(DOWN.get(k,0)/20); S[k]=(y,44100,lev,pan,min(rev,5),ch,0)
for n in ('o_old','o_room','ride_','h_room','s_hyper','tamb_old'): S.pop(n)
# toms, struck things and hits, all worked out here
t=M.T; F=M.FS; saw=lambda f,T:sum(np.sin(2*np.pi*f*h*T)/h for h in range(1,int(9000/f)))
def hit(notes,d,cut,ln=.5,cl=.3,det=6):                                          # a chord struck once: saws a little apart through a falling low-pass
    T=np.arange(int(ln*SR))/SR; x=sum(saw(440*2**((n-69+c/100)/12),T+i*.003+c*.0007) for i,n in enumerate(notes) for c in (-det,det)); e=np.exp(-T/(d/3.5)); a=M.lp(x,cut,2); b=M.lp(x,cut/5,2); m=np.exp(-T/(d/6)); y=(a*m+b*(1-m))*e*np.minimum(1,T/.0015); n=M.hp(M.rng.standard_normal(len(T)),900)*np.exp(-T/.012); return M.norm(np.tanh(1.6*(M.norm(y)+cl*M.norm(n))))
put('t_club',M.tom(118,d=.42,b=.62,nl=.2,ln=.5,tp=.04),16000,.42,96,0,14)
put('t_boom',M.ping(112,.50,k=.05,ln=.5,b=.35,r=1.52),11025,.45,92,0,14)
put('t_elec',M.simm(100,.40),16000,.36,92,0,12)
put('clave',M.ping(2450,.07,k=.12,ln=.09,b=.02,r=2.6),22050,.08,58,14,20)
put('tri',M.ping(4180,.55,k=.7,ln=.45,b=0,r=1.633),22050,.42,40,-24,20)
put('zap',M.sweep(5200,70,.028,.24,.24,'sin',1.4,2.),22050,.2,72,0,16)
put('blip',M.ping(1500,.05,k=.1,ln=.07,b=1.6,r=2.),22050,.06,56,0,10)
def scr():
    T=np.arange(int(.2*SR))/SR; v=np.sin(np.pi*np.minimum(1,T/.09))*(T<.09)+1.35*np.sin(np.pi*np.clip((T-.095)/.1,0,1))*(T>.095); p=np.cumsum(260*(.25+v))/SR; x=np.sign(np.sin(2*np.pi*p))*.5+np.sin(2*np.pi*p*3.1)+M.rng.standard_normal(len(T))*.6; return M.norm(M.hp(M.lp(x*v,4800,2),380)*(v>.02))
put('scratch',scr(),22050,.2,70,10,10)
put('h_minor',hit((48,60,63,67,70),.45,5200),22050,.45,84,0,24)
put('h_fifth',hit((36,48,55,60,67,72),.5,3800,cl=.7,det=9),22050,.5,86,0,26)
# our own: metal, noise, shells and sines of ours in the outline that the instrument's hit has (tools/outline.py), at 32 kHz as its waves are.
# own.json: rate, bits, level, matched to the one it replaces
OWN=json.load(open(D+'/own.json')); LVL={}
for n,(r,b,l) in OWN.items(): _,_,_,pan,rev,ch,dec=S[n]; S[n]=(shot('own-'+n),r,l,pan,rev,ch,0); LVL[n]=b; LV.pop(n,0)
out=['/* SPDX-License-Identifier: MPL-2.0 */','/* made by tools/drums.py */','#include "n8.h"']; rows=[]; names=list(S); tot=0
for n in names:
    x,r,lev,pan,rev,ch,dec=S[n]; f=Fraction(r,SR).limit_denominator(1000); y=signal.resample_poly(x,f.numerator,f.denominator,window=('kaiser',7.)); y=y/np.abs(y).max()*.98; y[-24:]*=np.linspace(1,0,24); y=y[:len(y)//2*2]
    if LVL.get(n)==8 or n not in LVL and (n in LV or n in('tri','scratch','s_club','s_fat','s_snap','s_dry','s_break','s_clip','s_tight','s_hyper','c_club','c_hard','c_short','c_box','r_shot','r_tiny')): a=np.minimum(127,np.round(127/8*np.log2(1+255*np.abs(y)))).astype(int); b=a|((y<0)*128); z=(2**(a*8/127)-1)/255*np.where(y<0,-1,1); snr=10*np.log10((y**2).sum()/((z-y)**2).sum()); ix=255
    else: c,ix,snr=encode(y); b=c[0::2]|(c[1::2]<<4)
    tot+=len(b); i=len(rows); out.append('static const uint8_t D%d[%d] = {%s};   /* %s */'%(i,len(b),','.join(map(str,b)),n)); hat=n in('h_club','o_club','h_thin','h_box','h_old','h_real','h_room','o_box','o_old','o_real','o_room','tamb','tamb_shake','tamb_old','cabasa','shaker','maracas','ride_','ride','crash'); snr_=n in('s_club','s_fat','s_snap','s_dry','s_break','s_clip','s_tight','s_hyper','c_club','c_hard','c_short','c_box','r_shot','r_tiny'); own=lev; lev=int(min(255,lev*(2.5 if hat else 1.55 if snr_ else 1.25 if n[:2] not in('BD','60','Dr','El','Di','Ju','Ca') else 1.))); lev=int(round(min(255,lev*LV.get(n,1.)*(.56 if n=='crash' else 1.)))); lev=own if n in LVL else lev; pan=int(pan*1.4); rows.append('{D%d, %d, %d, %d, 0, %d, %d, %d, %d, %d}'%(i,len(y),r,ix,pan,lev,rev,ch,dec)); print('%-9s %6d snr %.0f'%(n,len(b),snr),end='  ')
out.append('const drm_t DRM[] = {%s};'%',\n    '.join(rows)); open(D+'/../dsp/drums.c','w').write('\n'.join(out)+'\n'); json.dump(names,open(D+'/drums.json','w')); print('\n',tot,'bytes')
