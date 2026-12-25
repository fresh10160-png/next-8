# how much of a cymbal survives four bits, against its own recording, band by band; and how it dies away against the original's
import sys,pickle,numpy as np
sys.path[:0]=['../app/tools']; from adpcm import encode,dec
from scipy import signal
O=pickle.load(open('./drums.pkl','rb')); r=44100
for n in ('Realch1','707ch','606ch','Realoh1','707oh','78oh','Ridecymb','Tambouri'):
    b,src,x,t=O[n]; x=x.astype(float)[:int(.8*r)]; rt=44100 if len(x)<6600 else 32000; y=signal.resample_poly(x,320,441) if rt==32000 else x; y=y/abs(y).max()*.98; y=y[:len(y)//2*2]; c,ix,s=encode(y); z=dec(c,ix)/32000; e=z-y
    f,P=signal.welch(y,rt,nperseg=512); f,Q=signal.welch(e,rt,nperseg=512); o=' '.join('%d:%.0f'%(a,10*np.log10(P[(f>=a)&(f<a*2)].sum()/Q[(f>=a)&(f<a*2)].sum())) for a in (500,1000,2000,4000,8000))
    ev=lambda v:' '.join('%.0f'%(20*np.log10(np.sqrt((v[int(q*r):int((q+.01)*r)]**2).mean())/np.sqrt((v[:int(.01*r)]**2).mean())+1e-9)) for q in (.02,.05,.1,.2,.4,.7) if (q+.01)*r<len(v)); m=np.concatenate
    print('%-9s clean over hiss, dB by octave %s | dies: original %s / ours %s | %s'%(n,o,ev(t.astype(float)),ev(x),src[-40:]))
