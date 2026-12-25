"""sounds and patterns of our own -> dsp/patterns.c"""
import numpy as np,json,os
FL='w0 w1 s0 s1 c0 c1 l0 l1 p0 p1 cut res key fenv fa fd fs fr slope aa ad as_ ar vcut vamp lrate ldel lpit lcut lamp porta mono rev cho lev'.split()
def tone(**k): d=dict.fromkeys(FL,0.); d.update(l0=1,cut=8,fs=1,as_=1,lrate=1,lev=1,ar=.05,fd=.3,ad=.3,fr=.1); assert set(k)<=set(FL),set(k)-set(FL); d.update(k); return d
SAWA,SAWB,SQUA,SQUB,P25,TRI,SIN,STR,PWM,AIR=range(10)
B=dict(zip(FL,map(float,json.load(open(os.path.dirname(os.path.abspath(__file__))+'/bass.json')))))      # numbers found by the search: the level of each overtone of the original's house bass
TN={
 'BASS_A':dict(B,vcut=1.2,vamp=.5,rev=0,mono=1,lev=1.),
 'ROLL':tone(w0=SAWA,w1=SQUA,s1=-12,l0=.75,l1=.55,c1=5,cut=3.7,res=.22,fenv=2.6,fd=.16,fs=.05,ad=.35,as_=.55,ar=.03,vcut=2.,vamp=.5,mono=1,lev=.85),
 'ACID':tone(w0=SAWB,cut=4.6,res=.80,fenv=2.3,fd=.17,fs=0.,ad=.45,as_=.3,ar=.02,vcut=2.6,vamp=.55,porta=.045,mono=2,rev=.34,lev=.62,key=.2),
 'SUB':tone(w0=SIN,w1=TRI,l0=.9,l1=.45,cut=4.4,fenv=1.,fd=.2,fs=.2,ad=.9,as_=.75,ar=.07,vamp=.4,mono=2,porta=.05,lev=1.0),
 'STRPAD':tone(w0=STR,w1=STR,c0=-5,c1=6,p0=-.55,p1=.55,l0=.6,l1=.6,cut=7.2,res=.08,fenv=.9,fa=.8,fd=1.6,fs=.5,fr=.8,aa=.32,ad=1.,as_=.9,ar=.9,vamp=.3,lrate=.23,lcut=.28,rev=.38,cho=.6,lev=.40,key=.3),
 'SWEEP':tone(w0=PWM,w1=STR,s1=0,c0=-4,c1=7,p0=-.6,p1=.6,l0=.7,l1=.45,cut=5.9,res=.40,fenv=1.6,fa=1.2,fd=2.4,fs=.3,fr=1.,aa=.25,ad=1.,as_=.9,ar=1.1,vamp=.3,lrate=.31,lcut=.35,rev=.30,cho=.65,lev=.44,key=.3),
 'WARM':tone(w0=PWM,w1=AIR,c0=0,c1=3,p0=-.4,p1=.4,l0=.7,l1=.55,cut=6.5,res=.05,fenv=.5,fa=.5,fd=1.5,fs=.5,aa=.18,ad=1.,as_=.88,ar=.8,vamp=.3,lrate=4.6,ldel=.6,lpit=5,rev=.45,cho=.5,lev=.50,key=.4),
 'STAB':tone(w0=SAWA,w1=P25,c0=-6,c1=6,p0=-.35,p1=.35,l0=.6,l1=.5,cut=5.9,res=.22,fenv=2.9,fd=.22,fs=.05,ad=.30,as_=0.,ar=.12,vcut=1.4,vamp=.5,rev=.42,cho=.25,lev=.42,key=.4),
}
S16=24; P=[]
class Pat:
    def __init__(s,name,bpm,bars,shuf=50): s.n,s.bpm,s.bars,s.sh=name,bpm,bars,shuf; s.ev=[]; s.mv=[]; s.tone=[None]*8; s.lev=[1.]*8; s.pan=[0.]*8; s.fx=None
    def t(s,st): i=int(st); return st*S16+(S16*(s.sh-50)/25 if i&1 else 0)
    def add(s,p,st,n,v=100,l=1.): s.ev.append((int(round(s.t(st))),p,int(n),int(v),max(1,int(round(l*S16)))))
    def dr(s,n,row,bars=None,vel=None):          # x loud, o softer, . a ghost
        for b in bars if bars is not None else range(s.bars):
            for i,c in enumerate(row):
                if c in 'xo.': s.add(0,b*16+i,n,{'x':118,'o':92,'.':58}[c] if vel is None else vel)
    def knob(s,p,q,a,b,v0,v1,curve=1.):          # bars a..b
        N=int((b-a)*32)
        for i in range(N): s.mv.append((int((a+(b-a)*i/N)*384),p,q,v0+(v1-v0)*(i/N)**curve))
    def level(s,p,v,b=0): s.mv.append((b*384,p,4,v))
