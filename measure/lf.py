import sys; sys.path[:0]=['.','../app/tools']
import cymcmp as M,cym as Y,numpy as np
def lf(x): S=np.abs(np.fft.rfft(x[:44100],1<<16))**2; f=np.fft.rfftfreq(1<<16,1/44100); T=S.sum(); return ' '.join('%4.0f'%(10*np.log10(S[(f>=a)&(f<b)].sum()/T+1e-9)) for a,b in ((20,150),(150,300),(300,600),(600,1200),(1200,2500),(2500,5000),(5000,10000),(10000,20000)))
for n in ('CH909','OH909','CR909','RD909','606ch','707ch','78ch','Realch1','707oh','Realoh1','Tambouri','Cabasaup'):
    k=M.NT[n]; print('%-8s orig'%n,lf(Y.rd(Y.TG[n][0])),'| new',lf(M.hit(M.N,k,127,60000)))
