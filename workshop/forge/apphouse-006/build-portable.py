"""Rebuild the two pinned Windowseed portable releases from the checked source tree."""
import argparse,pathlib,tempfile,shutil,json,hashlib
from apphouse import Apphouse,HERE,regular,sha,need
P=pathlib.Path
def main():
 p=argparse.ArgumentParser();p.add_argument('windowseed_source',type=P);a=p.parse_args();src=a.windowseed_source.resolve()
 lock=json.loads((HERE/'windowseed-native-catalog.json').read_text());releases=lock['apps']['windowseed']['releases']
 target=HERE/'windowseed-source'
 if not target.exists():
  target.mkdir()
  for r in releases.values():
   for row in r['inputs']:
    b=regular(src/row['source'],src);need(sha(b)==row['sha256'],'Pinned native input differs')
    t=target/row['source'];t.parent.mkdir(parents=True,exist_ok=True)
    if t.exists():need(t.read_bytes()==b,'Conflicting native input')
    else:t.write_bytes(b)
 with tempfile.TemporaryDirectory() as t:
  app=Apphouse(P(t)/'home',platform='desktop')
  for version in releases:
   b=app.prepare('windowseed',version,True,rebuild=True,source=target);rec=app.check('windowseed',b['id'])
   q=HERE/'portable'/'windowseed'/version;q.mkdir(parents=True,exist_ok=True)
   data=(app.objects/b['id']/'index.html').read_bytes();need(sha(data)==rec['files']['index.html'],'Build differs')
   out=q/'index.html'
   if out.exists():need(out.read_bytes()==data,'Existing portable file differs; keep it')
   else:out.write_bytes(data)
   receipt=q/'receipt.json'
   if receipt.exists():need(json.loads(receipt.read_text())==rec['native_receipt'],'Receipt differs')
   else:receipt.write_text(json.dumps(rec['native_receipt'],indent=2))
   print(version,sha(data))
if __name__=='__main__':main()
