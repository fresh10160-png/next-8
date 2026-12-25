"""the nearest public-domain one-shot (or worked-out circuit) for drums of the MC-303, by how their bands move in time. The recordings are only measured."""
import sys,os,glob,pickle,numpy as np
os.chdir('pool'); sys.path[:0]=['pool']
from multiprocessing import Pool
import stage1, stage2 as S, soundfile as sf
D=glob.glob('./dl/tdm/machines/RolandMC303/*/*.wav'); F={os.path.basename(f)[:-4]:f for f in D}
W={'kick':'606bd1 606bd3 Drybd1 Drybd3 Elecbd Distbd1 Distbd3 Cavebd Junglebd Jnglebd2 Blipbd','snare':'Rapsd Jnglesd1 Jnglesd2 Drysd1 80809sd Elecsd1 Clipsd2 Funkysd1 Tightsd Hypersd2','clap':'Hc2clap Rapclap1 Realclap 707clap',
 'hatc':'606ch 707ch 78ch Realch1 Roomch','hato':'707oh Realoh1 78oh Roomoh','rim':'Rimshot Tinyrim2','tamb':'Tambouri Shaketam 78tamb','shaker':'Cabasaup Shaker Maracas','conga':'Hicongas Locongao Hibongoo Lobongoo','cowbell':'Cowbell 78cowbel','ride':'Ridecymb'}
L=[(n,c) for c,v in W.items() for n in v.split()]; NM={str(i):n for i,(n,c) in enumerate(L)}; S.NM=NM
CLS={n:c for n,c in L}; S.allow=lambda n:[CLS[n]]+({'hato':['crash'],'conga':['bongo','djembe'],'rim':['clave','block'],'tamb':['shaker','sleigh'],'clap':['snare']}.get(CLS[n],[]))
def target(k):
    x,r=sf.read(F[NM[str(k)]]); x=x.mean(1) if x.ndim>1 else x; x=x/np.abs(x).max(); i=int(np.argmax(np.abs(x)>.02)); return x[max(0,i-14):][:int(2*r)]
S.target=target
if __name__=='__main__':
    with Pool(2) as po: R=po.map(S.job,range(len(L)),chunksize=1)
    O={}
    for k,res in R: b,i,p,g=res[0]; O[NM[str(k)]]=(b,S.P[i][0],S.make(i,p[0],g,*p[1:]).astype('f4'),target(k).astype('f4')); print('%-9s %4.1f %+.1f eq%.1f dc%3.0f dr%.1f %s'%(NM[str(k)],b,p[0],p[1],p[2],p[3],S.P[i][0][-80:]))
    pickle.dump(O,open('./drums.pkl','wb')); print('median',np.median([o[0] for o in O.values()]))
