"""Preservation-first host preflight. No USB/device APIs, acquisition or tool launching."""
from pathlib import Path,PurePosixPath
import os,re,stat,zipfile,shutil,hashlib,secrets,threading,time,json
import evidence_desk as E
GIB=1024**3
GUIDANCE='https://www.swgde.org/documents/published-complete-listing/18-f-003-2/'
SPECS=[('platform-tools',re.compile(r'(?i)^platform[-_. ]tools.*\.zip$'),re.compile(r'(?i)^adb(?:\.exe)?$')),('ALEAPP',re.compile(r'(?i)^aleapp.*\.zip$'),re.compile(r'(?i)^aleapp(?:\.exe)?$')),('PhotoRec / TestDisk',re.compile(r'(?i)^testdisk.*\.zip$'),re.compile(r'(?i)^(?:q?photorec|testdisk)(?:_win)?(?:\.exe)?$'))]
def safe_member(n):
 E.ensure(isinstance(n,str) and 0<len(n)<=400 and '\\' not in n and not n.startswith('/'),'Unsafe ZIP member path.')
 E.ensure(all(x not in ('','.','..') for x in n.rstrip('/').split('/')),'Unsafe ZIP path component.')
 parts=PurePosixPath(n).parts
 for p in parts:
  E.ensure(p.isascii() and not any(c in p for c in ':<>|?*"\x00') and p==p.strip(' .') and not re.fullmatch(r'(?i)(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?',p),'Unsafe or nonportable ZIP path.')
 return parts
