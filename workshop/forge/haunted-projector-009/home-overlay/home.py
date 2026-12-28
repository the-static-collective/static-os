#!/usr/bin/env python3
"""Render an offline entrance using live Workshop API; no auto-execution or private data transfer."""
import os,sys,pathlib,html,json,urllib.request,urllib.parse,time,stat
HOME=pathlib.Path.home()
SOURCE=pathlib.Path('/opt/static-os/source/workshop')
BASE=pathlib.Path('/opt/static-home')
RUN=HOME/'.static-home'
LOG=RUN/'workshop.log'
OUT=RUN/'index.html'
def session():
 for _ in range(120):
  if LOG.is_file():
   for line in LOG.read_text().splitlines():
    if line.startswith('WORKSHOP_URL='):
     url=urllib.parse.urlsplit(line.partition('=')[2])
     if url.scheme!='http' or url.hostname!='127.0.0.1' or url.port!=18765 or not url.fragment:raise RuntimeError('Not the expected local session')
     return 'http://127.0.0.1:18765',url.fragment
  time.sleep(.25)
 raise RuntimeError('Workshop did not start')
def api(origin,key,op,args={}):
 req=urllib.request.Request(origin+'/api',data=json.dumps({'op':'furnish_'+op,'args':args}).encode(),headers={'Content-Type':'application/json','Origin':origin,'X-Workshop-Key':key})
 with urllib.request.urlopen(req,timeout=60) as r:return json.load(r)
