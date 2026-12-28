"""Offline site assembly: pinned Jubilee pattern specimens + WebZ One Thing stylesheet.
Recipe files are data only. No PHP/WordPress runtime, JavaScript injection or publication."""
import hashlib,json,re,html
from html.parser import HTMLParser
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DONOR=ROOT/'donors/site-forge'
PINS=json.loads((ROOT/'receipts/site-forge-pins.json').read_text())
SCHEMA='static.site-forge/v1'
PALETTES={
 'porch':('Porch green',''),
 'workshop':('Workshop navy','--bg:#e7e9e9;--ink:#17252f;--deep:#142b3b;--muted:#3c5360;--line:#a9b7bd;--sun:#f6a84b;--mint:#d5e1e7'),
 'hearth':('Hearth copper','--bg:#f4e9df;--ink:#3f2b23;--deep:#593327;--muted:#6e4e40;--line:#d2b7a3;--sun:#f0bc78;--mint:#f1d7b9')
}
BLOCKS={'prep':'What to have ready','services':'What we do','visit':'Hours & service area','contact':'Get in touch'}
PATTERNS={'auto-repair':'Auto repair','appliance-repair':'Appliance repair','septic-service':'Septic service'}
FIELDS=('name','headline','intro','prep','services','hours','area','phone','email','demo')
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(obj):return sha(canonical(obj).encode())
def verify_sources():
 for name,pin in PINS.items():
  b=(DONOR/name).read_bytes()
  if sha(b)!=pin['sha256'] or hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=pin['git_blob']:raise ValueError('Pinned donor changed: '+name)
 return digest(PINS)
def require_shape(x,keys):
 if type(x) is not dict or set(x)!=set(keys):raise ValueError('This is not a recognized Site Forge object.')
def plain(x,n,required=False):
 if type(x) is not str or len(x.encode())>n or any(ord(c)<32 and c not in '\r\n\t' for c in x) or (required and not x.strip()):raise ValueError('Enter valid short plain text.')
 return x.strip()
def valid_recipe(r):
 require_shape(r,('palette','sections','starter'))
 if r['palette'] not in PALETTES or r['starter'] not in PATTERNS:raise ValueError('Unknown native starter or palette.')
 s=r['sections']
 if type(s) is not list or not 2<=len(s)<=4 or any(x not in BLOCKS for x in s) or len(set(s))!=len(s) or not {'services','contact'}<=set(s):raise ValueError('Keep services and contact; choose distinct available sections.')
 return r
