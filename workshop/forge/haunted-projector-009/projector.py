"""Static OS 009 Projector: small bounded cinema, native donor adapters and portable work."""
from pathlib import Path as P
import json,hashlib,os,sys,subprocess,time,uuid,re,fcntl,shutil,zipfile,tempfile,math,io
ROOT=P(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'native'));sys.path.insert(0,str(ROOT.parent/'image-foundry-007'))
from image_foundry import need,sha,canonical,atomic,read_json,digest_file,utc
from haunted_blender import flow_pantry,parts_harvester,stage_compost,moving_insert_stage,weakest_window_doctor
from PIL import Image,ImageDraw,ImageFilter
import array
FPS=24;W=640;H=360;SECONDS=60;MAX=64*1024**2
ID=re.compile(r'[0-9a-f]{32}\Z')
def hashfile(p):return digest_file(p.resolve(),MAX)
def run(args,cwd=None):
 subprocess.run(args,check=True,cwd=cwd,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL)
def ff(args):run(['ffmpeg','-nostdin','-v','error','-y','-filter_threads','2','-filter_complex_threads','2',*map(str,args)])
def probe(p):
 d=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)],text=True))
 v=next(x for x in d['streams'] if x['codec_type']=='video');a=next((x for x in d['streams'] if x['codec_type']=='audio'),None)
 ff(['-i',p,'-f','null','-'])
 return {'bytes':p.stat().st_size,'sha256':hashfile(p),'duration':float(d['format']['duration']),'width':v['width'],'height':v['height'],'video_codec':v['codec_name'],'audio_codec':a['codec_name'] if a else None,'frames':v.get('nb_frames'),'decoded':True}
def media_asset(p,kind):
 p=p.resolve();need(p.is_file() and p.stat().st_size<=MAX and not p.is_symlink(),'bounded selected source')
 if kind=='still':
  with Image.open(p) as im:im.load();need(im.size==(W,H),'640x360 source still')
 return {'path':p.name,'sha256':hashfile(p),'bytes':p.stat().st_size,'kind':kind}
def field_file(path):
 j=read_json(path,4*1024**2);need(j['schema']=='static.projector.field/v1' and j['frames']==FPS*SECONDS and j['fps']==FPS and len(j['visualSamples'])==FPS*SECONDS,'Exact field array')
 need(all(isinstance(x,(int,float)) and 0<=x<=.25 for x in j['visualSamples']),'Field envelope bound');return j
def make_aperture(source,out):
 # Exact original pane pixel crop; moving lights are new procedural illustration, not diffusion.
 im=Image.open(source).convert('RGB').crop((53,59,159,136)).resize((212,154),Image.Resampling.LANCZOS)
 n=96;tmp=out.parent/'aperture-raw.rgb'
 with tmp.open('wb') as f:
  for i in range(n):
   t=i/n*2*math.pi;glow=Image.new('RGBA',im.size,(0,0,0,0));draw=ImageDraw.Draw(glow)
   for k in range(4):
    x=30+43*k+9*math.sin(t+k*.8);y=39+26*k+7*math.cos(t*2+k*.5);r=3+1.5*math.sin(t+k)
    draw.ellipse((x-r*3,y-r*3,x+r*3,y+r*3),fill=(255,190,80,110));draw.ellipse((x-r,y-r,x+r,y+r),fill=(255,235,170,220))
   blurred=glow.filter(ImageFilter.GaussianBlur(2));frame=Image.alpha_composite(im.convert('RGBA'),blurred).convert('RGB');f.write(frame.tobytes())
 ff(['-f','rawvideo','-pix_fmt','rgb24','-s','212x154','-r','24','-i',tmp,'-c:v','libx264','-pix_fmt','yuv420p','-crf','23','-movflags','+faststart',out]);tmp.unlink();return probe(out)
