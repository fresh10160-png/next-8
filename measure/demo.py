import sys; sys.path[:0]=['../app/tools']
import render as R,numpy as np,ctypes as C,soundfile as sf,patterns as P,subprocess
R.build(); L=C.CDLL(R.so); r=44100
def play(i,bars,mute=0,tail=1.6):
    s=int(bars*240/P.P[i].bpm*r); n=(s+int(tail*r))//32*32; o=np.zeros((n,2),'f4'); L.demo(i,o.ctypes.data_as(C.c_void_p),n,s-64,mute,C.c_float(3.)); k=int(.7*r); o[-k:]*=np.linspace(1,0,k)[:,None]**2; return o
sil=np.zeros((int(.35*r),2),'f4'); out=[]; t=0; idx=[]
def add(n,x):
    global t; idx.append((n,round(t/r,1))); out.extend([x,sil]); t+=len(x)+len(sil)
add('house',play(0,8)); add('trance',play(1,8)); add('trip hop',play(2,8))
g=lambda x,p=.8:x*min(6.,p/np.abs(x).max())
add('drums alone',g(play(0,8,254)[int(2*240/124*r):int(5*240/124*r)])); add('bass alone',g(play(0,8,253)[int(2*240/124*r):int(4*240/124*r)])); add('pad alone',g(play(2,8,251)[:int(2.5*240/84*r)])); add('acid alone',g(play(1,8,247)[int(3*240/142*r):int(8*240/142*r)]))
x=np.vstack(out); x[np.isnan(x)]=0; print(idx,len(x)/r,np.abs(x).max()); sf.write('/tmp/demo.wav',x*.98,r)
subprocess.run(['ffmpeg','-v','error','-y','-i','/tmp/demo.wav','-b:a','256k','-metadata','title=NEXT-8 sound test','./out/NEXT-8 sound test.mp3'],check=True)
