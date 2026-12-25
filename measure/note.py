# a solo line: its notes and the levels of their harmonics over time
import sys,numpy as np,soundfile as sf
from scipy.signal import resample_poly
x,r=sf.read(sys.argv[1]); st=x; x=x.mean(1) if x.ndim>1 else x; lo,hi=float(sys.argv[2]),float(sys.argv[3])
print('stereo corr %.3f'%np.corrcoef(st[:,0],st[:,1])[0,1] if st.ndim>1 else '')
e=np.array([np.sqrt((x[i:i+220]**2).mean()) for i in range(0,len(x)-220,110)]); d=np.diff(np.log(e+1e-3)); on=[i for i in range(3,len(d)-3) if e[i+4]>1.35*e[i-2]+.004 and e[i+4]-e[i-2]==max(e[j+4]-e[j-2] for j in range(max(2,i-12),min(len(e)-5,i+12)))]
on=[o*110 for o in on]; print(len(on),'onsets at',[round(o/r,3) for o in on[:34]])
for a,b in list(zip(on,on[1:]+[len(x)]))[:int(sys.argv[4])]:
    s=x[a+int(.012*r):min(b,a+int(.16*r))]; n=1<<17; S=np.abs(np.fft.rfft(s*np.hanning(len(s)),n))/len(s)*4; F=np.fft.rfftfreq(n,1/r)
    fs=np.geomspace(lo,hi,900); sc=[sum(np.log(S[int(round(f*h*n/r))]+1e-5) for h in range(1,9)) for f in fs]; f=fs[int(np.argmax(sc))]
    H=[20*np.log10(S[int(f*h*n/r*.985):int(f*h*n/r*1.015)+2].max()+1e-6) for h in range(1,25) if f*h<16000]; m=69+12*np.log2(f/440)
    print('%.3f len %.3f  %.1f Hz note %.2f '%(a/r,(b-a)/r,f,m),' '.join('%d'%round(h-max(H)) for h in H),'| env', ' '.join('%.2f'%np.sqrt((x[a+int(t*r):a+int((t+.02)*r)]**2).mean()) for t in (0,.02,.04,.07,.1,.14,.18,.24,.3)))
