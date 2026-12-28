"""Cold return on the stopped disposable proof disk; source work copy removed."""
import pathlib,urllib.request,urllib.parse,json,time,re,hashlib,base64,sys,subprocess,importlib.util
P=pathlib.Path;H=P.home();RUN=H/'.static-home';ROOT=P('/opt/static-recording-room')
assert P('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert P('/sys/block/vda/serial').read_text().strip()=='STATICHOME002'
assert 'static.recording.proof=1' in P('/proc/cmdline').read_text().split()
assert not (ROOT/'synthetic-work-copy.zip').exists()
def api(url,op,**args):
 u=urllib.parse.urlsplit(url);base=u.scheme+'://'+u.netloc;hdr='X-Recording-Key' if u.port==18775 else 'X-Apphouse-Key'
 req=urllib.request.Request(base+'/api',data=json.dumps({'op':op,**args}).encode(),headers={'Content-Type':'application/json','Origin':base,hdr:u.fragment})
 with urllib.request.urlopen(req,timeout=180) as r:return json.load(r)
p=RUN/'index.html';url=None
for _ in range(200):
 try:
  m=re.search(r'href="(http://127\.0\.0\.1:18775/#[A-Za-z0-9_-]+)"',p.read_text())
  if m and 'Make music' in p.read_text() and api(m[1],'ping')['service']=='recording-room-008':url=m[1];break
 except (OSError,ValueError,KeyError):pass
 time.sleep(.5)
assert url
s=api(url,'status');assert s['custody']=='HOLD' and not s['jobs'] and len(s['sessions'])==1
sid=s['sessions'][0]['id'];assert sid=='bb94f256d28ca24f99c9c3a6dafb57729ef47221c0baa759890ea5fd5cbeb671'
print('REC008_COLD_SESSION_PRESENT_NO_ENGINE_MODEL_OR_SOURCE_ARCHIVE',flush=True)
sys.path.insert(0,'/opt/static-toolshed');spec=importlib.util.spec_from_file_location('native_browser','/opt/static-toolshed/browser-proof.py');native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)
f=native.Firefox()
try:
 f.navigate(p.as_uri());f.js('document.querySelector(\'a[href^="http://127.0.0.1:18775/"]\').click();return true')
 native.wait(lambda:f.js("return document.title==='Recording Room' && document.querySelectorAll('#sessions button').length===1"),60)
 print('REC008_COLD_HOME_DOOR_BROWSER',flush=True)
 f.js("document.querySelector('#sessions button').click();return true");native.wait(lambda:f.js("return document.querySelectorAll('#tracks .track').length===3"),180)
 f.js("document.getElementById('listen').click();return true");native.wait(lambda:f.js("return document.querySelector('#audio').readyState>=2 && document.querySelector('#audio').duration>9"),120)
 seconds=f.js("return document.querySelector('#audio').duration");assert abs(seconds-9.6)<.04
 f.js("document.getElementById('editor').scrollIntoView({block:'center'});return true");subprocess.run(['xdotool','key','F11'],check=False);time.sleep(3)
 print('REC008_BROWSER_DECODED_PLAYABLE_WAV',flush=True);time.sleep(5)
 f.js("document.querySelector('#tracks .gain').value='100';document.getElementById('save').click();return true")
 native.wait(lambda:f.js("return document.getElementById('sessionTitle').textContent.endsWith('v1')"),180)
 s=api(url,'status');assert len(s['sessions'])==2;changed=next(x for x in s['sessions'] if x['revision']==1)
 new=api(url,'listen',id=changed['id']);orig=api(url,'listen',id=sid)
 assert orig['witness']['sha256']=='5644228e9c2496fbbb8f9627f958e80176ef26f737d12272bd0fe05bed6e9a11' and new['witness']['sha256']!=orig['witness']['sha256']
 print('REC008_BROWSER_ARRANGEMENT_REVISION_PRESERVED_ANCESTOR',flush=True)
finally:f.close()
print('REC008_COLD_GUEST_PASS',flush=True)