def baseline(stills,audio,work,out):
 work.mkdir(parents=True,exist_ok=True);chapters=['I. THE ROOM','II. THE WATER','III. THE RETURN'];paths=[]
 for i,(p,title) in enumerate(zip(stills,chapters)):
  # First shot stays fixed so the aperture remains registered; remaining stills pan slowly.
  z='1' if i==0 else ('1+0.06*on/479' if i==1 else '1.06-0.06*on/479')
  # draw type in a tiny dark matte rather than cover the miniature.
  vf=f"scale=1280:720:flags=lanczos,zoompan=z='{z}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=480:s=640x360:fps=24,drawtext=fontcolor=0xf1debe:fontsize=16:text='{title}':x=28:y=328:enable='between(t,0,4.5)'"
  seg=work/f'chapter-{i}.mp4';ff(['-loop','1','-i',p,'-vf',vf,'-frames:v','480','-c:v','libx264','-preset','fast','-crf','25','-maxrate','430k','-bufsize','860k','-pix_fmt','yuv420p','-an',seg]);paths.append(seg)
 concat=work/'concat.txt';concat.write_text(''.join(f"file '{p.resolve()}'\n" for p in paths))
 ff(['-f','concat','-safe','0','-i',concat,'-stream_loop','-1','-i',audio,'-t','60','-map','0:v','-map','1:a','-c:v','copy','-af','afade=t=in:d=1.2,afade=t=out:st=57:d=3','-c:a','aac','-b:a','80k','-movflags','+faststart',out]);return probe(out)
def apply_field(base,field,work,out):
 j=field_file(field);cmd=work/'field.cmd';lines=[];prev=None
 for i,x in enumerate(j['visualSamples']):
  val=round(x*.34,7)
  if val!=prev:lines.append(f'{i/FPS:.9f} eq@field brightness {val:.7f};');prev=val
 cmd.write_text('\n'.join(lines)+'\n')
 # Native timing/samples, newly adapted visual brightness mapping, not a replacement algorithm.
 vf=f"sendcmd=f={cmd.resolve()},eq@field=brightness=0:eval=frame"
 ff(['-i',base,'-vf',vf,'-t','60','-c:v','libx264','-preset','fast','-crf','25','-maxrate','430k','-bufsize','860k','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart',out]);r=probe(out)
 return r,{'nativeSeed':j['nativeSeed'],'cues':j['cues'],'field_sha256':hashfile(field),'visual_adapter':'brightness = native cue envelope * depth * 0.34','nonzero_frame_count':sum(v>0 for v in j['visualSamples']),'commands':len(lines)}
def insert(base,source,work,out,box,start,end):
 work.mkdir(exist_ok=True,parents=True);incoming=work/'incoming';incoming.mkdir(exist_ok=True)
 copy=incoming/'aperture.mp4';shutil.copyfile(source,copy)
 # actual inherited flow → parts → dressing → Moving Insert Stage.
 f=flow_pantry.index_flow_folder(incoming,probe=True)
 parts_harvester.harvest_flow_manifest(f,incoming,work/'parts',still_count=3,loop_seconds=2.0,fragment_seconds=1.0)
 drawer=read_json(work/'parts'/'parts-drawer.json',16*1024**2)
 dressing=stage_compost.plan(drawer,width=W,height=H,duration_seconds=SECONDS)
 plan=moving_insert_stage.plan_from_dressing(dressing,width=W,height=H,fps=FPS,duration_seconds=SECONDS,max_inserts=1)
 need(len(plan['inserts'])==1,'Native parts did not produce a moving ingredient')
 row=plan['inserts'][0]
 # Explicit adapter selects the actual pane. Parent native dressing is untouched.
 parent=plan['id'];row.update(role='window',box=box,start=start,end=end,loop=True,mute=True)
 stripped={k:v for k,v in plan.items() if k!='id'};plan['id']='projector-aperture:'+sha(canonical(stripped))[:24]
 rc=moving_insert_stage.render(base,plan,out)
 # Record actual native source ingredient separately; no imaginary source authority.
 r=probe(out);portable={'native_parent_plan':parent,'native_plan':plan['id'],'receipt':rc,'selected_aperture':box,'time':[start,end],'original_clip_sha256':hashfile(source),'harvested_clip_sha256':row['sourceSha256'],'native_receipt_sha256':sha(canonical(rc))}
 atomic(work/'dressing-private.json',canonical(dressing));atomic(work/'plan-private.json',canonical(plan));atomic(work/'receipt-private.json',canonical(rc))
 # Preserve actual harvested bit for replay rather than force reharvest.
 bit=work/'moving-bit.mp4';shutil.copyfile(P(row['source']),bit);need(hashfile(bit)==row['sourceSha256'],'Native moving bit copied')
 return r,portable,bit
