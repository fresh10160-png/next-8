import sys,pickle,numpy as np
sys.path[:0]=['../app/tools']
O=pickle.load(open('drums.pkl','rb')); K=pickle.load(open('kicks.pkl','rb')); r=44100
def inst(x):
    from scipy.signal import hilbert,butter,sosfiltfilt
    s=butter(2,600/(r/2),output='sos'); z=hilbert(sosfiltfilt(s,x)); f=np.diff(np.unwrap(np.angle(z)))*r/2/np.pi; return [int(np.median(f[int(t*r):int((t+.008)*r)])) for t in (.002,.006,.012,.02,.03,.045,.07,.1,.15,.2) if (t+.008)*r<len(f)]
def env(x): return ' '.join('%.0f'%(20*np.log10(np.abs(x[int(t*r):int((t+.012)*r)]).max()+1e-4)) for t in (0,.01,.02,.04,.06,.09,.12,.16,.2,.26,.34) if (t+.005)*r<len(x))
def hf(x): 
    o=[]
    for t in (0,.006,.02,.05): s=x[int(t*r):int(t*r)+512]; S=np.abs(np.fft.rfft(s*np.hanning(len(s)),1024))**2; F=np.fft.rfftfreq(1024,1/r); o.append('/'.join('%.0f'%(10*np.log10(S[(F>=a)&(F<b)].sum()+1e-6)) for a,b in ((20,200),(200,1000),(1000,4000),(4000,16000))))
    return ' '.join(o)
for n in K:
    print(n,'%.1f'%K[n][0]); 
    for l,x in (('orig',O[n][3]),('made',K[n][3]),('real',O[n][2])): x=x.astype(float); print('  ',l,inst(x),'|',env(x),'|',hf(x))
