import ctypes as C,numpy as np,soundfile as sf,os,sys
D=os.path.dirname(os.path.abspath(__file__))+'/..'; so='/tmp/n8.so'
def build():
    assert not os.system(f"gcc -O3 -march=native -ffast-math -shared -fPIC -Wall -Wno-unused-function -I{D}/dsp -I{D}/../base/include -o {so} {D}/tools/lib.c {D}/dsp/fx.c {D}/dsp/waves.c {D}/dsp/drums.c {D}/dsp/patterns.c -lm")
class L:
    def __init__(s): s.l=C.CDLL(so); s.sz=None
    def song(s,i,sec,mute=0,boost=3.):
        o=np.zeros((int(sec*44100)//32*32,2),'f4'); C.c_uint8.in_dll(s.l,'n8_mute').value=mute; s.l.songi(i,o.ctypes.data_as(C.c_void_p),len(o),C.c_float(boost)); return o.astype(float),C.c_uint32.in_dll(s.l,'n8_most').value