class Studio:
 def __init__(self,home):
  self.home=home.resolve();self.jobs=self.home/'jobs';self.projects=self.home/'projects';self.jobs.mkdir(mode=0o700,parents=True,exist_ok=True);self.projects.mkdir(mode=0o700,parents=True,exist_ok=True)
 def jobdir(self,j):need(isinstance(j,str) and ID.fullmatch(j),'Job id');return self.jobs/j
 def submit(self,p,confirmed):
  need(confirmed is True and isinstance(p,dict) and set(p)=={'schema','project','generation','source_manifest_sha256'} and p['schema']=='static.projector.screening-job/v1','Typed confirmed submission')
  need(re.fullmatch('[a-z0-9-]{1,60}',p['project']) and p['generation'] in (0,1,2,3,4) and re.fullmatch('[a-f0-9]{64}',p['source_manifest_sha256']),'Bounded screening')
  j=uuid.uuid4().hex;d=self.jobdir(j);d.mkdir(mode=0o700);r={'id':j,'state':'QUEUED','parameters':p,'created':utc(),'execution':'NONE','publication':False};atomic(d/'state.json',canonical(r));return r
 def submit_native(self,p,confirmed):
  need(confirmed is True,'Confirm queue')
  native=ROOT/'native'
  if not (native/'ghot/reference_node.py').is_file():native=ROOT.parent/'foundry-005/native'
  sys.path.insert(0,str(native/'capillary'));from capillary import select_capability
  w=read_json(ROOT/'foundry-005-discovery.json');route=select_capability('foundry.local-worker',w['radar'],w['declarations']);need(route['status']=='HELD_EXACT_SOURCE_CANDIDATE' and route['execution']=='NONE','Native holder')
  os.environ.update(GHOT_HOME=str(self.home/'ghot-private'),GHOT_ADAPTER_MANIFESTS=str(ROOT/'adapter-manifest.json'),PROJECTOR_HOME=str(self.home));sys.path.insert(0,str(native/'ghot'));from reference_node import execute
  task,r=execute('projector.screening.submit',{'schema':'static.projector.submission/v1','parameters':p,'confirmed':True},constraints={'queue_only':True,'execution':False,'publication':False})
  need(r['status']=='ok',str(r.get('error')));q=r['output']['result'];atomic(self.jobdir(q['id'])/'admission.json',canonical({'ghot_receipt':r['receipt_id'],'capillary_receipt':route['receipt_sha256'],'execution':'NONE'}));return q
 def run(self,j,selected_manifest,render,confirmed):
  need(confirmed is True,'Confirm bounded render')
  d=self.jobdir(j)
  with (self.home/'one-worker.lock').open('ab') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);q=read_json(d/'state.json');need(q['state']=='QUEUED','No automatic replay')
   need(sha(canonical(selected_manifest))==q['parameters']['source_manifest_sha256'],'Source manifest changed')
   if (d/'cancel').exists():q.update(state='CANCELLED');atomic(d/'state.json',canonical(q));return q
   q.update(state='RUNNING',execution='LOCAL_CPU');atomic(d/'state.json',canonical(q));start=time.monotonic()
   try:receipt=render()
   except BaseException as e:q.update(state='HOLD',reason=str(e)[:500],elapsed=round(time.monotonic()-start,3));atomic(d/'state.json',canonical(q));raise
   q.update(state='SUCCEEDED',receipt=receipt,elapsed=round(time.monotonic()-start,3));atomic(d/'state.json',canonical(q));return q
# Each screening work-copy is independently viewable; source material and tool/weights are separate.
SCREEN='static.projector.screenings/v1'
def valid_screening(rec,film):
 need(rec.get('schema')=='static.projector.screening-receipt/v1' and type(rec['generation']) is int and 0<=rec['generation']<=4 and rec['publication'] is False,'Screening contract')
 need(rec['film_sha256']==hashfile(film) and rec['witness']['sha256']==rec['film_sha256'],'Movie digest differs')
 actual=probe(film);need(actual==rec['witness'] and actual['duration']==60.0 and actual['frames']=='1440' and actual['decoded'],'Independent video witness differs')
 return actual
