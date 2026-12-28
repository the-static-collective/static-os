"""Pin exact parent and reviewed runtime files into a small offline overlay lock."""
from pathlib import Path
import json,hashlib,argparse
P=Path(__file__).resolve().parent
a=argparse.ArgumentParser();a.add_argument('apphouse_006',type=Path);x=a.parse_args();old=x.apphouse_006
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r={}
for n in ('home.py','porch.html','start-home.sh'):
 r['opt/static-home/'+n]={'source':'home-overlay/'+n,'parent_sha256':h(old/'home-overlay'/n),'replacement_sha256':h(P/'home-overlay'/n)}
for n in ('apphouse.py','index.html','catalog.json'):
 r['opt/static-apphouse/'+n]={'source':'apphouse-overlay/'+n,'parent_sha256':h(old/n),'replacement_sha256':h(P/'apphouse-overlay'/n)}
platform={n:h(P/n) for n in ('image_foundry.py','cli.py','image-submit.py','adapter-manifest.json','engine-model-lock.json','foundry-005-discovery.json','web.py','index.html')}
donors={q.relative_to(P/'native').as_posix():h(q) for q in (P/'native').rglob('*.py') if '__pycache__' not in q.parts}
(P/'overlay-pins.json').write_text(json.dumps({'schema':'static.image-foundry.overlay/v1','parent':'6baefe18ad7930f330edae8cff39b835cc4eabb4','replacements':r,'platform':platform,'donors':donors},indent=2)+'\n')
