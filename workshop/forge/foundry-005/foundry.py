#!/usr/bin/env python3
"""One bounded native First Light -> Bookmaker -> private return; no general source installer."""
import argparse,base64,hashlib,io,json,os,pathlib,re,sqlite3,sys,zipfile,shutil,tempfile,contextlib
from html.parser import HTMLParser
from PIL import Image
sys.dont_write_bytecode=True
P=pathlib.Path;ROOT=P(__file__).resolve().parent
def need(v,m):
 if not v:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def load(p):return json.loads(p.read_bytes())
def checked(p,root):
 need(p.is_file() and p.resolve().is_relative_to(root.resolve()) and not any(x.is_symlink() for x in [p,*[a for a in p.parents if a.is_relative_to(root)]]),'unsafe file')
 return p.read_bytes()
def inspect_quarry(path):
 with zipfile.ZipFile(path) as z:
  names=z.namelist();need(len(names)==len(set(names)) and len(names)<=100 and sum(x.file_size for x in z.infolist())<=8*1024**2,'quarry bounds')
  m=json.loads(z.read('manifest.json'));need(m['schema']=='static.open-studio.bundle/v0' and m['execution_authorized'] is False,'not inert quarry')
  need(set(names)==set(m['payload'])|{'manifest.json'},'extra bundle entries')
  for n,d in m['payload'].items():need(not P(n).is_absolute() and '..' not in P(n).parts and sha(z.read(n))==d,'quarry payload mismatch')
  cats={n.split('/')[-1]:(json.loads(z.read(n)),sha(z.read(n))) for n in names if n.startswith('catalogs/')}
  edges=0
  for d,h in cats.values():
   for p in d.get('parents',[]):need(cats[p['file']][1]==p['sha256'],'broken ancestry');edges+=1
   if 'parent_sha256' in d:need(d['parent_sha256'] in {x[1] for x in cats.values()},'broken parent');edges+=1
  src=json.loads(z.read('source-index.json'))['entries'];orig=cats['SOURCE-QUARRY-005.json'][0]['entries']
  need({x['id']:x.get('commit') for x in src}=={x['id']:x.get('commit') for x in orig} and len(src)==len({x['id'] for x in src}) and all(x.get('execution_authorized') is False for x in src),'index mismatch')
  return {'schema':'static.foundry.quarry-receipt/v1','bundle_sha256':sha(path.read_bytes()),'payloads':len(m['payload']),'edges':edges,'sources':len(src),'pinned':sum(bool(x.get('commit')) for x in src),'recipes':len(cats['SOURCE-QUARRY-006-crossings.json'][0]['recipes']),'primitives':len(cats['SOURCE-QUARRY-007-elements.json'][0]['elements']),'execution':'NONE'}
def check_source():
 pins=load(ROOT/'pins.json')
 for n,d in pins['files'].items():need(sha(checked(ROOT/n,ROOT))==d,'checked source changed: '+n)
 return pins
def discover():
 sys.path.insert(0,str(ROOT/'native/capillary'))
 from capillary import select_capability
 d=load(ROOT/'discovery.json')
 for goal in ('foundry.photo-source','foundry.photo-book','foundry.local-worker'):
  r=select_capability(goal,d['radar'],d['declarations'])
  need(r['status']=='HELD_EXACT_SOURCE_CANDIDATE' and r['execution']=='NONE','source route held')
  yield r
