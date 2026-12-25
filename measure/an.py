import sys,numpy as np,soundfile as sf
from PIL import Image
from scipy.signal import stft
ims=[]
for f in sys.argv[2:]:
    x,r=sf.read(f); x=x.mean(1) if x.ndim>1 else x; x=x[:int(9*r)]
    _,_,Z=stft(x,r,nperseg=4096,noverlap=4096-882); S=20*np.log10(abs(Z)+1e-7)
    fr=np.geomspace(30,16000,300); k=(fr*4096/r); I=np.array([S[int(round(a))] for a in k])[::-1]; I=np.clip((I+100)/80,0,1)
    ims.append(np.vstack([np.uint8(255*I[:,:450]),np.full((4,min(450,I.shape[1])),255,np.uint8)]) if I.shape[1]>=450 else np.pad(np.uint8(255*I),((0,4),(0,450-I.shape[1]))))
n=len(ims); c=3; rows=[np.hstack(ims[i:i+c]+[np.zeros_like(ims[0])]*(c-len(ims[i:i+c]))) for i in range(0,n,c)]
Image.fromarray(np.vstack(rows)).save(sys.argv[1])
