"""Fresh disposable Static OS proof only, no engine/model installed or personal material."""
import pathlib,urllib.request,urllib.parse,json,time,re,hashlib,base64,zipfile,sys,subprocess,importlib.util
P=pathlib.Path;H=P.home();RUN=H/'.static-home';ROOT=P('/opt/static-recording-room')
assert P('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert P('/sys/block/vda/serial').read_text().strip()=='STATICHOME002'
assert 'static.recording.proof=1' in P('/proc/cmdline').read_text().split()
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
print('REC008_HOME_DOOR',flush=True)
s=api(url,'status');assert s['custody']=='HOLD' and not s['jobs'] and not s['sessions']
print('REC008_NO_MODEL_ENGINE_OR_SESSIONS',flush=True)
work=ROOT/'synthetic-work-copy.zip'
with zipfile.ZipFile(work) as z:
 expected=z.read('mix.wav');manifest=json.loads(z.read('manifest.json'))
 assert not any(n.endswith('.gguf') or 'ace-lm' in n or 'ace-synth' in n for n in z.namelist())
r=api(url,'restore',base64=base64.b64encode(work.read_bytes()).decode(),confirm=True);sid=r['session_sha256'];assert r['mix']['sha256']==manifest['mix_sha256'] and r['editable'] and not r['model_required']
out=api(url,'listen',id=sid);assert base64.b64decode(out['base64'])==expected
m=api(url,'session',id=sid);assert len(m['meta']['tracks'])==3 and 'play-score.json' in m['scores'] and 'answer-score.json' in m['scores']
print('REC008_EXACT_MIX_AND_EDITABLE_SCORES_RESTORED',flush=True)
au=re.search(r'href="(http://127\.0\.0\.1:18766/#[A-Za-z0-9_-]+)"',p.read_text())[1]
a=api(au,'status');assert len(a['apps'])==15 and a['apps']['recording-room']['state']=='ready' and a['apps']['image-foundry']['state']=='ready'
assert api(au,'open',app='recording-room',confirm=True)['url']==url
print('REC008_APPHOUSE_NATIVE_SIBLING',flush=True)
sys.path.insert(0,'/opt/static-toolshed');spec=importlib.util.spec_from_file_location('native_browser','/opt/static-toolshed/browser-proof.py');native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)
f=native.Firefox()
try:
 f.navigate(p.as_uri());f.js('document.querySelector(\'a[href^="http://127.0.0.1:18775/"]\').click();return true')
 try:
  native.wait(lambda:f.js("return document.title==='Recording Room' && document.querySelectorAll('#sessions button').length===1"),15)
 except RuntimeError:
  # The browser may have started on an older document while HOME was still writing.
  print('REC008_CLICK_DIAGNOSTIC',f.js("return {title:document.title,origin:location.origin,status:document.getElementById('message')?.textContent||'',sessions:document.querySelectorAll('#sessions button').length}"),flush=True)
  f.navigate(url)
  native.wait(lambda:f.js("return document.title==='Recording Room' && document.querySelectorAll('#sessions button').length===1"),70)
 f.js("document.querySelector('#sessions button').click();return true");native.wait(lambda:f.js("return document.querySelectorAll('#tracks .track').length===3"),100)
 f.js("document.getElementById('listen').click();return true");native.wait(lambda:f.js("return document.querySelector('#audio').readyState>=2 && document.querySelector('#audio').duration>9"),100)
 seconds=f.js("return document.querySelector('#audio').duration");assert abs(seconds-9.6)<.04
 f.js("document.getElementById('editor').scrollIntoView({block:'center'});return true");subprocess.run(['xdotool','key','F11'],check=False);time.sleep(3)
 print('REC008_BROWSER_DECODED_PLAYABLE_WAV',flush=True);time.sleep(5)
 # Real editable revision via the ordinary desk; ancestor remains.
 f.js("document.querySelector('#tracks .gain').value='100';document.getElementById('save').click();return true")
 native.wait(lambda:f.js("return document.getElementById('sessionTitle').textContent.endsWith('v1')"),150)
 s=api(url,'status');assert len(s['sessions'])==2
 changed=next(x for x in s['sessions'] if x['revision']==1);out2=api(url,'listen',id=changed['id']);assert out2['witness']['sha256']!=r['mix']['sha256']
 assert api(url,'listen',id=sid)['witness']['sha256']==r['mix']['sha256']
 print('REC008_BROWSER_ARRANGEMENT_REVISION_PRESERVED_ANCESTOR',flush=True)
finally:f.close()
print('REC008_GUEST_PASS',flush=True)
