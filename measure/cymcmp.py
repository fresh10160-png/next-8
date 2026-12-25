import sys; sys.path[:0]=['.','../app/tools']
import cym as Y,numpy as np,pickle,ctypes as C,re,os,soundfile as sf
import render as R; R.so='/tmp/n8cy.so'; R.build(); N=C.CDLL(R.so); A=C.CDLL('/tmp/n8_old.so')
NT={'CH909':42,'OH909':46,'606ch':73,'707ch':44,'78ch':74,'Realch1':75,'Roomch':76,'707oh':77,'78oh':78,'Realoh1':79,'Roomoh':80,'Tambouri':52,'Shaketam':82,'78tamb':54,'Cabasaup':48,'Shaker':50,'Maracas':55,'CR909':49,'RD909':51}
src=open('../app/tools/lib.c').read()
if 'void hit(' not in src:
    open('../app/tools/lib.c','a').write('''void hit(int note, int vel, float *out, int n)            /* a drum alone, dry */
{
    int k; uint32_t j; static float l[CT], r[CT]; static pat_t p;
    for (k = 0; k < (int)NV; k++) V[k].on = 0;
    PT = 0; vage = 0; n8_init(mem, sizeof mem); n8_boost(0.0f); lim = 1.0f; p.ticks = 65000; p.bpm = 120; p.a1 = 1.0f; p.a2 = 0.5f; p.plev[0] = 0.5f; n8_play(&p); n8_render(l, r, CT); n8_note(0, (uint32_t)note, (uint32_t)vel);
    for (k = 0; k + (int)CT <= n; k += CT) { n8_render(l, r, CT); for (j = 0; j < CT; j++) out[k + j] = l[j] + r[j]; }
}
''')
    R.build(); N=C.CDLL(R.so)
def hit(L,n,v,ln): o=np.zeros(ln//32*32,'f4'); L.hit(n,v,o.ctypes.data_as(C.c_void_p),len(o)); return o.astype(float)
if __name__=='__main__':
    O=pickle.load(open('./drums.pkl','rb')); a=[];b=[]
    for n,k in NT.items():
        t=Y.rd(Y.TG[n][0]); x=hit(N,k,127,int(2*44100)); i=int(np.argmax(np.abs(x)>.03*np.abs(x).max())); x=x[max(0,i-8):]; dn=Y.dist(x,t); gn=np.nanmean(np.abs(Y.grain(x)-Y.grain(t))); s=''
        if n in O: z=O[n][2].astype(float); z=hit(A,k,127,int(2*44100)); i=int(np.argmax(np.abs(z)>.03*np.abs(z).max())); z=z[max(0,i-8):]; s=' before: bands %.1f grain %.1f'%(Y.dist(z,t),np.nanmean(np.abs(Y.grain(z)-Y.grain(t)))); b.append(Y.dist(z,t))
        a.append(dn); print('%-9s bands %.1f grain %.1f%s'%(n,dn,gn,s))
    print('median',np.median(a),'before',np.median(b))
