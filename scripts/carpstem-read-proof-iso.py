"""Minimal read-only ISO9660 primary volume directory extractor for known proof media."""
import sys,pathlib,struct,shutil,hashlib
p=pathlib.Path(sys.argv[1]);h=hashlib.sha256()
with p.open('rb') as stream:
 for chunk in iter(lambda:stream.read(1<<20),b''):h.update(chunk)
assert h.hexdigest()=='899a903b939230a3baeb29e8707c8f952a65774bb04d7bc066a19096d8ba9515', 'wrong ISO bytes'
if len(sys.argv)>2:assert not pathlib.Path(sys.argv[2]).exists(), 'fresh output only'
f=p.open('rb');f.seek(16*2048);d=f.read(2048);assert d[1:6]==b'CD001' and d[0]==1
def entry(b):
 size=b[0];return (int.from_bytes(b[2:6],'little'),int.from_bytes(b[10:14],'little'),b[25]&2, b[33:33+b[32]].decode('ascii',errors='replace').split(';')[0])
def walk(e,prefix=''):
 off,n,_,_=e;f.seek(off*2048);data=f.read(n);i=0
 while i<len(data):
  if not data[i]:i=(i//2048+1)*2048;continue
  raw=data[i:i+data[i]];i+=raw[0];e=entry(raw);name=e[-1]
  if name in ('\0','\1'):continue
  path=prefix+'/'+name
  if e[2]:yield from walk(e,path)
  else:yield path,e
for n,e in walk(entry(d[156:190])):
 print(n,e[1])
 if len(sys.argv)>2 and any(n.lower().endswith(x) for x in ('vmlinuz','initrd.gz','initramfs','rootfs.tar.gz','vmlinuz.;','vmlinuz.')):
  t=pathlib.Path(sys.argv[2],n.split('/')[-1].lower().rstrip('.'));t.parent.mkdir(exist_ok=True);f.seek(e[0]*2048)
  with t.open('wb') as of:
   left=e[1]
   while left:
    b=f.read(min(left,1<<20));of.write(b);left-=len(b)
