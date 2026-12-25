import pickle,json,re,numpy as np,sys
from scipy import signal
from multiprocessing import Pool
from feat import *
NM=json.load(open('../dfit/names.json')); 
def allow(n):
    p=n.split('-')[0]
    if n=='BigBreak' or p=='BD': return ['kick']+(['bigdrum'] if n in('BD-Ambi','BigBreak','BD-Soft','BD-Dark','BD-Break') else [])
    if n.startswith('SD-Clap'): return ['clap','snare']
    if p=='SD': return ['snare']
    if p=='RM': return ['rim','snare'] if 'Ambi' in n else ['rim','clave','block']
    if p=='Clp': return ['clap']
    if p=='HH': return ['hatc'] if n[-1] in 'C' else ['hato','hatc'] if n[-1]=='H' else ['hato','crash']
    if p=='Rid': return ['ride','crash']
    if p=='Crs': return ['crash']+(['hato'] if 'Spls' in n else [])
    if p=='Tom': return ['tom']
    if p=='Bng': return ['bongo','conga']
    if p=='Cng': return ['conga','bongo','djembe']
    if p=='Timb': return ['tom','bongo','conga'] if 'Rim' not in n else ['rim','block','cowbell','any']
    if p=='Djmb': return ['djembe','conga','cajon','bongo']
    if p in('Baya','Tbla'): return ['tabla','djembe','conga','bongo']
    if p=='Taiko': return ['bigdrum','tom'] if 'Op' in n else ['rim','block','clave']
    if p=='Rev': return {'BD':['kick'],'SD1':['snare'],'SD2':['snare'],'Crsh':['crash']}[n.split('-')[1]]
    if p=='Wbl': return ['block','clave','cowbell','rim']
    X={'Claves':['clave','block'],'Cowbell':['cowbell'],'ChaChaBl':['cowbell','agogo'],'MamboBel':['cowbell','agogo'],'Agogo':['agogo','cowbell'],'Triangle':['triangle'],'Tambouri':['tamb'],'Junk1':['metal','cowbell'],'Junk2':['metal','cowbell'],'SleighBl':['sleigh','tamb'],
     'Shaker1':['shaker'],'Shaker2':['shaker'],'Cabasa1':['shaker'],'Cabasa2':['shaker'],'Cabasa3':['shaker'],'Guiro':['guiro'],'Whistle':['whistle'],'Udu':['djembe','tabla','cajon','synp'],'Tsuzumi':['bongo','conga','djembe','tabla','synp'],'GtrWah':['synp'],'Zap1':['synp'],'Zap2':['synp']}
    if n in X: return X[n]
    if n.startswith('SynPerc'): return ['synp','block','tom']
    if n.startswith('Scratch'): return ['scratch']
    if p in X: return X[p]
    raise KeyError(n)
P=None
def fe(i):
    x=P[i][2]; o=[]
    for s in SPD:
        y=x if s==0 else signal.resample(x[:int(1.8*SR)],max(64,int(len(x[:int(1.8*SR)])*2**(-s/12))))
        o.append([lev(e) for e in course(y)])
        z=None
    return [a for a,_ in o],[b for _,b in o]
SPD=(-6,-4,-2,0,2,4,6)
if __name__=='__main__':
    P=pickle.load(open('pool.pkl','rb'))
    for n in NM.values(): allow(n)
    with Pool(2) as po: R=po.map(fe,range(len(P)),chunksize=16)
    A=np.array([r[0] for r in R],'f4'); B=np.array([r[1] for r in R],'f4'); np.save('A.npy',A); np.save('B.npy',B); print(A.shape,B.shape)