def screening_pack(proj,out,indices):
 v=proj/'versions';payload={}
 for i in indices:
  need(i in range(5),'Known screening');stem=f'gen-{i:03}';rec=read_json(v/(stem+'.json'));valid_screening(rec,v/(stem+'.mp4'))
  for ext in ('.json','.mp4'):payload[stem+ext]=(v/(stem+ext)).read_bytes()
 manifest={'schema':SCREEN,'project':'the-window-remembers','authority':'NONE','files':{k:sha(b) for k,b in payload.items()}}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for k,b in payload.items():z.writestr(k,b)
  z.writestr('manifest.json',canonical(manifest))
 return {'bytes':out.stat().st_size,'sha256':hashfile(out),'versions':indices}
def restore_screenings(archive,dest,confirmed):
 need(confirmed is True and archive.stat().st_size<=MAX,'Confirmed bounded screening copy')
 with zipfile.ZipFile(archive) as z:
  entries=z.infolist();names=[x.filename for x in entries];need(len(names)==len(set(names)) and 3<=len(names)<=11 and 'manifest.json' in names,'Unique entries')
  need(all(re.fullmatch(r'(?:manifest\.json|gen-00[0-4]\.(?:json|mp4))',x.filename) and not x.is_dir() and x.file_size<=MAX and (x.external_attr>>16)&0o170000!=0o120000 for x in entries) and sum(x.file_size for x in entries)<=MAX,'Unsafe archive')
  m=json.loads(z.read('manifest.json'));need(m['schema']==SCREEN and m['authority']=='NONE' and m['project']=='the-window-remembers' and set(m['files'])==set(names)-{'manifest.json'},'Manifest differs')
  data={k:z.read(k) for k in m['files']};need(all(sha(b)==m['files'][k] for k,b in data.items()),'Changed payload')
 with tempfile.TemporaryDirectory() as t:
  temp=P(t)
  for k,b in data.items():(temp/k).write_bytes(b)
  ids=[]
  for k in data:
   if k.endswith('.json'):
    r=read_json(temp/k);need(k==f"gen-{r['generation']:03}.json" and k.replace('.json','.mp4') in data,'Missing movie pair');valid_screening(r,temp/k.replace('.json','.mp4'));ids.append(r['generation'])
  need(len(data)==2*len(ids),'Unexpected movie')
  out=dest/'versions';out.mkdir(parents=True,exist_ok=True)
  for k,b in data.items():
   f=out/k;need(not f.exists() or f.read_bytes()==b,'Immutable version collision')
  for k,b in data.items():
   f=out/k
   if not f.exists():atomic(f,b)
 return sorted(ids)
def screening_rows(proj):
 rows=[]
 for p in sorted((proj/'versions').glob('gen-*.json')):
  if not re.fullmatch(r'gen-00[0-4]\.json',p.name):continue
  r=read_json(p);film=p.with_suffix('.mp4');need(hashfile(film)==r['film_sha256'],'Stored film changed');rows.append({**r,'receipt_sha256':hashfile(p)})
 return rows
def memory_projection(proj,synthetic_energy=None):
 rows=screening_rows(proj);verdicts=[]
 if synthetic_energy is None:
  if rows:
   film=proj/'versions'/f"gen-{rows[0]['generation']:03}.mp4"
   b=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(film),'-vn','-ac','1','-ar','8000','-f','f32le','-'])
   a=array.array('f');a.frombytes(b);a.byteswap() if sys.byteorder!='little' else None;synthetic_energy=min(1.0,math.sqrt(sum(x*x for x in a)/len(a))*3.0) if a else .5
  else:synthetic_energy=.5
 for p in sorted((proj/'verdicts').glob('*.json')):verdicts.append(read_json(p))
 payload={'screenings':rows,'verdicts':verdicts,'audio_energy':synthetic_energy}
 with tempfile.TemporaryDirectory() as t:
  inp=P(t)/'input.json';out=P(t)/'projection.json';inp.write_bytes(canonical(payload));subprocess.run(['node',str(ROOT/'memory.cjs'),str(inp),str(out)],check=True,stdin=subprocess.DEVNULL)
  result=read_json(out)
 atomic(proj/'projection.json',canonical(result));return result
