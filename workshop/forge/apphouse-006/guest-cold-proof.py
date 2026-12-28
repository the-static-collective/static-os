import pathlib,urllib.request,urllib.parse,json,time,re,hashlib
assert pathlib.Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert pathlib.Path('/sys/block/vda/serial').read_text().strip()=='STATICHOME002'
assert 'static.apphouse.proof=1' in pathlib.Path('/proc/cmdline').read_text().split()
H=pathlib.Path.home();R=H/'.static-home';p=R/'index.html';url=None
for _ in range(140):
 try:
  doc=p.read_text();m=re.search(r'href="(http://127\.0\.0\.1:18766/#[A-Za-z0-9_-]+)"',doc)
  if m and 'All my apps' in doc:
   candidate=m[1];key=urllib.parse.urlsplit(candidate).fragment
   req=urllib.request.Request('http://127.0.0.1:18766/api',data=b'{"op":"ping"}',headers={'Content-Type':'application/json','Origin':'http://127.0.0.1:18766','X-Apphouse-Key':key})
   with urllib.request.urlopen(req,timeout=2) as res:
    if json.load(res).get('platform')=='static-os':url=candidate;break
 except (OSError,ValueError,KeyError):pass
 time.sleep(.5)
assert url,'HOME apphouse door unavailable'
print('APPHOUSE_006_HOME_DOOR_FOUND',flush=True)
def api(op,**args):
 req=urllib.request.Request('http://127.0.0.1:18766/api',data=json.dumps({'op':op,**args}).encode(),headers={'Content-Type':'application/json','Origin':'http://127.0.0.1:18766','X-Apphouse-Key':urllib.parse.urlsplit(url).fragment})
 with urllib.request.urlopen(req,timeout=110) as r:return json.load(r)
s=api('status');assert s['platform']=='static-os' and len(s['apps'])==13
print('APPHOUSE_006_NATIVE_CATALOG_13',flush=True)
previous=json.loads((R/'apphouse-proof.json').read_text())
assert s['apps']['first-light']['active']==previous['native_first_light'] and s['apps']['first-light']['state']=='ready'
assert s['apps']['goatnote']['active']['id']==previous['goatnote_id'] and s['apps']['goatnote']['state']=='ready'
assert s['apps']['research']['state']=='recoverable'
first={'id':previous['native_first_light']};g={'id':previous['goatnote_id']}
print('APPHOUSE_006_COLD_REGISTRY_EXACT',flush=True)
out=api('open',app='goatnote',confirm=True)
with urllib.request.urlopen(out['url'],timeout=10) as r:
 b=r.read();assert b'<title>GOATnote' in b
print('APPHOUSE_006_GOATNOTE_EXACT_LOCAL_ORIGIN',flush=True)
r={'native_first_light':first['id'],'goatnote_id':g['id'],'goatnote_sha256':hashlib.sha256(b).hexdigest(),'catalog_apps':13,'home_link':True}
(R/'apphouse-proof.json').write_text(json.dumps(r))
print('APPHOUSE_006_GUEST_PASS',flush=True)
