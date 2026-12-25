import sys; sys.path[:0]=['../app/tools','.']
import numpy as np,ctypes as C,soundfile as sf,render as R; from scipy import signal
import bass as b; b.L=C.CDLL(R.so)
y0,_=R.L().song(0,13,0,3.)
for w,nm in ((0,'saw'),(1,'saw 303'),(2,'square'),(3,'sq 303')):
    o=[]
    for n in (33,48,60,72,84,96):
        y=b.note(b.tone(w0=w,cut=10.2,ad=9),n,2,1.6)[11025:]; y=y[:44100]; S=np.abs(np.fft.rfft(y*signal.windows.blackmanharris(len(y))))**2; f=440*2**((n-69)/12); F=np.arange(len(S)); h=np.abs((F/f+.5)%1-.5)*f<8; h[:20]=True; o.append('%d:%.0f'%(n,10*np.log10(S[~h].sum()/S[h].sum())))
    print(nm,'what is not an overtone, dB',' '.join(o))
# chip against computer
raw=np.fromfile('/tmp/n8c/h.raw',dtype='<i2'); print(len(raw)); x=raw.reshape(-1,2).astype(float)/32768; L=R.L(); y,_=L.song(0,13,0,3.); y=y0;
i=int(np.argmax(np.abs(x[:,0])>.02)); j=int(np.argmax(np.abs(y[:,0])>.02)); a=x[i:i+44100*8,0]; c=y[j:j+44100*8,0]; k=signal.correlate(a[:60000],c[:60000],'full','fft'); d=int(np.argmax(k))-59999; print('offset',d); a=a[max(0,d):]; c=c[max(0,-d):]; m=min(len(a),len(c)); a,c=a[:m],c[:m]; g=(a*c).sum()/(c*c).sum(); e=a-g*c; print('gain %.3f difference %.0f dB'%(g,10*np.log10((e**2).mean()/(a**2).mean())))
# jumps: the biggest second difference against the loudest neighbours, away from drums
for s in range(3):
    y,_=L.song(s,14,1,0.); d=np.abs(np.diff(y[:,0],3)); q=signal.lfilter(*signal.butter(1,40/22050),d)+1e-5; r=d/q; p=np.argsort(-r)[:3]; print('song',s,'spikes',[(round(int(z)/44100,3),round(float(r[z]),1),round(float(d[z]),4)) for z in p])
for t in (0,2,4,6):
    A=x[i+t*44100:i+t*44100+4410,0]; best=-99
    for s in range(-400,400):
        c=y0[j+t*44100+s:j+t*44100+s+4410,0]
        if len(c)<4410 or j+t*44100+s<0: continue
        g=(A*c).sum()/(c*c).sum(); q=1-((A-g*c)**2).sum()/(A**2).sum(); 
        if q>best: best=q; bs=s
    print('at %d s: shift %d, difference %.0f dB'%(t,bs,10*np.log10(1-best)))
