"""the kits: one-shots (public-domain recordings, circuits worked out here) -> dsp/drums.c"""
import sys,os,json,numpy as np,soundfile as sf
D=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[D]
from adpcm import encode
from scipy import signal
import models as M
from fractions import Fraction
SR=44100; LOUD=json.load(open(D+'/loud.json'))      # shots/: every sound as it goes in, where from: shots/SOURCES.tsv. loud.json: how loud each cymbal is set
def shot(n): return sf.read(D+'/shots/%s.wav'%n)[0]
def got(n): return shot(n) if n not in LOUD else None           # a cymbal comes later, whole
M.rng=np.random.default_rng(5)
S={}   # name: sound, rate, seconds, level, pan, reverb, choke, decay
def put(n,x,rate,sec,lev,pan=0,rev=12,choke=0,dec=0): S[n]=(None if x is None else M.fade(M.norm(np.asarray(x,float)),sec),rate,lev,pan,rev,choke,dec)
put('BD909',M.norm(M.sat(M.bd99(f=55,amt=2.7,tp=.030,d=.40,shape=.62,click=.42,ln=.7,snap=.004),1.25)),22050,.50,112,0,3)
put('BD808',M.bd88(f=47,d=1.25,tone=.35,bend=1.3,ln=1.4),16000,1.0,112,0,3)
for n,l,s in (('606bd1',104,.26),('Drybd1',112,.22),('Drybd3',112,.35),('Elecbd',108,.2),('Distbd1',96,.3),('Junglebd',108,.22),('Cavebd',108,.26)): put(n,got(n),22050,s,l,0,4)
put('SD909',M.sd99(f=192,tone=.6,snap=.95,d=.17,dn=.24),32000,.26,84,0,16)
for n,l,s in (('Rapsd',88,.26),('80809sd',86,.3),('Drysd1',86,.34),('Jnglesd1',84,.25),('Clipsd2',84,.2),('Tightsd',84,.16),('Hypersd2',84,.36)): put(n,got(n),32000,s,l,0,18)
put('CP909',M.clap(1150,1.45,.0104,.26,3,.4),32000,.28,82,6,26)
for n,l,s in (('Hc2clap',82,.27),('Rapclap1',82,.14),('707clap',82,.18)): put(n,got(n),32000,s,l,6,24)
put('CH909',None,44100,.08,60,10,4,1); put('OH909',None,32000,.34,56,10,6,1)
for n,l,s,c in (('606ch',52,.09,1),('707ch',56,.07,1),('78ch',50,.14,1),('Realch1',54,.09,1),('Roomch',56,.2,1),('707oh',52,.32,1),('78oh',48,.36,1),('Realoh1',54,.8,1),('Roomoh',52,.42,1)): put(n,got(n),44100 if s<.15 else 32000,s,l,12,6,c)
for n,l,s,p in (('Rimshot',62,.1,-10),('Tinyrim2',58,.12,-10),('Tambouri',50,.3,-26),('Shaketam',46,.28,-26),('78tamb',46,.2,26),('Cabasaup',44,.16,30),('Shaker',46,.08,30),('Maracas',44,.14,-30),('Hicongas',62,.17,-24),('Locongao',66,.34,24),('Hibongoo',58,.13,-30),('Lobongoo',60,.22,-18),('Cowbell',46,.16,20),('78cowbel',46,.1,20),('Ridecymb',46,.8,-14)): put(n,got(n),44100 if s<.1 else 32000 if s<.6 else 22050,s,l,p,12)
CY=['606ch','707ch','707oh','78ch','78tamb','CH909','CR909','Cabasaup','Maracas','OH909','RD909','Realch1','Realoh1','Shaker','Shaketam','Tambouri']
def loud(x):
    b,a=signal.butter(2,60/22050,'high'); y=signal.lfilter(b,a,x); b,a=signal.butter(1,1600/22050,'high'); y=y+.58*signal.lfilter(b,a,y); e=np.convolve(y**2,np.ones(1323)/1323)[::100]; return np.sqrt(e.max())
put('CRASH',None,32000,1.0,58,-8,14)
LV={}; S['RD909']=S['Ridecymb']
for n in CY:                                    # the cymbals: whole, at the full rate; as loud as the ones they replace
    k='CRASH' if n=='CR909' else n; x=shot('cym-'+n); o,ro,lev,pan,rev,ch,dec=S[k]; y=M.hp(np.asarray(x,float),240); e=np.sqrt(np.convolve(y**2,np.ones(441)/441,'same')); q=np.where(e>e.max()*10**(-46/20))[0][-1]+1; sec=min(q/44100,1.45 if k=='CRASH' else 1.3 if k in('RD909','Realoh1') else .75); y=M.norm(M.fade(y,sec,ms=min(60,sec*250)))
    LV[k]=.80*LOUD[k]/loud(y); S[k]=(y,44100,lev,pan,rev,ch,0)
