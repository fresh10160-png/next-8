import sys; sys.path[:0]=['../app/tools']
import render as R,numpy as np,soundfile as sf,patterns as P
from scipy import signal
E=((25,60),(60,120),(120,250),(250,500),(500,1000),(1000,2000),(2000,4000),(4000,8000),(8000,16000))
def B(x): m=x.mean(1); F,S=signal.welch(m,44100,nperseg=8192); b=[10*np.log10(S[(F>=a)&(F<c)].sum()+1e-15) for a,c in E]; return ' '.join('%4d'%round(q-max(b)) for q in b)+'  width %.2f crest %.1f'%(np.std(x[:,0]-x[:,1])/np.std(m)/2,20*np.log10(np.abs(x).max()/np.sqrt((m**2).mean())))
R.build(); L=R.L()
for i,p in enumerate(P.P):
    s=p.bars*240/p.bpm; print('%-9s all  '%p.n,B(L.song(i,s)[0])); print('          drums',B(L.song(i,s,254,0.)[0])); print('          pad  ',B(L.song(i,s,251,0.)[0]))
D='./ref/mp3/'
for f in ('E-10 Goa Trance Drums Pattern','E-15 Goa Trance Drums Fill In','A-48 Trance Pattern Break 3','B-09 House Pattern 1','B-26 House Pattern 18','B-28 House Pattern 20','A-30 Trance Pattern 2','A-40 Trance Pattern 12','C-21 Trip Hop Pattern 3','C-25 Trip Hop Pattern 7','B-33 Hip Hop Pattern 3'): print('%-30s'%f,B(sf.read(D+f+'.wav')[0]))