CUT,RES,ENV,LFO,LEV,REV,CHO=range(7)
# ---- house, 124
p=Pat('HOUSE',124,8,54); P.append(p)
p.dr(36,'x...x...x...x...'); p.dr(39,'....x.......x...'.replace('.',' '),range(2,8)); p.dr(46,'  x   x   x   x ',range(1,8),88)
p.dr(42,'.o .o. .. .o.. .',range(1,8)); p.dr(48,'  .  . o  .  . o',range(4,8)); p.dr(37,'   o  .   o    .',range(4,8)); p.dr(38,'             . o',[3,7]); p.dr(45,'       .  o     ',[5,7]); p.dr(47,'          .  .  ',[5,7]); p.dr(49,'x',[4])
bl=[(0,33,1.5),(3,33,.8),(6,36,1.2),(8,33,.8),(10,31,1.5),(13,33,.7),(14,28,1.3)]; b2=[(0,29,1.5),(3,29,.8),(6,33,1.2),(8,29,.8),(10,31,1.5),(13,28,.7),(14,28,1.3)]
for b in range(2,8):
    for s,n,l in (bl if b%4 in(0,1) else b2): p.add(1,b*16+s,n,112 if s in(0,10) else 92,l)
CH=[[57,60,64,67,71],[57,60,64,67,71],[53,57,60,64,67],[52,55,59,62,66]]
for b in range(0,8,1):
    for n in CH[b%4] if b%4!=1 else []: p.add(2,b*16,n,96,31 if b%4==0 else 15.5)
    if b>=4:
        for s,v in ((2.98,96),(6.,78),(10.98,100),(14.,70)):
            for n in CH[b%4][1:]: p.add(3,b*16+round(s),n+0,v,1.4)
