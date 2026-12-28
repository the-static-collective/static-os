#!/usr/bin/env python3
"""Actual offline recovery witness; run only on a new disposable HOME VM."""
import pathlib,urllib.request,urllib.parse,json,time,re,hashlib,base64,zipfile,io,sys,subprocess
from PIL import Image
P=pathlib.Path;H=P.home();RUN=H/'.static-home';ROOT=P('/opt/static-image-foundry')
assert P('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert P('/sys/block/vda/serial').read_text().strip()=='STATICHOME002'
assert 'static.imagefoundry.proof=1' in P('/proc/cmdline').read_text().split()
p=RUN/'index.html';url=None
def api(url,op,**args):
 u=urllib.parse.urlsplit(url);base=u.scheme+'://'+u.netloc
 hdr='X-Image-Key' if u.port==18774 else 'X-Apphouse-Key'
 req=urllib.request.Request(base+'/api',data=json.dumps({'op':op,**args}).encode(),headers={'Content-Type':'application/json','Origin':base,hdr:u.fragment})
 with urllib.request.urlopen(req,timeout=110) as r:return json.load(r)
for _ in range(160):
 try:
  doc=p.read_text();m=re.search(r'href="(http://127\.0\.0\.1:18774/#[A-Za-z0-9_-]+)"',doc)
  if m and 'Make an image' in doc and api(m[1],'ping')['service']=='image-foundry-007':url=m[1];break
 except (OSError,ValueError,KeyError):pass
 time.sleep(.5)
assert url
print('IMAGE_007_HOME_DOOR_FOUND',flush=True)
s=api(url,'status');assert s['engine']=='HOLD' and s['model']=='HOLD' and not s['jobs'] and not s['returns']
print('IMAGE_007_FRESH_NO_ENGINE_MODEL_OR_JOBS',flush=True)
work=ROOT/'synthetic-work-copy.zip'
with zipfile.ZipFile(work) as z:
 receipt=json.loads(z.read('result.json'));expected=z.read('output.png')
assert receipt['execution']=='CPU_ONLY_NATIVE' and receipt['generated_kind']=='DIFFUSION_GENERATED'
r=api(url,'restore',base64=base64.b64encode(work.read_bytes()).decode(),confirm=True);assert r['witness']==receipt['witness'] and not r['model_required_to_view']
out=api(url,'return-preview',id=r['id']);b=base64.b64decode(out['base64']);assert b==expected and hashlib.sha256(b).hexdigest()==receipt['witness']['sha256']
with Image.open(io.BytesIO(b)) as im:im.load();assert im.size==(receipt['parameters']['width'],receipt['parameters']['height'])
print('IMAGE_007_NATIVE_RETURN_EXACT_WITHOUT_WEIGHTS',flush=True)
mat=api(url,'receive',id=r['id'],confirm=True);assert mat['material']['kind']=='generated-diffusion' and mat['material']['original_photograph'] is False
sys.path.insert(0,'/opt/static-os/source/workshop/offline')
from static_memory import MemoryHome
mem=MemoryHome(H/'Static-Memory');card=mem.read(mat['memory_card'],'first-light-generated-007')
assert card['payload']==mat['material'] and not [x for x in mem.rows('first-light-041') if x['app']=='first-light-041']
print('IMAGE_007_GENERATED_DESK_MEMORY_NOT_ORIGINAL_PHOTOGRAPHY',flush=True)
# Actual Apphouse 007 catalog, delegates unchanged native ToolShed room; no source scan.
au=re.search(r'href="(http://127\.0\.0\.1:18766/#[A-Za-z0-9_-]+)"',p.read_text())[1]
a=api(au,'status');assert len(a['apps'])==14 and a['apps']['image-foundry']['state']=='ready'
assert api(au,'open',app='image-foundry',confirm=True)['url']==url
first=api(au,'prepare',app='first-light',release='001',confirm=True)
assert first['id']=='5ab89e17a2e59b347ed6455a4b81fead49b1f796bc6b2087f3438dfe6d407a85' and first['active_unchanged'] is None
api(au,'activate',app='first-light',id=first['id'],expected=None,confirm=True)
assert api(au,'status')['apps']['first-light']['state']=='ready'
print('IMAGE_007_APPHOUSE_NATIVE_TOOLSHED_DISTINCT_ROOM',flush=True)
# Original native Firefox harness, proof-only port.
import importlib.util
sys.path.insert(0,'/opt/static-toolshed')
spec=importlib.util.spec_from_file_location('old_native_browser','/opt/static-toolshed/browser-proof.py');native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)
f=native.Firefox()
try:
 f.navigate(p.as_uri())
 f.js('document.querySelector(\'a[href^="http://127.0.0.1:18774/"]\').click();return true')
 native.wait(lambda:f.js("return document.title==='Image Foundry' && document.querySelectorAll('#returns .job').length===1"),60)
 f.js("document.querySelector('#returns button').click();return true")
 native.wait(lambda:f.js("return document.querySelector('#preview img')?.complete && document.querySelector('#preview img').naturalWidth>0"),60)
 assert f.js("return [document.querySelector('#preview img').naturalWidth,document.querySelector('#preview img').naturalHeight]")==[receipt['parameters']['width'],receipt['parameters']['height']]
 f.js("document.getElementById('preview').scrollIntoView({block:'center'});return true")
 subprocess.run(['xdotool','key','F11'],check=False);time.sleep(4)
 print('IMAGE_007_BROWSER_RENDERED_REAL_RESTORED_IMAGE',flush=True);time.sleep(8)
finally:f.close()
record={'result_id':r['id'],'image_sha256':receipt['witness']['sha256'],'width':receipt['parameters']['width'],'height':receipt['parameters']['height'],'native_generated_memory_card':mat['memory_card'],'tool_shed_first_light':first['id'],'weights_present':False,'binary_present':False,'browser_decoded':True}
(RUN/'image-foundry-proof.json').write_text(json.dumps(record))
print('IMAGE_007_GUEST_PASS',flush=True)