class Witness(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.images=[];self.bad=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag in ('script','iframe','object','embed','link','form','base'):self.bad.append(tag)
  if any(k.startswith('on') for k,v in attrs):self.bad.append('handler')
  for k in ('href','src'):
   if k in a and not(tag=='img' and k=='src' and (a[k] or '').startswith('data:image/jpeg;base64,')):self.bad.append('external')
  if tag=='img':self.images.append((a.get('alt'),a.get('src')))
def witness(html,pages):
 w=Witness();w.feed(html);need(not w.bad and len(w.images)==len(pages),'unsafe or incomplete edition')
 for (alt,url),p in zip(w.images,pages):
  b=base64.b64decode(url.split(',',1)[1],validate=True)
  need(alt==p['caption'] and sha(b)==p['sha256'],'incorrect page')
  with Image.open(io.BytesIO(b)) as im:need(im.format=='JPEG' and 0<im.width<=3000 and 0<im.height<=3000,'bad preview');im.load()
 return {'pages':len(pages),'exact_previews':True,'decoded':True,'external_links':False,'sha256':sha(html.encode())}
def local_modules(platform,store):
 sys.path.insert(0,str(platform))
 from room_shed import Rooms
 return Rooms(store/'shed',memory=store/'memory',workshop_db=store/'absent.sqlite3',fleet=store/'absent-fleet.sqlite3',source=platform.parent/'static-os/source/workshop/offline' if (platform.parent/'static-os/source/workshop/offline').exists() else P(os.environ['FOUNDRY_WORKSHOP']),node=P(shutil.which('node')))
def photo_desk(rooms,rid,store):
 rooms.check(rid,'first-light');obj=rooms.objects/rid
 sys.path.insert(0,str(obj))
 from first_light import Desk
 from types import SimpleNamespace as NS
 return Desk(NS(memory=NS(mem=NS(home=store/'memory')),fleet=NS(path=store/'absent-fleet.sqlite3')))
def prepare(platform,store):
 rooms=local_modules(platform,store);c=rooms.prepare('first-light',True)
 need(c['active_unchanged'] is None,'fresh instrument expected')
 # Actual explicit native admission; no unrelated apps.
 rooms.activate('first-light',c['id'],None,True);rooms.close()
 return rooms,c['id']
def build(platform,store,quarry,folder,title,confirmed):
 need(confirmed,'explicit local execution required');need(not store.exists(),'choose new work folder');store.mkdir(mode=0o700,parents=True)
 check_source();qr=inspect_quarry(quarry);routes=list(discover());rooms,rid=prepare(platform,store)
 d=photo_desk(rooms,rid,store);c=lambda op,**args:d.dispatch(op,args)
 p=c('preview',path=str(folder),count=30,source_id=None);r=c('scan',token=p['token'],confirmed=True)
 need(0<r['checked']<=12,'select 1–12 photos for first edition')
 photos=c('gallery',room=r['room'],page=1)['photos'];need(len(photos)==r['checked'],'gallery differs')
 for photo in photos:c('review',room=r['room'],photo=photo['id'],sha256=photo['sha256'],values={'status':'shortlist'})
 rec=c('handoff',room=r['room'],name=title,confirmed=True);k=c('keep',id=rec['manifest_sha256'],confirmed=True)
 need(c('return',id=k['id'])==rec,'native return mismatch')
 from first_light import room
 base=room(store/'memory',r['room'])/'handoffs'/rec['folder']
 pages=[]
 for path,h in sorted(rec['files'].items()):
  if path.startswith('previews/'):
   b=checked(base/path,base);need(sha(b)==h,'handoff preview changed');pages.append({'caption':f'Photograph {len(pages)+1}','sha256':h,'jpeg':base64.b64encode(b).decode()})
 need(len(pages)==len(photos),'missing native previews')
 packet={'schema':'static.foundry.photo-book/v1','publication':False,'title':title,'pages':pages}
 os.environ['GHOT_HOME']=str(store/'ghot-private');os.environ['GHOT_ADAPTER_MANIFESTS']=str(ROOT/'adapter-manifest.json')
 sys.path.insert(0,str(ROOT/'native/ghot'));from reference_node import execute
 task,receipt=execute('foundry.photo-book',packet,constraints={'network':'not-required','publication':False,'payload_sha256':sha(canon(packet))})
 need(receipt['status']=='ok',str(receipt.get('error')))
 out=receipt['output']['result'];html=out['html'];w=witness(html,pages);need(out['sha256']==w['sha256'] and out['pages']==w['pages'],'wrong adapter result')
 (store/'book.html').write_text(html,encoding='utf-8')
 from static_memory import MemoryHome
 mem=MemoryHome(store/'memory');report={'schema':'static.foundry.return/v1','room':r['room'],'photo_card':k['id'],'handoff_sha256':rec['manifest_sha256'],'book_sha256':w['sha256'],'pages':[{'caption':x['caption'],'sha256':x['sha256']} for x in pages],'tool':rid,'quarry':qr,'route_receipts':[x['receipt_sha256'] for x in routes],'ghot_receipt':receipt['receipt_id'],'witness':w,'publication':False}
 saved=mem.put(app='foundry-005',key=w['sha256'],kind='photo-book',title=title,summary=f"{len(pages)} private preview pages",payload=report,source={'native_photo_card':k['id']},visibility='private',confirmed=True)
 report['memory_card']=saved['id'];(store/'return.json').write_bytes(canon(report));return report
def allowed_room_path(n,room):
 prefix='memory/first-light-041/'+room+'/'
 if not n.startswith(prefix):return False
 tail=n[len(prefix):]
 return tail in ('room.json','photo_quarry.sqlite3') or bool(re.fullmatch(r'(thumbs/[0-9]+\.jpg|handoffs/[a-z0-9-]+-[0-9TZ]+/(handoff\.json|income_candidates\.csv|README\.txt|previews/[0-9a-f]{20}\.jpg))',tail))
def save(store,dest):
 need(not dest.exists(),'new save file required');r=load(store/'return.json');memory=store/'memory';from static_memory import MemoryHome
 # Only a dedicated work room is eligible; no unrelated app data copied.
 m=MemoryHome(memory);rows=m.rows(limit=300,history=True)
 need({x['app'] for x in rows}<={'first-light-041','foundry-005'} and len(rows)==2,'save only this dedicated work room')
 room=memory/'first-light-041'/r['room'];need(room.is_dir(),'native room missing')
 with tempfile.TemporaryDirectory() as t:
  tmp=P(t);backup=m.backup(str(tmp));files={'memory/memory.sqlite3':P(backup['path']).read_bytes(),'book.html':checked(store/'book.html',store),'return.json':checked(store/'return.json',store)}
  for f in room.rglob('*'):
   if f.is_file():
    rel=f.relative_to(memory).as_posix();need(not (f.name.endswith(('-wal','-shm'))),'close photo database first')
    need(allowed_room_path('memory/'+rel,r['room']),'Unexpected room file in work copy')
    if f.name=='photo_quarry.sqlite3':
     target=tmp/'photo.sqlite3'
     with contextlib.closing(sqlite3.connect(f.resolve().as_uri()+'?mode=ro',uri=True)) as db,contextlib.closing(sqlite3.connect(target)) as out:
      db.backup(out);need(out.execute('PRAGMA integrity_check').fetchone()[0]=='ok','photo database snapshot failed')
     files['memory/'+rel]=target.read_bytes()
    else:files['memory/'+rel]=checked(f,room)
  need(len(files)<=100 and sum(map(len,files.values()))<=32*1024**2,'work copy too large')
  manifest={'schema':'static.foundry.work-copy/v1','files':{n:sha(b) for n,b in files.items()},'activation_authority':False,'originals_included':False}
  with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED) as z:
   for n,b in files.items():z.writestr(n,b)
   z.writestr('manifest.json',canon(manifest))
 return {'bytes':dest.stat().st_size,'sha256':sha(dest.read_bytes()),'files':len(files)}