p.tone[1:4]=['BASS_A','STRPAD','STAB']; p.lev[:4]=[1.,.80,.60,.50]; p.fx=(0,1.5,.45,.55,0,.6,.7,.8); p.knob(2,CUT,0,2,-1.4,0); p.knob(3,CUT,4,8,-1.0,.7)
# ---- trance, 142
p=Pat('TRANCE',142,8,50); P.append(p)
p.dr(36,'x   x   x   x   '); p.dr(46,'  x   x   x   x ',range(2,8),92); p.dr(42,'xo.oxo.oxo.oxo.o'.replace('x','o').replace('o','o'),range(0,8),70); p.dr(39,'    x       x   ',range(4,8)); p.dr(52,'. o . o . o . o ',range(4,8),64); p.dr(38,'        . o oox',[3]); p.dr(38,'        ooooxxxx',[7]); p.dr(49,'x',[4])
rt=[33,33,29,31]
for b in range(8):
    for s in range(16):
        if s%4: p.add(1,b*16+s,rt[b//2%4]+(12 if s in(7,15) else 0),{1:84,2:112,3:92}[s%4],.72)
ac=[(0,45,1,0),(1,45,.6,0),(2,57,1.1,1),(3,48,.6,0),(5,45,.6,0),(6,52,1.1,1),(7,55,.7,0),(9,45,.6,1),(10,57,1.1,0),(11,56,.6,0),(12,45,.6,0),(14,48,1.1,1),(15,43,.7,0)]
for b in range(2,8):
    d=rt[b//2%4]-33
    for s,n,l,a in ac: p.add(3,b*16+s,n+(d if n%12 in (9,4) else d),122 if a else 88,l)
T=[[57,60,64,69],[57,60,65,69],[53,57,60,65],[55,59,62,67]]
for b in range(0,8,2):
    for n in T[[0,0,2,3][b//2]]: p.add(2,b*16,n+0,96,31.5); 
p.tone[1:4]=['ROLL','SWEEP','ACID']; p.lev[:4]=[1.,.72,.55,.52]; p.pan[3]=.12; p.fx=(2,.75,.48,.55,1,.16,.75,.55); p.knob(3,CUT,2,8,-1.6,1.9); p.knob(3,RES,2,8,-.1,.10); p.knob(1,CUT,0,4,-.5,.5); p.knob(2,CUT,0,8,-.3,1.4)
# ---- trip hop, 84
p=Pat('TRIP HOP',84,8,61); P.append(p)
p.dr(57,'x      x  x     ',range(0,8,2)); p.dr(57,'x  .   x  xo    ',range(1,8,2)); p.dr(40,'    x       x   '); p.dr(40,'       .     . .',[1,3,5,7],46); p.dr(44,'o.o.o.o.o.o.o.o ',range(8)); p.dr(77,'              o ',[1,3,5,7]); p.dr(82,'  .   .   .   . ',range(4,8)); p.dr(43,'     .    o     ',range(4,8)); p.dr(41,'           o  o ',[5,7]); p.dr(81,'      o         ',[2,6])
sb=[[(0,33,5),(7,33,1.5),(10,36,2),(14,31,1.8)],[(0,29,6),(7,29,1.5),(10,33,3),(14,28,1.8)]]
for b in range(8):
    for s,n,l in sb[b%2]: p.add(1,b*16+s,n,108,l)
C2=[[57,60,64,67,71],[53,57,60,64,69],[57,60,64,67,72],[52,56,59,62,67]]
for b in range(8):
    for i,n in enumerate(C2[b%4]): p.add(2,b*16,n,92,15.6)
p.tone[1:4]=['SUB','WARM',None]; p.lev[:4]=[1.,.78,.62,0]; p.fx=(0,2.1,.35,.6,0,.45,.8,.7); p.knob(2,CUT,0,4,-1.,.3); p.knob(2,CUT,4,8,.3,-.4)
def c(v): s='%.4g'%v; return s+('f' if '.' in s or 'e' in s else '.0f')
GOAL={'HOUSE':[-13.5,-20.,-19.5,-20.],'TRANCE':[-13.5,-20.,-20.,-18.],'TRIP HOP':[-13.5,-19.5,-18.5]}      # how loud each part stands alone, LUFS
def emit():
    o=['/* SPDX-License-Identifier: MPL-2.0 */','/* made by tools/patterns.py */','#include "n8.h"','extern const pat_t PATS[]; extern const uint32_t NPATS;']
    for n,t in TN.items():
        v=[t[f] for f in FL]; o.append('static const tone_t T_%s = {{%s}, {%s}, {%s}, {%s}, {%s}, %s};'%(n,*[c(v[2*i])+', '+c(v[2*i+1]) for i in range(5)],', '.join(map(c,v[10:]))))
    r=[]
    for i,p in enumerate(P):
        p.ev.sort(); p.mv.sort(key=lambda z:z[0]); o.append('static const ev_t E%d[] = {%s};'%(i,', '.join('{%d, %d, %d, %d, %d}'%e for e in p.ev))); o.append('static const mv_t M%d[] = {%s};'%(i,', '.join('{%d, %d, %d, %s}'%(a,b,q,c(v)) for a,b,q,v in p.mv)))
        r.append('{"%s", %s, %d, %d, %d, E%d, M%d, {%s}, {%s}, {%s}, %d, %d, %s, %d}'%(p.n,c(p.bpm),p.bars*384,len(p.ev),len(p.mv),i,i,', '.join('&T_'+t if t else '0' for t in p.tone),', '.join(map(c,p.lev)),', '.join(map(c,p.pan)),p.fx[0],p.fx[4],', '.join(map(c,p.fx[1:4]+p.fx[5:8])),p.sh))
    o.append('const pat_t PATS[] = {%s};\nconst uint32_t NPATS = %d;'%(',\n    '.join(r),len(P))); open('dsp/patterns.c','w').write('\n'.join(o)+'\n'); print([len(p.ev) for p in P])
if __name__=='__main__':
    import json,os,sys
    f=os.path.dirname(os.path.abspath(__file__))+'/levels.json'; LV=json.load(open(f)) if os.path.exists(f) else {}
    for p in P:
        if p.n in LV: p.lev=LV[p.n]
    emit()
