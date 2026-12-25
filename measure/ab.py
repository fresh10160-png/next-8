import sys; sys.path[:0]=['.','../app/tools']
import numpy as np,ctypes as C,soundfile as sf,subprocess,render as R,patterns as P
R.so='/tmp/n8ab.so'; R.build(); N=C.CDLL(R.so); A=C.CDLL('/tmp/n8_old.so'); r=44100
def hit(L,n,v,s): o=np.zeros(int(s*r)//32*32,'f4'); L.hit(n,v,o.ctypes.data_as(C.c_void_p),len(o)); return o
def row(L,seq):       # sixteenths at 124
    st=60/124/4; o=np.zeros(int((len(seq)*st+1.3)*r)); 
    for i,q in enumerate(seq):
        if not q: continue
        n,v=q; h=hit(L,n,v,1.25); a=int(i*st*r)
        if n in (42,46,75,79,44): o[a:a+400]*=np.linspace(1,0,400); o[a+400:]=0
        o[a:a+len(h)]+=h
    return np.stack([o,o],1)*1.1
c=(42,118);d=(42,80);O=(46,112)
S={'909':[c,d,O,d,c,d,O,d,c,d,O,d,c,d,O,O],'acoustic':[(75,118),(75,80),(75,105),(75,80),(75,118),(75,80),(79,112),0,(75,118),(75,80),(75,105),(75,80),(75,118),(75,80),(79,112),0],'crash+ride':[(49,118)]+[0]*7+[(51,110),0,(51,85),0,(51,110),0,(51,85),0]}
def play(L,i,b0,b1,mute=0,tail=1.4):
    b=240/P.P[i].bpm; n=int((b1*b+tail)*r)//32*32; o=np.zeros((n,2),'f4'); L.demo(i,o.ctypes.data_as(C.c_void_p),n,int(b1*b*r)-64,mute,C.c_float(3.)); o=o[int(b0*b*r):]; k=int(.6*r); o[-k:]*=np.linspace(1,0,k)[:,None]**2; return o
sil=np.zeros((int(.3*r),2)); out=[]; idx=[]; t=0
def add(n,x):
    global t; idx.append((n,'%d:%02d'%(t/r//60,t/r%60))); out.extend([x,sil]); t+=len(x)+len(sil)
for k,s in S.items(): add(k+' old',row(A,s)); add(k+' new',row(N,s))
add('house drums old',play(A,0,4,6,254)); add('house drums new',play(N,0,4,6,254)); add('house new',play(N,0,2,8)); add('trance new',play(N,1,2,8))
x=np.vstack(out); print(idx,len(x)/r,np.abs(x).max(),np.isnan(x).any()); x*=.97/np.abs(x).max(); sf.write('/tmp/ab.wav',x,r)
subprocess.run(['ffmpeg','-v','error','-y','-i','/tmp/ab.wav','-b:a','320k','-metadata','title=NEXT-8 cymbals old and new','./out/NEXT-8 cymbals old and new.mp3'],check=True)