def write_atomic(path,data):
 tmp=path.with_suffix('.tmp')
 if tmp.exists():tmp.unlink()
 fd=os.open(tmp,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:f.write(data); f.flush();os.fsync(f.fileno())
 os.replace(tmp,path)
def proof(origin,key,mode):
 # Fixed synthetic specimen, only called by proof harness.
 specimen=RUN/'proof.json'
 state=api(origin,key,'status')
 if mode=='seed':
  assert not specimen.exists() and not state['history'], 'Proof requires a new empty home'
  api(origin,key,'prepare',{'kind':'knowledge','confirmed':True})
  data={'schema':'static.furnish.drive-notes/1','rows':[{'kind':'excerpt','source_id':'fictional-proof','url':'https://docs.google.com/document/d/fictional-proof/edit','title':'Fictional Community Garden','revision':'fixture-v1','start':1,'end':24,'text':'Plant mint near the path.'}]}
  import hashlib
  body=json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
  args={'kind':'knowledge','intent':'Find previous garden research','mode':'drive','query':'mint','packet':{'body':data,'sha256':hashlib.sha256(body).hexdigest()}}
  preview=api(origin,key,'preview',args)
  report=api(origin,key,'run',{'token':preview['token'],'confirmed':True})
  kept=api(origin,key,'keep',{'id':report['sha256'],'confirmed':True,'verdict':'helpful'})
  rid=kept['id']; assert len(rid)==64
  write_atomic(specimen,json.dumps({'id':rid,'report_sha256':report['sha256'],'args':args}))
  print('STATIC_HOME_SYNTHETIC_RESULT_KEPT',flush=True)
 elif mode=='return':
  assert specimen.is_file()
  witness=json.loads(specimen.read_text()); rows=state['history']
  assert len(rows)==1
  restored=api(origin,key,'return',{'id':witness['id']})
  assert restored['report']['sha256']==witness['report_sha256']
  p=api(origin,key,'preview',witness['args'])
  assert witness['id'] in p['prior_helpful']
  print('STATIC_HOME_REAL_MEMORY_AND_HELPFULNESS_RECALLED',flush=True)
def main():
 os.umask(0o077);origin,key=session()
 mode=sys.argv[1] if len(sys.argv)>1 else 'normal'
 if mode in ('seed','return'):proof(origin,key,mode)
 state=api(origin,key,'status');count=len(state['history'])
 persistent=os.environ.get('STATIC_HOME_PERSISTENT')=='1'
 replacements={'STATUS':'✓ Home connected · offline' if persistent else 'Live session · temporary','KEPT':str(count),'MEMORY_NOTE':'Your previous work is here.' if count else 'A place to begin.','PERSISTENCE':'Changes stay in your local home on the installed disk.' if persistent else 'Live session only: changes will be lost at shutdown. Export anything you want to keep.','WINDOWSEED':(SOURCE/'windowseed/WINDOWSEED.html').as_uri()}
 # ToolShed stays an independent loopback service. Existing file-origin books require explicit export/import.
 toolshed_log=RUN/'toolshed.log'; tool_url=None
 for _ in range(80):
  if toolshed_log.is_file():
   for line in toolshed_log.read_text().splitlines():
    if line.startswith('TOOLSHED_URL='):
     candidate=line.partition('=')[2]; parsed=urllib.parse.urlsplit(candidate)
     if parsed.scheme=='http' and parsed.netloc=='127.0.0.1:18768' and parsed.fragment:tool_url=candidate;break
  if tool_url:break
  time.sleep(.25)
 if not tool_url:raise RuntimeError('ToolShed session not available')
 replacements['TOOLSHED']=tool_url
 apphouse_url=None;apphouse_log=RUN/'apphouse.log'
 for _ in range(80):
  if apphouse_log.is_file():
   for line in apphouse_log.read_text().splitlines():
    if line.startswith('APPHOUSE_URL='):
     value=line.partition('=')[2];u=urllib.parse.urlsplit(value)
     if u.scheme=='http' and u.netloc=='127.0.0.1:18766' and u.fragment:
      try:
       req=urllib.request.Request('http://127.0.0.1:18766/api',data=b'{"op":"ping"}',headers={'Content-Type':'application/json','Origin':'http://127.0.0.1:18766','X-Apphouse-Key':u.fragment})
       with urllib.request.urlopen(req,timeout=2) as res:
        if json.load(res).get('platform')=='static-os':apphouse_url=value;break
      except (ValueError,OSError,KeyError):pass
  if apphouse_url:break
  time.sleep(.25)
 replacements['APPHOUSE']=apphouse_url or tool_url
 replacements['APPHOUSE_STATUS']='OPEN APPHOUSE' if apphouse_url else 'OPEN TOOLSHED'
 image_url=None;image_log=RUN/'image-foundry.log'
 for _ in range(80):
  if image_log.is_file():
   for line in image_log.read_text().splitlines():
    if line.startswith('IMAGE_FOUNDRY_URL='):
     candidate=line.partition('=')[2];u=urllib.parse.urlsplit(candidate)
     if u.scheme=='http' and u.netloc=='127.0.0.1:18774' and u.fragment:
      try:
       req=urllib.request.Request('http://127.0.0.1:18774/api',data=b'{"op":"ping"}',headers={'Content-Type':'application/json','Origin':'http://127.0.0.1:18774','X-Image-Key':u.fragment})
       with urllib.request.urlopen(req,timeout=2) as res:
        if json.load(res).get('service')=='image-foundry-007':image_url=candidate;break
      except (ValueError,OSError,KeyError):pass
  if image_url:break
  time.sleep(.25)
 replacements['IMAGE_FOUNDRY']=image_url or apphouse_url or tool_url
 replacements['IMAGE_FOUNDRY_STATUS']='OPEN IMAGE FOUNDRY' if image_url else 'REVIEW IN APPHOUSE'
 recording_url=None;recording_log=RUN/'recording-room.log'
 for _ in range(80):
  if recording_log.is_file():
   for line in recording_log.read_text().splitlines():
    if line.startswith('RECORDING_ROOM_URL='):
     candidate=line.partition('=')[2];u=urllib.parse.urlsplit(candidate)
     if u.scheme=='http' and u.netloc=='127.0.0.1:18775' and u.fragment:
      try:
       req=urllib.request.Request('http://127.0.0.1:18775/api',data=b'{"op":"ping"}',headers={'Content-Type':'application/json','Origin':'http://127.0.0.1:18775','X-Recording-Key':u.fragment})
       with urllib.request.urlopen(req,timeout=2) as res:
        if json.load(res).get('service')=='recording-room-008':recording_url=candidate;break
      except (ValueError,OSError,KeyError):pass
  if recording_url:break
  time.sleep(.25)
 replacements['RECORDING_ROOM']=recording_url or apphouse_url or tool_url
 replacements['RECORDING_ROOM_STATUS']='OPEN RECORDING ROOM' if recording_url else 'REVIEW IN APPHOUSE'
 projector_url=None;projector_log=RUN/'projector.log'
 for _ in range(80):
  if projector_log.is_file():
   for line in projector_log.read_text().splitlines():
    if line.startswith('PROJECTOR_URL='):
     candidate=line.partition('=')[2];u=urllib.parse.urlsplit(candidate)
     if u.scheme=='http' and u.netloc=='127.0.0.1:18776' and u.fragment:
      try:
       req=urllib.request.Request('http://127.0.0.1:18776/api',data=b'{"op":"ping"}',headers={'Content-Type':'application/json','Origin':'http://127.0.0.1:18776','X-Projector-Key':u.fragment})
       with urllib.request.urlopen(req,timeout=2) as res:
        if json.load(res).get('service')=='haunted-projector-009':projector_url=candidate;break
      except (ValueError,OSError,KeyError):pass
  if projector_url:break
  time.sleep(.25)
 replacements['PROJECTOR']=projector_url or apphouse_url or tool_url
 replacements['PROJECTOR_STATUS']='OPEN PROJECTOR' if projector_url else 'REVIEW IN APPHOUSE'
 try:
  t=urllib.parse.urlsplit(tool_url)
  request=urllib.request.Request('http://127.0.0.1:18768/api',data=b'{"op":"status"}',headers={'Content-Type':'application/json','Origin':'http://127.0.0.1:18768','X-ToolShed-Key':t.fragment})
  with urllib.request.urlopen(request,timeout=5) as response:ts=json.load(response)
  active=ts.get('active') or {}
  replacements['WINDOWSEED']='http://127.0.0.1:18767/' if active.get('state')=='ready' else tool_url
  replacements['WINDOWSEED_STATUS']='OPEN WINDOWSEED' if active.get('state')=='ready' else 'BUILD WINDOWSEED'
 except (ValueError,OSError,KeyError):
  replacements['WINDOWSEED']=tool_url;replacements['WINDOWSEED_STATUS']='REVIEW IN TOOLSHED'
 for name,path in {'WORKSHOP':'/','FURNISHED':'/furnished','MEMORY':'/memory-home','PHOTOS':'/first-light','PLANZ':'/planz'}.items():replacements[name]=origin+path+'#'+key
 # Discover the admitted rooms from the same private ToolShed session. Unadmitted doors go to the shelf.
 try:
  request=urllib.request.Request('http://127.0.0.1:18768/api',data=b'{"op":"rooms_status"}',headers={'Content-Type':'application/json','Origin':'http://127.0.0.1:18768','X-ToolShed-Key':urllib.parse.urlsplit(tool_url).fragment})
  with urllib.request.urlopen(request,timeout=90) as response:rooms=json.load(response)['rooms']
 except (ValueError,OSError,KeyError):rooms={}
 for slot,app in [('PHOTOS','first-light'),('FURNISHED','folder-check'),('RESEARCH','research')]:
  r=rooms.get(app) or {};replacements[slot]=r.get('launch_url') if r.get('state')=='ready' else tool_url
  replacements[slot+'_STATUS']='OPEN THE ROOM' if r.get('state')=='ready' else 'FURNISH THIS ROOM'
  # Count actual kept work in each admitted room, not instrument-preparation witnesses.
 # Read their native summary APIs under each room's own capability. No source scan.
 unavailable=0
 for app,port,prefix,field in [('first-light',18770,'firstlight_','returns'),('folder-check',18771,'house_','history'),('research',18772,'research_','returns')]:
  r=rooms.get(app) or {}
  if r.get('state')!='ready':
   if r.get('state')=='held':unavailable+=1
   continue
  try:
   url=urllib.parse.urlsplit(r['launch_url']);expected='127.0.0.1:'+str(port)
   if url.scheme!='http' or url.netloc!=expected or not url.fragment:raise ValueError('Invalid local room')
   room_origin='http://'+expected
   request=urllib.request.Request(room_origin+'/api',data=json.dumps({'op':prefix+'status','args':{}},separators=(',',':')).encode(),headers={'Content-Type':'application/json','Origin':room_origin,'X-Workshop-Key':url.fragment})
   with urllib.request.urlopen(request,timeout=15) as response:rr=json.load(response)
   rows=rr[field]
   if app=='folder-check':rows=[x for x in rows if x.get('kind')=='read-only-file-report']
   count+=len(rows)
  except (ValueError,OSError,KeyError,TypeError):unavailable+=1
 replacements['KEPT']=str(count)
 replacements['MEMORY_NOTE']='Room count unavailable.' if unavailable else 'Your previous work is here.' if count else 'A place to begin.'
 doc=(BASE/'porch.html').read_text()
 for k,v in replacements.items():doc=doc.replace('{{'+k+'}}',html.escape(v,quote=True))
 assert '{{' not in doc
 write_atomic(OUT,doc)
 print('STATIC_HOME_PORCH_READY',count,flush=True)
if __name__=='__main__':main()
