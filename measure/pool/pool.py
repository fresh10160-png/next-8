"""every CC0 one-shot at hand and many settings of the circuit models, by class -> pool.pkl"""
import os,re,sys,pickle,subprocess,numpy as np
from multiprocessing import Pool
S='./src/'      # clones of the CC0 collections named below
def walk(d,pat='.'):
    for r,_,f in os.walk(S+d):
        for n in sorted(f):
            p=os.path.join(r,n)
            if re.search(r'\.(wav|flac)$',n) and re.search(pat,p): yield p
def cls(p):
    q=p.replace(S,'').lower(); n=os.path.basename(q)
    if q.startswith('sounds-tr808'):
        return {'bd':'kick','sd':'snare','cp':'clap','rs':'rim','ch':'hatc','oh':'hato','cy':'crash','cb':'cowbell','cl':'clave','ma':'shaker','ht':'tom','mt':'tom','lt':'tom','hc':'conga','mc':'conga','lc':'conga'}[q.split('/')[1][:2]]
    if q.startswith('uzu'):
        return {'bd':'kick','sd':'snare','cp':'clap','rim':'rim','hh':'hatc','oh':'hato','cr':'crash','rd':'ride','cb':'cowbell','sh':'shaker','tb':'tamb','ht':'tom','mt':'tom','lt':'tom','misc':'fx','brk':None}[q.split('/')[1]]
    if 'dancrane' in q:
        k=n.split('.')[0]; pk=q.split('/')[-2]
        if pk=='tabla': return 'tabla'
        if pk=='body': return {'cp':'clap','rs':'clap'}.get(k,'body')
        if pk in('world','vcsl'): return None
        return {'bd':'kick','sd':'snare','cp':'clap','rs':'rim','ch':'hatc','oh':'hato','cy':'crash','rd':'ride','cb':'cowbell','ht':'tom','mt':'tom','lt':'tom'}.get(k,'any')
    if 'unruly' in q:
        if '/k20/' in q: return 'kick'
        if '/c16/' in q: return 'crash'
        if '/r20/' in q: return 'ride'
        if '/h14/' in q: return 'hatc' if re.search('closed|tight|footchik',n) else 'hato'
        if re.search('/s1[34]/|/s22/',q): return 'rim' if re.search('stick|rim_|ss_|cross',n) else 'snare'
        return None
    if 'franken' in q: return 'rim' if n.startswith('ss_') else 'snare'
    if 'thehat' in q: return 'hatc' if re.search('closed|xtight|chik|squash',n) else 'hato'
    if 'body_perc' in q: return 'clap' if re.search('clap|snap',n) else 'body'
    if 'meadow' in q: return 'kick'
    if 'synthesizer-perc' in q:
        for a,b in(('claves','clave'),('cymbal','crash'),('clap','clap'),('shaker','shaker'),('snare','snare'),('closedhihat','hatc'),('openhihat','hato'),('tom','tom'),('kick','kick')):
            if a in n: return b
        return None
    if 'world-perc' in q or q.startswith('vcsl/'):
        for a,b in(('bongo','bongo'),('conga','conga'),('quinto','conga'),('tumba','conga'),('cajon','cajon'),('castanet','clave'),('clave','clave'),('darbuka','djembe'),('eggshaker','shaker'),('shaker','shaker'),('shake','shaker'),('maraca','shaker'),
          ('handclap','clap'),('clap','clap'),('tamb','tamb'),('agogo','agogo'),('anvil','metal'),('brake','metal'),('cabasa','shaker'),('clash','crash'),('suspended','crash'),('cowbell','cowbell'),('finger_cym','triangle'),('guiro','guiro'),('gurio','guiro'),
          ('hi-hat','hatc'),('sleigh','sleigh'),('slit','block'),('triangle','triangle'),('vibraslap','fx'),('woodblock','block'),('slapstick','clap'),('nosnare','tom'),('click','rim'),('snare','snare'),('tom','tom'),('bass_drum','bigdrum'),('frame','bigdrum')):
            if a in q: return b if not(b=='hatc' and ('hito' in n or 'loose' in n)) else 'hato'
        return 'any'
    if 'samples/machines' in q:
        for a,b in(('clap','clap'),('conga','conga'),('cowbell','cowbell'),('crash','crash'),('open_hat','hato'),('hat','hatc'),('kick','kick'),('rim','rim'),('shaker','shaker'),('snare','snare'),('tom','tom')):
            if a in n: return b
    if 'packs/drum-machines' in q:
        for a,b in(('bongo','bongo'),('conga','conga'),('cowbell','cowbell'),('cymbal','crash'),('crash','crash'),('guiro','guiro'),('open','hato'),('hihat','hatc'),('hat','hatc'),('kick','kick'),('rim','rim'),('snare','snare'),('tom','tom'),('clap','clap'),('clave','clave'),('marac','shaker'),('tamb','tamb')):
            if a in n: return b
        return 'any'
    return None