def empty():return {k:(False if k=='demo' else [] if k=='services' else '') for k in FIELDS}
def starter_recipe(k):return valid_recipe({'starter':k,'palette':'porch','sections':['prep','services','visit','contact']})
class Pattern(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.kind=None;self.buf=[];self.rows=[]
 def handle_starttag(self,tag,attrs):
  if tag in ('p','h2','li'):self.kind=tag;self.buf=[]
 def handle_data(self,data):
  if self.kind:self.buf.append(data)
 def handle_endtag(self,tag):
  if self.kind==tag:self.rows.append((tag,''.join(self.buf).strip()));self.kind=None
def sample(k):
 if k not in PATTERNS:raise ValueError('Unknown starter.')
 verify_sources(); p=Pattern();p.feed((DONOR/(k+'.php.txt')).read_text())
 h=[v for t,v in p.rows if t=='h2'];ps=[v for t,v in p.rows if t=='p'];ls=[v for t,v in p.rows if t=='li']
 if len(h)!=4 or len(ps)!=5 or len(ls)!=3:raise ValueError('Unexpected source pattern structure.')
 name=ps[0].split(' · ',1)[1];phone=re.search(r'\(202\) 555-\d{4}',ps[-1]).group()
 return dict(empty(),name=name,headline=h[0],prep=ps[1],intro='',services=ls,hours=ps[2].replace('Sample hours: ','').rstrip('.'),area=ps[3],phone=phone,demo=True)
def validate_content(c,complete=False):
 require_shape(c,FIELDS)
 if type(c['demo']) is not bool:raise ValueError('Choose whether this is a fictional demo.')
 result={k:plain(c[k],{'name':120,'headline':180,'intro':500,'prep':400,'hours':160,'area':240,'phone':50,'email':120}[k]) for k in FIELDS if k not in ('services','demo')}
 if type(c['services']) is not list or len(c['services'])>8:raise ValueError('Use up to eight services.')
 result['services']=[plain(x,150,True) for x in c['services']];result['demo']=c['demo']
 p=result['phone'];e=result['email']
 if p and (not re.fullmatch(r'\+?[0-9 ()-]+',p) or not 7<=len(re.sub(r'\D','',p))<=15):raise ValueError('Enter a phone number, not a link or instruction.')
 if e and not re.fullmatch(r'[A-Za-z0-9._+~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',e):raise ValueError('Enter a plain email address.')
 return result
def missing(c,r):
 m=[]
 if not c['name']:m.append({'field':'name','ask':'What is the business or group called?'})
 if not c['headline']:m.append({'field':'headline','ask':'What can visitors come here to do?'})
 if not c['services']:m.append({'field':'services','ask':'Name at least one thing you actually offer.'})
 if not(c['phone'] or c['email']):m.append({'field':'phone','ask':'What public phone or email should visitors use?'})
 return m
def status(recipe,content):
 r=valid_recipe(recipe); c=validate_content(content)
 optional=[]
 if 'prep' in r['sections'] and not c['prep']:optional.append('What should a visitor have ready?')
 if 'visit' in r['sections'] and not(c['hours'] or c['area']):optional.append('What hours or service area can you confirm?')
 m=missing(c,r)
 return {'missing':m,'optional':optional,'ready':not m,'boundary':'Optional missing details are omitted, never invented.'}
def make_site(recipe,content):
 verify_sources();r=valid_recipe(recipe);c=validate_content(content)
 gaps=missing(c,r)
 if gaps:raise ValueError(gaps[0]['ask'])
 h=html.escape
 ph=c['phone'];em=c['email'];phone_href='tel:'+('+' if ph.startswith('+') else '')+re.sub(r'\D','',ph)
 links=[]
 if ph:links.append(('Call '+ph,phone_href))
 if em:links.append(('Email '+em,'mailto:'+em))
 link=lambda label,href:'<a class="cta-link" href="'+h(href,quote=True)+'">'+h(label)+'</a>'
 textpara=lambda x:'<p>'+h(x)+'</p>' if x else ''
 parts={
  'services':'<ul class="service-list">'+''.join('<li>'+h(x)+'</li>' for x in c['services'])+'</ul>',
  'prep':textpara(c['prep']),
  'visit':''
 }
 parts['visit']=(('<p><strong>Hours</strong><br>'+h(c['hours'])+'</p>') if c['hours'] else '')+(('<p><strong>Service area</strong><br>'+h(c['area'])+'</p>') if c['area'] else '')
 parts['contact']='<div class="contact-actions">'+''.join(link(a,b) for a,b in links)+'</div>'
 # Only actual populated sections appear. The recipe still remembers intended optional slots.
 visible=[x for x in r['sections'] if parts[x]]
 nav=''.join('<a href="#'+x+'">'+h(BLOCKS[x])+'</a>' for x in visible)
 sections=''.join('<section class="panel site-block" id="'+x+'"><p class="kicker">'+str(i+1).zfill(2)+' · '+h(BLOCKS[x])+'</p><h2>'+h(BLOCKS[x])+'</h2>'+parts[x]+'</section>' for i,x in enumerate(visible))
 css=(DONOR/'webz-one-thing.css').read_text()
 override=PALETTES[r['palette']][1]
 extra='\n:root{'+override+'}\n.site-forge .hero{background:var(--deep);color:#fffcf3}.site-forge .hero:after{opacity:.18}.site-forge .hero h1{overflow-wrap:anywhere}.site-forge .hero .cta-link{background:var(--sun);color:#14201b;border-color:var(--sun)}.site-forge .hero .cta-link:hover{background:white}.site-forge .top nav{flex-wrap:wrap}.site-forge .top .brand{overflow-wrap:anywhere}.site-forge .hero .lede{color:#fcf5e9}.site-forge .panel{color:var(--ink)}.site-forge .panel h2{color:var(--deep)}.site-forge .kicker{color:var(--muted)}.site-forge .service-list{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px}.site-forge .service-list li{padding:18px;background:var(--bg);border:1px solid var(--line);border-radius:12px;font-weight:700;overflow-wrap:anywhere}.contact-actions{display:flex;gap:10px;flex-wrap:wrap}.site-forge .hero a,.contact-actions a{overflow-wrap:anywhere;max-width:100%;text-align:center}.site-forge .fine{color:var(--muted)}.demo-banner{max-width:900px;margin:10px auto;padding:10px 20px;background:#fff1cd;color:#4a2900;border:1px solid #eec46f;border-radius:10px;font-weight:700}\n'
 cta=link('Contact us','#contact')
 demo='<p class="demo-banner">Fictional example — do not use these contact details.</p>' if c['demo'] else ''
 body='<a class="skip" href="#main">Skip to content</a><header class="top"><a class="brand" href="#main">'+h(c['name'])+'</a><nav aria-label="Page sections">'+nav+'</nav></header>'+demo+'<main id="main"><section class="hero"><p class="eyebrow">'+h(c['name'])+'</p><h1>'+h(c['headline'])+'</h1>'+('<p class="lede">'+h(c['intro'])+'</p>' if c['intro'] else '')+cta+'</section>'+sections+'</main><footer><span>'+h(c['name'])+'</span><span>One useful page · static and lightweight</span></footer>'
 out='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'"><title>'+h(c['name'])+'</title><style>'+css+extra+'</style></head><body class="site-forge">'+body+'</body></html>'
 proof=inspect_site(out,r,c,visible)
 return {'html':out,'sha256':sha(out.encode()),'receipt':proof,'artifact':body,'recipe':r,'content':c}
class Witness(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.sections=[];self.ids=[];self.hrefs=[];self.h1=0;self.forbidden=[];self.words=[];self.in_style=False
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='style':self.in_style=True
  if tag in ('script','iframe','form','object','embed','img','link') or any(k.startswith('on') or k=='src' for k,v in attrs):self.forbidden.append(tag)
  if tag=='h1':self.h1+=1
  if 'id' in a:self.ids.append(a['id'])
  if tag=='section' and 'id' in a:self.sections.append(a['id'])
  if tag=='a':self.hrefs.append(a.get('href',''))
 def handle_endtag(self,tag):
  if tag=='style':self.in_style=False
 def handle_data(self,d):
  if not self.in_style:self.words.append(d)
def inspect_site(out,r,c,visible):
 w=Witness();w.feed(out)
 if not (w.h1==1 and w.sections==visible and not w.forbidden and len(set(w.ids))==len(w.ids)):raise ValueError('Page structure failed')
 if not all((x.startswith('#') and x[1:] in w.ids) or re.fullmatch(r'tel:\+?\d{7,15}',x) or (x.startswith('mailto:') and x[7:]==c['email']) for x in w.hrefs):raise ValueError('Unsafe or missing navigation')
 full='\n'.join(w.words)
 if not all(t in full for t in [c['name'],c['headline'],*c['services']]):raise ValueError('Visible content missing')
 if 'contact' not in w.sections or not any(x.startswith(('tel:','mailto:')) for x in w.hrefs):raise ValueError('No visitor contact route')
 return {'status':'LOCAL_PAGE_PREPARED','checked':['one heading','ordered populated sections','contact route','internal navigation','visible supplied copy','no scripts, forms or remote assets'],'scope':'HTML structure only; owner must confirm copy/contact and real-world reachability','visible_sections':visible,'source_pinset':verify_sources()}
def pack(kind,recipe,content=None):
 verify_sources();r=valid_recipe(recipe);body={'schema':SCHEMA,'kind':kind,'source_pinset':verify_sources(),'recipe':r}
 if kind=='project':
  built=make_site(r,content);body.update(content=built['content'],html_sha256=built['sha256'])
 elif kind!='template':raise ValueError('Unknown site cartridge kind.')
 return {'body':body,'sha256':digest(body)}
def unpack(packet):
 verify_sources();require_shape(packet,('body','sha256'));b=packet['body']
 if type(b) is not dict or len(canonical(packet).encode())>48000:raise ValueError('Unknown or oversized site file.')
 kind=b.get('kind')
 require_shape(b,('schema','kind','source_pinset','recipe','content','html_sha256') if kind=='project' else ('schema','kind','source_pinset','recipe'))
 if b['schema']!=SCHEMA or kind not in ('template','project') or b['source_pinset']!=verify_sources() or packet['sha256']!=digest(b):raise ValueError('Site cartridge checksum or pinned runtime differs.')
 r=valid_recipe(b['recipe'])
 if kind=='template':return {'kind':kind,'recipe':r,'content':empty(),'sha256':packet['sha256'],'checked':'Known structure and pinned sources; new content still required.'}
 built=make_site(r,b['content'])
 if b['html_sha256']!=built['sha256']:raise ValueError('Project does not reconstruct its original page.')
 return {'kind':kind,'recipe':r,'content':built['content'],'sha256':packet['sha256'],'checked':'Exact original HTML reconstructed.'}