def verdict(proj,generation,disposition,rating,retoast,confirmed,origin='local_explicit_input'):
 need(confirmed is True and disposition in ('keep','weird','compost') and type(rating) is int and 1<=rating<=5 and type(retoast) is bool and origin in ('local_explicit_input','synthetic_test'),'Confirmed bounded review')
 row=next(r for r in screening_rows(proj) if r['generation']==generation);vid=uuid.uuid4().hex;v={'schema':'static.projector.screening-verdict/v1','id':vid,'createdAt':utc(),'receiptSha256':row['receipt_sha256'],'disposition':disposition,'rating':rating,'wouldReToast':retoast,'origin':origin,'publication':False}
 atomic(proj/'verdicts'/(vid+'.json'),canonical(v));return {'verdict':v,'memory':memory_projection(proj)}
def keep_memory(proj,memory_home,confirmed,feedback=None):
 need(confirmed is True,'Explicit memory keep')
 if (ROOT/'native/memory-home/static_memory.py').is_file():sys.path.insert(0,str(ROOT/'native/memory-home'))
 else:sys.path.insert(0,'/opt/static-os/source/workshop/offline')
 from static_memory import MemoryHome
 m=MemoryHome(memory_home.resolve());p=memory_projection(proj);prior=m.head('haunted-projector-009','screenings')
 payload={'projection':p,'project':'the-window-remembers','feedback':feedback,'not_a_rated_take':feedback is not None}
 result=m.put(app='haunted-projector-009',key='screenings',kind='cinematic-projection',title='The Window Remembers',summary='Actual preserved screenings; specific aesthetic ratings remain voluntary.',payload=payload,visibility='private',source={'instrument':'Haunted Projector 009','projection_sha256':p['projection']['projectionSha256']},expected_parent=prior['id'] if prior else None,confirmed=True)
 return result
def restore_materials(archive,dest,confirmed):
 need(confirmed is True and archive.stat().st_size<=MAX,'Confirmed bounded material copy')
 with zipfile.ZipFile(archive) as z:
  entries=z.infolist();names=[x.filename for x in entries];need(len(names)==len(set(names)) and 3<=len(names)<=40 and 'manifest.json' in names,'Unique material paths')
  safe=lambda n: n in ('manifest.json','source-manifest.json','dream-source-manifest.json','screening-comparison.json','projection.json') or bool(re.fullmatch(r'assets/[a-z0-9-]{1,60}\.(?:png|wav|json|avi|mp4)',n))
  need(all(safe(x.filename) and not x.is_dir() and x.file_size<=MAX and (x.external_attr>>16)&0o170000!=0o120000 for x in entries) and sum(x.file_size for x in entries)<=MAX,'Unsafe material copy')
  m=json.loads(z.read('manifest.json'));need(m['schema']=='static.projector.materials/v1' and m['authority']=='NONE' and set(m['files'])==set(names)-{'manifest.json'},'Material manifest')
  files={n:z.read(n) for n in m['files']};need(all(sha(b)==m['files'][k] for k,b in files.items()),'Material bytes changed')
  for mn in ('source-manifest.json','dream-source-manifest.json'):
   x=json.loads(files[mn]);need(x['schema']=='static.projector.source/v1' and x['project']=='the-window-remembers' and not x['publication'],'Project manifest')
   for k,v in x['sources'].items():need('assets/'+k in files and sha(files['assets/'+k])==v['sha256'],'Source differs')
  for n,b in files.items():
   if n.endswith('.png'):
    with Image.open(io.BytesIO(b)) as im:im.load();need(im.size==(W,H),'Image dimensions')
   destf=dest/('reference-projection.json' if n=='projection.json' else n);need(not destf.exists() or destf.read_bytes()==b,'Existing material differs')
  for n,b in files.items():
   q=dest/('reference-projection.json' if n=='projection.json' else n)
   if not q.exists():atomic(q,b)
 return {'materials':len(files),'authority':'NONE','originals_preserved':True}