for n in ('78oh','Roomoh','Ridecymb','Roomch','Hypersd2'): S.pop(n)
out=['/* SPDX-License-Identifier: MPL-2.0 */','/* made by tools/drums.py */','#include "n8.h"']; rows=[]; names=list(S); tot=0
for n in names:
    x,r,lev,pan,rev,ch,dec=S[n]; f=Fraction(r,SR).limit_denominator(1000); y=signal.resample_poly(x,f.numerator,f.denominator,window=('kaiser',7.)); y=y/np.abs(y).max()*.98; y[-24:]*=np.linspace(1,0,24); y=y[:len(y)//2*2]
    if n in LV or n in('SD909','Rapsd','80809sd','Drysd1','Jnglesd1','Clipsd2','Tightsd','Hypersd2','CP909','Hc2clap','Rapclap1','707clap','Rimshot','Tinyrim2'): a=np.minimum(127,np.round(127/8*np.log2(1+255*np.abs(y)))).astype(int); b=a|((y<0)*128); z=(2**(a*8/127)-1)/255*np.where(y<0,-1,1); snr=10*np.log10((y**2).sum()/((z-y)**2).sum()); ix=255
    else: c,ix,snr=encode(y); b=c[0::2]|(c[1::2]<<4)
    tot+=len(b); i=len(rows); out.append('static const uint8_t D%d[%d] = {%s};   /* %s */'%(i,len(b),','.join(map(str,b)),n)); hat=n in('CH909','OH909','606ch','707ch','78ch','Realch1','Roomch','707oh','78oh','Realoh1','Roomoh','Tambouri','Shaketam','78tamb','Cabasaup','Shaker','Maracas','Ridecymb','RD909','CRASH'); snr_=n in('SD909','Rapsd','80809sd','Drysd1','Jnglesd1','Clipsd2','Tightsd','Hypersd2','CP909','Hc2clap','Rapclap1','707clap','Rimshot','Tinyrim2'); lev=int(min(255,lev*(2.5 if hat else 1.55 if snr_ else 1.25 if n[:2] not in('BD','60','Dr','El','Di','Ju','Ca') else 1.))); lev=int(round(min(255,lev*LV.get(n,1.)*(.56 if n=='CRASH' else 1.)))); pan=int(pan*1.4); rows.append('{D%d, %d, %d, %d, 0, %d, %d, %d, %d, %d}'%(i,len(y),r,ix,pan,lev,rev,ch,dec)); print('%-9s %6d snr %.0f'%(n,len(b),snr),end='  ')
# notes from 36, the same places in every kit
def kit(m): k=[255]*61; [k.__setitem__(n-36,names.index(v)) for n,v in m.items() if v in names]; return k
A={36:'BD909',37:'Rimshot',38:'SD909',39:'CP909',40:'Rapsd',41:'Locongao',42:'CH909',43:'Hicongas',44:'707ch',45:'Lobongoo',46:'OH909',47:'Hibongoo',48:'Cabasaup',49:'CRASH',50:'Shaker',51:'RD909',52:'Tambouri',53:'Cowbell',54:'78tamb',55:'Maracas',
   56:'BD808',57:'Drybd1',58:'Drybd3',59:'Distbd1',60:'606bd1',61:'Junglebd',62:'Cavebd',63:'Elecbd',64:'80809sd',65:'Drysd1',66:'Jnglesd1',67:'Clipsd2',68:'Tightsd',69:'Hypersd2',70:'Hc2clap',71:'Rapclap1',72:'707clap',73:'606ch',74:'78ch',75:'Realch1',76:'Roomch',77:'707oh',78:'78oh',79:'Realoh1',80:'Roomoh',81:'Tinyrim2',82:'Shaketam',83:'78cowbel',84:'Ridecymb'}
out.append('const drm_t DRM[] = {%s};'%',\n    '.join(rows)); k=kit(A); out.append('const uint8_t KIT[2][61] = {{%s}, {%s}};'%(','.join(map(str,k)),','.join(map(str,k)))); open(D+'/../dsp/drums.c','w').write('\n'.join(out)+'\n'); print('\n',tot,'bytes')