def estimate(gib):
 if gib in ('',None):return None
 E.ensure(isinstance(gib,(str,int,float)) and not isinstance(gib,bool),'Enter expected acquisition size in GiB.')
 try:n=float(gib)
 except (TypeError,ValueError):raise ValueError('Use a valid expected GiB size.')
 E.ensure(0<n<=4000,'Use an expected size between 0 and 4000 GiB.')
 # Budget for incoming acquisition plus 2 copies plus analysis scratch. A conservative planning assumption, not device capacity or standard.
 incoming=int(n*GIB);return {'assumed_input_bytes':incoming,'needed_bytes':3*incoming+max(10*GIB,incoming//4),'basis':'Planning allowance: incoming acquisition + two copies + at least 10 GiB or 25% scratch. Actual examiner/tool requirement may be higher.'}
def host_check(folder,gib):
 p=E.abs_path(folder);E.ensure(p.is_dir(),'Choose an existing computer or external-drive folder, not device storage.')
 usage=shutil.disk_usage(p);plan=estimate(gib)
 return {'path':str(p),'free_bytes':usage.free,'total_bytes':usage.total,'estimate':plan,'space_status':'UNKNOWN_ESTIMATE' if plan is None else 'PLANNING_SPACE_OK' if usage.free>=plan['needed_bytes'] else 'INSUFFICIENT_PLANNING_SPACE','checked_utc':E.now(),'scope':'Host disk usage only. No phone or USB inspection.'}
def assessment(obs,host=None):
 E.ensure(isinstance(obs,dict) and set(obs)=={'model','power','lock','condition','purpose','removable','prior','examiner','permission','detached'},'Invalid observation form.')
 for key,opts in {'power':['off','on-unlocked','on-locked','unknown'],'lock':['none-reported','present','unknown'],'condition':['no-visible-damage-reported','damaged','unknown'],'purpose':['deleted-or-evidence','ordinary-current-files','unknown'],'removable':['reported-present','reported-absent','unknown'],'permission':[True,False],'detached':[True,False]}.items():
  E.ensure(obs[key] in opts and (type(obs[key]) is bool if key in ('permission','detached') else isinstance(obs[key],str)),'Invalid observed state.')
 E.ensure(isinstance(obs['model'],str) and len(obs['model'])<=120 and isinstance(obs['prior'],str) and len(obs['prior'])<=1000 and isinstance(obs['examiner'],str) and len(obs['examiner'])<=1000,'Observation notes too long.')
 reasons=[]
 if not obs['permission']:reasons.append('Authority to examine the device has not been confirmed.')
 if not obs['detached']:reasons.append('Current connection state is not confirmed. Do not change it for this form; seek examiner direction.')
 if obs['condition'] in ('damaged','unknown'):reasons.append('Device physical condition needs assessment; do not apply power to suspected damaged equipment.')
 if obs['power']=='off':reasons.append('Device reported off: preserve that state; do not power or attach just to identify it.')
 elif obs['power']=='unknown':reasons.append('Power state unknown: do not change it to answer the form.')
 elif obs['power']=='on-locked':reasons.append('Device reported on/locked: preserve state; do not make unlock attempts or change settings for this tool.')
 else:reasons.append('Device reported on/unlocked: do not restart, change settings or start USB sessions for this tool; seek preservation direction.')
 if obs['purpose']!='ordinary-current-files':reasons.append('Deleted or potentially evidentiary data: suitable acquisition method requires qualified examiner assessment before connection.')
 if obs['lock']=='none-reported':reasons.append('No screen lock reported does not establish encryption state or deep acquisition compatibility.')
 if not host:reasons.append('Computer destination and free-space estimate not checked.')
 elif host['space_status']!='PLANNING_SPACE_OK':reasons.append('Destination capacity is insufficient or unknown for planned acquisition and copies.')
 if not obs['examiner'].strip():reasons.append('No qualified acquisition plan recorded.')
 else:reasons.append('An operator-reported examiner plan is recorded; the Workshop has not validated its suitability or authority.')
 return {'decision':'HOLD — NO AUTOMATIC CONNECTION','reasons':reasons,'computer_preparation_allowed':True,'device_operations_allowed':False,'examiner_plan_recorded':bool(obs['examiner'].strip()),'next':'Prepare separate storage and trusted tools, keep device state, then follow a qualified examiner’s specific acquisition direction. Import the acquired output via Evidence Desk and run Assemble & timeline.','guidance':GUIDANCE}
def receipt(obs,host):
 gate=assessment(obs,host);body={'schema':'static.phone-dock-receipt/v1','recorded_utc':E.now(),'device_observations':obs,'host_check':host,'gate':gate,'authority':'NONE','boundary':'Operator-reported observations and host-only check. Not custody certification, device verification, or approval to connect.'}
 return {'body':body,'sha256':E.digest(body)}
def text_receipt(r):
 b=r['body'];o=b['device_observations'];h=b['host_check'] or {};g=b['gate']
 return '\n'.join(['PHONE DOCK — private preparation / examiner handoff','Recorded UTC: '+b['recorded_utc'],'Model (reported): '+(o['model'] or 'unknown'),'Power (reported): '+o['power'],'Screen lock (reported): '+o['lock'],'Condition (reported): '+o['condition'],'Removable storage (reported): '+o['removable'],'Purpose: '+o['purpose'],'Prior handling / attempts: '+(o['prior'] or 'unknown'),'Computer destination: '+h.get('path','not checked'),'Computer space status: '+h.get('space_status','unknown'),'Examiner-directed plan/reference (reported, not verified): '+(o['examiner'] or 'not yet recorded'),'',g['decision'],*['- '+x for x in g['reasons']],'','Request an appropriate preservation/acquisition method; record tool/version, method, source/output hashes when available, observed state and any changes. Do not send device passcodes or account credentials in this note.','Receipt SHA-256: '+r['sha256'],'Guidance: '+GUIDANCE,'No phone operations performed.'])
def portable_preview(raw,parent):
 p=E.abs_path(raw);d=E.abs_path(parent);E.ensure(p.is_file() and d.is_dir(),'Choose a local downloaded portable ZIP and an existing computer folder.')
 match=next((x for x in SPECS if x[1].fullmatch(p.name)),None);E.ensure(match,'Only a named Platform Tools, ALEAPP, or TestDisk portable ZIP is supported; installers are not run.')
 E.ensure(p.stat().st_size<=1024**3,'Package exceeds preview limit.')
 st=p.stat();sha=E.filehash(p);size=0;exes=[];seen=set(); files=[]
 with zipfile.ZipFile(p) as z:
  E.ensure(len(z.infolist())<=30000,'Too many ZIP entries.')
  for x in z.infolist():
   parts=safe_member(x.filename);key='/'.join(parts).casefold()
   E.ensure(key not in seen,'Duplicate or case-colliding ZIP member.');seen.add(key)
   mode=(x.external_attr>>16)&0xffff
   E.ensure(not stat.S_ISLNK(mode) and not x.flag_bits&1 and (not stat.S_IFMT(mode) or stat.S_ISDIR(mode) or stat.S_ISREG(mode)),'Encrypted member, link or special file refused.')
   if x.is_dir():continue
   size+=x.file_size;E.ensure(size<=3*GIB,'Portable package exceeds unpacked limit.')
   files.append({'path':'/'.join(parts),'size':x.file_size,'crc32':x.CRC})
   if match[2].fullmatch(parts[-1]):exes.append('/'.join(parts))
 E.ensure(exes,'Expected executable candidate not found in this package.')
 E.ensure((p.stat().st_size,p.stat().st_mtime_ns)==(st.st_size,st.st_mtime_ns),'Package changed while previewing.')
 return {'tool':match[0],'source':str(p),'parent':str(d),'sha256':sha,'source_bytes':st.st_size,'source_mtime_ns':st.st_mtime_ns,'total_unpacked_bytes':size,'count':len(files),'executable_candidates':exes,'members_digest':E.digest(files),'note':'Candidate names and byte hash are not publisher authentication. Confirm trusted origin before unpacking. No executable is launched.'}
def portable_unpack(preview,progress=lambda s:None):
 v=portable_preview(preview['source'],preview['parent']);E.ensure(v==preview,'ZIP or review changed; inspect again.')
 src=E.abs_path(v['source']);parent=E.abs_path(v['parent']);E.ensure(shutil.disk_usage(parent).free>v['total_unpacked_bytes']+16*1024**2,'Insufficient host space for this package.')
 dst=parent/('Phone-Tools-'+secrets.token_hex(8));dst.mkdir(mode=0o700);written=0; hashes=[]
 with zipfile.ZipFile(src) as z:
  for x in z.infolist():
   parts=safe_member(x.filename)
   if x.is_dir():continue
   p=dst.joinpath(*parts);E.ensure(E.under(p,dst),'Unsafe output path.');p.parent.mkdir(parents=True,exist_ok=True)
   h=hashlib.sha256();n=0
   with z.open(x) as f,p.open('xb') as o:
    for data in iter(lambda:f.read(E.CHUNK),b''):
     n+=len(data);E.ensure(n<=x.file_size,'ZIP member length overflow.');h.update(data);o.write(data)
    o.flush();os.fsync(o.fileno())
   E.ensure(n==x.file_size and E.filehash(p)==h.hexdigest(),'Unpacked member failed byte verification.')
   written+=1;hashes.append({'path':'/'.join(parts),'bytes':n,'sha256':h.hexdigest()});progress(f'Unpacked and checked {written} / {v["count"]} files; nothing launched.')
 E.ensure(E.filehash(src)==v['sha256'],'Source ZIP changed during unpacking.')
 output={'schema':'static.portable-tool-preparation/v1','recorded_utc':E.now(),'package':v,'folder':str(dst),'files':hashes,'executables':[str(dst.joinpath(*PurePosixPath(n).parts)) for n in v['executable_candidates']],'executed':False,'authority':'NONE','notice':'Tool package preserved and verified. No installer, program, device action or trust validation performed.'}
 out=dst/'WORKSHOP-tool-preparation-receipt.json';E.write_new(out,E.canonical({'body':output,'sha256':E.digest(output)})+'\n');return {'folder':str(dst),'executables':output['executables'],'receipt':str(out),'count':written,'executed':False}
class Dock:
 def __init__(self,evidence):self.evidence=evidence;self.lock=threading.Lock();self.host=None;self.current=None;self.preview=None;self.job={'state':'idle'}
 def dispatch(self,op,a):
  if op=='dock_job':
   with self.lock:return dict(self.job)
  if op=='dock_defaults':
   return {'documents':str(Path.home()/'Documents') if (Path.home()/'Documents').is_dir() else str(Path.home()),'downloads':str(Path.home()/'Downloads') if (Path.home()/'Downloads').is_dir() else str(Path.home())}
  with self.lock:
   E.ensure(self.job['state']!='running','A package preparation is still running.')
   if op=='dock_host':
    self.host=host_check(a['folder'],a.get('gib'));self.current=None;return self.host
   if op=='dock_evaluate':
    self.current=receipt(a['obs'],self.host if a.get('use_host') is True else None);return {'receipt':self.current,'text':text_receipt(self.current)}
   if op=='dock_save':
    E.ensure(self.current and a.get('confirmed') is True,'Review the current receipt first.')
    root=self.evidence.case();p=root/'05-custody'/('phone-dock-'+secrets.token_hex(8)+'.json');E.write_new(p,E.canonical(self.current)+'\n');return {'path':str(p),'sha256':self.current['sha256']}
   if op=='dock_event':
    root=self.evidence.case();E.ensure(a.get('confirmed') is True,'Confirm this is an actual reported handling event, not a plan.')
    note=E.clean(a.get('note'),1000);r={'schema':'static.phone-handling-report/v1','recorded_utc':E.now(),'note':note,'source':'operator-reported','phone_operations_performed_by_workshop':False,'authority':'NONE','dock_receipt_sha':self.current['sha256'] if self.current else None}
    p=root/'05-custody'/('phone-event-'+secrets.token_hex(8)+'.json');E.write_new(p,E.canonical({'body':r,'sha256':E.digest(r)})+'\n');return {'path':str(p)}
   if op=='dock_tools':return E.tools_inventory(a.get('folder') or None)
   if op=='dock_package_preview':
    self.preview=portable_preview(a['zip'],a['parent']);return self.preview
   if op=='dock_package_unpack':
    E.ensure(self.preview is not None and a.get('confirmed') is True and a.get('disconnected') is True and a.get('trusted') is True,'Review exact ZIP and confirm trusted origin and no phone connection.')
    v=self.preview;self.preview=None;self.job={'state':'running','progress':'Preparing portable files on host only'}
    def progress(s):
     with self.lock:self.job['progress']=s
    def worker():
     try:
      r=portable_unpack(v,progress)
      with self.lock:self.job={'state':'complete','result':r,'progress':'Package files checked; no execution performed.'}
     except Exception as e:
      with self.lock:self.job={'state':'failed','progress':str(e)[:300]+'; incomplete new folder may remain.'}
    threading.Thread(target=worker,daemon=True).start();return dict(self.job)
   raise ValueError('Unknown Phone Dock operation.')