def restore(platform,store,archive):
 need(not store.exists(),'restore into a new empty work folder');check_source()
 with zipfile.ZipFile(archive) as z:
  m=json.loads(z.read('manifest.json'));need(m['schema']=='static.foundry.work-copy/v1' and m['activation_authority'] is False and m['originals_included'] is False,'wrong save contract')
  names=z.namelist();need(len(names)==len(set(names)) and set(names)==set(m['files'])|{'manifest.json'} and len(names)<=101 and sum(i.file_size for i in z.infolist())<=32*1024**2,'save bounds')
  r=json.loads(z.read('return.json'));room=r['room'];need(re.fullmatch('[a-f0-9]{32}',room),'bad room')
  files={}
  for n,h in m['files'].items():
   need(n in ('book.html','return.json','memory/memory.sqlite3') or allowed_room_path(n,room),'unapproved work-copy path')
   b=z.read(n);need(sha(b)==h,'work copy altered');files[n]=b
 # Build/admit locally; never inherit activation or GHoT keys.
 store.mkdir(mode=0o700,parents=True);rooms,rid=prepare(platform,store);need(rid==r['tool'],'required native instrument differs')
 for n,b in files.items():
  p=store/n;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(b)
 d=photo_desk(rooms,rid,store);out=d.dispatch('return',{'id':r['photo_card']});need(out['manifest_sha256']==r['handoff_sha256'],'native manifest differs');d.dispatch('handoff_zip',{'id':r['handoff_sha256']})
 from static_memory import MemoryHome
 mem=MemoryHome(store/'memory');need(mem.verify()['cards']==2,'saved cards differ')
 card=mem.read(r['memory_card'],'foundry-005');need(card['payload']=={k:v for k,v in r.items() if k!='memory_card'},'saved return differs')
 gal=d.dispatch('gallery',{'room':room,'page':1});need(len(gal['photos'])==len(r['pages']),'catalog missing')
 thumbs=d.dispatch('thumbs',{'room':room,'ids':[x['id'] for x in gal['photos']]})
 need(len(thumbs)==len(r['pages']),'thumbs unavailable')
 for encoded in thumbs.values():
  with Image.open(io.BytesIO(base64.b64decode(encoded,validate=True))) as image:image.load()
 html=(store/'book.html').read_text();w=witness(html,r['pages']);need(w==r['witness'],'book witness differs')
 return {'book_sha256':w['sha256'],'native_manifest_sha256':out['manifest_sha256'],'pages':w['pages'],'photo_card':r['photo_card'],'foundry_card':r['memory_card'],'rebuilt_tool':rid,'native_gallery':len(gal['photos']),'native_thumbnails':len(thumbs),'source_originals_not_in_bundle':True}
def main():
 p=argparse.ArgumentParser();p.add_argument('--platform',type=P,required=True);p.add_argument('--store',type=P,required=True)
 a=p.add_subparsers(dest='op',required=True);b=a.add_parser('build');b.add_argument('--quarry',type=P,required=True);b.add_argument('--photos',type=P,required=True);b.add_argument('--title',required=True);b.add_argument('--confirm',action='store_true');b=a.add_parser('save');b.add_argument('--file',type=P,required=True);b=a.add_parser('restore');b.add_argument('--file',type=P,required=True);b.add_argument('--confirm',action='store_true');v=p.parse_args()
 if v.op=='build':result=build(v.platform,v.store,v.quarry,v.photos,v.title,v.confirm)
 elif v.op=='save':
  # Import exact admitted runtime from the previously checked object.
  r=load(v.store/'return.json');rooms=local_modules(v.platform,v.store);photo_desk(rooms,r['tool'],v.store);result=save(v.store,v.file)
 else:
  need(v.confirm,'explicit restore required');result=restore(v.platform,v.store,v.file)
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