def files():
    L=[]
    L+=walk('sounds-tr808-fischer'); L+=walk('uzu-drumkit'); L+=walk('dancrane78.github.io/drums/packs'); L+=walk('synthesizer-percussion'); L+=walk('meadowlark-factory-library')
    L+=walk('SAMPire/sampire/samples/machines'); L+=walk('SAMPire/sampire/samples/packs/drum-machines','/(cr-78|mfb-512|mrk-2|roland-cr-8000|micro-rhythmer-12)/')
    L+=walk('vcsl'); L+=[p for p in walk('world-percussion') if not re.search('soft',p)]; L+=walk('body_percussion','(clap|snap|stomp|thump).*vl?[34]?')
    L+=walk('karoryfer.frankensnare/Samples','_vl([4-9]|1[01])_rr1'); L+=walk('karoryfer.unruly-drums/Samples','/(k20|c16|r20|s13|s14|s22)/.*_vl([4-9])_rr1|/h14/(cl|ohl)/.*(tip|shank|footchik)_vl([4-9])_rr1'); L+=walk('Karoryfer.TheHatWithThePhat','_(vl)?[34]_?.*rr1|vl[34].*rr1')
    return L
SR=44100
def load(f,s=2.2):
    b=subprocess.run(['ffmpeg','-v','error','-i',f,'-t','4','-ac','1','-ar','44100','-f','f32le','-'],capture_output=True).stdout
    x=np.frombuffer(b,'f4').astype(float); p=np.abs(x).max() if len(x) else 0
    if p<1e-4: return None
    x=x/p; i=np.argmax(np.abs(x)>.02); x=x[max(0,i-14):][:int(s*SR)]; k=min(len(x),400); x=x.copy(); x[-k:]*=np.linspace(1,0,k)
    if len(x)<600: return None
    e=np.sqrt(np.convolve(x**2,np.ones(256)/256,'same')); q=np.where(e>e.max()*1e-3)[0]; return x[:q[-1]+1].astype('f4')
def one(a):
    f,c=a; x=load(f); return None if x is None else (f.replace(S,''),c,x)
