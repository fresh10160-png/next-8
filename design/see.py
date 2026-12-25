import sys,re,json
from playwright.sync_api import sync_playwright
JS=r'''
class DCLogic{constructor(p){this.props=p||{};this.state=this.state||{}} setState(o){const v=typeof o==='function'?o(this.state):o;this.state=Object.assign({},this.state,v);draw()} forceUpdate(){draw()}}
const get=(p,s)=>{p=p.trim();if(p==='true')return true;if(p==='false')return false;return p.split('.').reduce((a,k)=>a==null?a:a[k],s)};
function fill(n,s,out,svg){ if(n.nodeType===3){out.append(document.createTextNode(n.data.replace(/\{\{([^}]+)\}\}/g,(_,p)=>{const v=get(p,s);return v==null||typeof v==='boolean'?'':v})));return}
 if(n.nodeType!==1)return; const t=n.localName;
 if(t==='sc-for'){const l=get(n.getAttribute('list').replace(/[{}]/g,''),s)||[];l.forEach((x,i)=>{const q=Object.assign({},s,{[n.getAttribute('as')]:x,$index:i});n.childNodes.forEach(c=>fill(c,q,out,svg))});return}
 if(t==='sc-if'){if(get(n.getAttribute('value').replace(/[{}]/g,''),s))n.childNodes.forEach(c=>fill(c,s,out,svg));return}
 if(t==='helmet'){return}
 const sv=svg||t==='svg';const e=sv?document.createElementNS('http://www.w3.org/2000/svg',n.tagName):document.createElement(t);
 for(const a of n.attributes){const m=/^\s*\{\{([^}]+)\}\}\s*$/.exec(a.value);if(a.name==='onclick'){const f=m&&get(m[1],s);if(f)e.addEventListener('click',f);continue}
  const v=a.value.replace(/\{\{([^}]+)\}\}/g,(_,p)=>{const v=get(p,s);if(v===undefined)console.error('HOLE '+p);return v});e.setAttribute(a.name,v)}
 n.childNodes.forEach(c=>fill(c,s,e,sv));out.append(e)}
let inst;const tpl=document.querySelector('x-dc');const root=document.createElement('div');tpl.style.display='none';document.body.append(root);
function draw(){if(!inst)return;const f=document.createDocumentFragment();const v=inst.renderVals();tpl.childNodes.forEach(c=>fill(c,v,f,false));root.replaceChildren(f)}
'''
def see(path,out,clicks=(),scale=2,wait=0):
    s=open(path).read(); w,h=json.loads(re.search(r'"\$preview":(\{[^}]+\})',s).group(1)).values(); code=re.search(r'<script type="text/x-dc"[^>]*>(.*?)</script>',s,re.S).group(1); s=s.replace('<script src="./support.js"></script>','')
    s=re.sub(r'<link href="https://fonts[^>]*>','<style>'+FONT+'</style>',s); s=re.sub(r'<script type="text/x-dc".*?</script>','',s,flags=re.S).replace('</body>','<script>'+JS+code+';inst=new Component({});draw();</script></body>'); st=re.findall(r'<style>.*?</style>',s,re.S); s=s.replace('</head>',''.join(st)+'</head>',1)
    with sync_playwright() as p:
        b=p.chromium.launch(); c=b.new_page(viewport={'width':w,'height':h},device_scale_factor=scale); c.on('console',lambda m:print(m.text) if m.type=='error' and 'attribute' not in m.text else None); c.on('pageerror',lambda e:print('ERR',e)); open('/tmp/see.html','w').write(s); c.goto('file:///tmp/see.html'); c.wait_for_timeout(400)
        for k in clicks: c.get_by_label(k,exact=True).first.click(force=True)
        c.wait_for_timeout(wait); c.screenshot(path=out); b.close()
FONT="@font-face{font-family:'Saira Semi Condensed';font-weight:100 900;font-stretch:50% 125%;src:url('file:///usr/share/fonts/Saira[wdth,wght].ttf')}*{font-stretch:87.5%}"
if __name__=='__main__': see(sys.argv[1],sys.argv[2],sys.argv[3].split('|') if len(sys.argv)>3 and sys.argv[3] else ())