def circuits():
    import models as M; r=np.random.default_rng(5); U=r.uniform; o=[]
    def add(c,n,x): o.append(('circuit:'+n,c,np.asarray(x,'f4')))
    for i in range(420): a=dict(f=U(44,66),amt=U(1.2,5),tp=U(.012,.06),d=U(.18,.8),shape=U(0,1),click=U(.05,1.1),snap=U(.002,.008),ln=.9); add('kick','bd99 '+str(a),M.bd99(**a))
    for i in range(160): a=dict(f=U(42,62),d=U(.25,1.6),tone=U(.05,.6),bend=U(.3,2),ln=1.4); add('kick','bd88 '+str(a),M.bd88(**a))
    for i in range(160): a=dict(a=np.exp(U(np.log(200),np.log(3000))),b=U(40,75),tp=U(.008,.06),d=U(.15,.6),ln=.7,fm=U(0,2.5) if U()<.4 else 0,fr=U(.5,2)); add('kick','sweep '+str(a),M.sweep(**a))
    for i in range(300): a=dict(f=U(160,260),tone=U(.2,1.),snap=U(.3,1.2),d=U(.07,.25),dn=U(.08,.4),br=U(5000,14000)); add('snare','sd99 '+str(a),M.sd99(**a))
    for i in range(160): a=dict(f=U(150,260),tone=U(.2,.9),snap=U(.3,1.2),d=U(.08,.25),dn=U(.07,.35)); add('snare','sd88 '+str(a),M.sd88(**a))
    for i in range(140): a=dict(fc=U(800,1700),q=U(1.1,1.8),gap=U(.008,.013),tail=U(.08,.4),n3=int(r.integers(2,5)),br=U(.1,.8)); add('clap','clap '+str(a),M.clap(**a))
    for i in range(120): a=dict(d=np.exp(U(np.log(.03),np.log(.9))),f=U(.8,1.3),lo=U(5500,9000),q=U(.3,1.6),cut=U(4500,9500),noise=U(0,.8)); add('hatc' if a['d']<.16 else 'hato','metal '+str(a),M.metal(**a))
    for i in range(140): a=dict(f=U(60,230),d=U(.2,.8),b=U(.2,1.4),nl=U(0,.4),tp=U(.02,.07),ln=.9); add('tom','tom '+str(a),M.tom(**a))
    for i in range(80): a=dict(f=U(55,220),d=U(.25,.8)); add('tom','simm '+str(a),M.simm(**a))
    for i in range(160): a=dict(f=np.exp(U(np.log(250),np.log(2500))),d=U(.05,.4),k=U(0,.9),b=U(0,.9),r=U(1.2,2.9)); add('synp','ping '+str(a),M.ping(**a))
    for i in range(260): a=dict(a=np.exp(U(np.log(400),np.log(9000))),b=np.exp(U(np.log(40),np.log(900))),tp=U(.015,.09),d=U(.1,.4),ln=.5,fm=U(0,4) if U()<.6 else 0,fr=U(.4,3)); add('synp','sweep '+str(a),M.sweep(**a))
    for i in range(20): add('cowbell','bell88',M.bell88(U(.15,.6)))
    return o
if __name__=='__main__':
    J=[(f,cls(f)) for f in files()]; J=[j for j in J if j[1]]
    with Pool(2) as po: R=[r for r in po.map(one,J,chunksize=8) if r]
    for f in sorted(os.listdir('raw')):
        if f[:2]=='t_': continue
        n=f.split('.')[0]; c=('kick' if n.startswith('bd_') or n in('drum_bass_hard','drum_bass_soft','drum_heavy_kick','v_k','w_mkr','w_mkb') else 'snare' if n.startswith('sn_') or 'snare' in n or n[:3]=='w_s' and n!='w_sp' else 'hatc' if n.startswith('hat_') or n in('c_hc','w_ht','drum_cymbal_closed') else 'hato' if n in('c_ho','w_ho','drum_cymbal_open') else 'ride' if n in('w_rd','v_rd','v_rb') else 'crash' if n in('w_cr','w_sp','drum_cymbal_soft') else 'tom' if n[:3]=='w_t' else 'tabla' if n.startswith('tabla') else 'djembe' if n[:3]in('w_d',) else 'rim' if n in('v_srim','v_sx') else 'bigdrum' if n=='c_taiko' else 'scratch' if 'scratch' in n else 'whistle' if n=='c_whi' else 'synp' if n.startswith('elec') else 'clap' if n=='perc_snap' else None)
        if c:
            x=load('raw/'+f)
            if x is not None: R.append(('raw/'+f,c,x))
    R+=circuits(); pickle.dump(R,open('pool.pkl','wb')); from collections import Counter; print(len(R),Counter(r[1] for r in R),sum(len(r[2]) for r in R)*4/1e6,'MB')
