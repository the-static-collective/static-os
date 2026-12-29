"""Build a fresh RAM-only guest from selected original Static OS proof runtime and host public toolchain.
No host disk/source tree, no old OS project folders or personal data."""
import argparse,gzip,hashlib,io,json,os,pathlib,stat,subprocess
P=pathlib.Path
p=argparse.ArgumentParser();p.add_argument('original_initrd',type=P);p.add_argument('staged_seed',type=P);p.add_argument('output',type=P);p.add_argument('--manifest',type=P,required=True)
a=p.parse_args();infile=a.original_initrd;stage=a.staged_seed;out=a.output
assert not out.exists() and not a.manifest.exists()
seen=set();records={};ino=1
def retain(n):
 if n.startswith('./'):n=n[2:]
 return n in ('','.', 'bin','sbin','lib','lib64','usr','usr/bin','usr/lib','usr/lib64','dev','proc','sys','tmp') or n.startswith(('usr/lib/x86_64-linux-gnu/','usr/lib/python3.13/','usr/lib/python3/','usr/lib64/','usr/share/nodejs/')) or n in ('usr/lib/x86_64-linux-gnu','usr/lib/python3.13','usr/lib/python3','usr/share','usr/share/nodejs') or (n.startswith('usr/bin/') and (n.split('/')[-1] in ('busybox','node','nodejs','python3','python3.13','sh','cat','rm','cp','ls','mkdir','chmod','mount','umount','uname','sha256sum','sync','poweroff','head','cut','true','false','printf','echo','grep','test','sleep','env')))
with gzip.open(infile,'rb') as f,gzip.GzipFile(filename=str(out),mode='wb',mtime=0,compresslevel=5) as g:
 def write(n,mode,data,source):
  global ino
  n=n.removeprefix('./')
  if not n or n in seen:return
  seen.add(n);nb=n.encode()+b'\0';size=len(data);h=b'070701'+''.join(f'{v:08x}' for v in [ino,mode,0,0,1,0,size,0,0,0,0,len(nb),0]).encode();ino+=1
  g.write(h+nb+b'\0'*((-len(h)-len(nb))%4)+data+b'\0'*((-size)%4))
  records[n]={'source':source,'mode':oct(mode),'size':size,'sha256':hashlib.sha256(data).hexdigest()}
 def parent(n):
  pp=P(n).parent
  if str(pp) not in ('.','/') and str(pp) not in seen:parent(str(pp));write(str(pp),stat.S_IFDIR|0o755,b'','new parent')
 while True:
  h=f.read(110)
  if not h:break
  assert h[:6] in (b'070701',b'070702')
  ino0,mode,uid,gid,nlink,mt,size,dm,dn,rm,rn,ns,ck=[int(h[6+8*i:14+8*i],16) for i in range(13)]
  n=f.read(ns)[:-1].decode();f.read((-110-ns)%4);data=f.read(size);f.read((-size)%4)
  if n=='TRAILER!!!':break
  if retain(n):write(n,mode,data,'Static OS Proof 001 v3 initrd')
 def add_host(q):
  # Explicitly selected public toolchain paths only.
  n=str(q).lstrip('/');parent(n)
  if q.is_symlink():write(n,stat.S_IFLNK|0o777,os.readlink(q).encode(),'host public toolchain link')
  elif q.is_dir():
   write(n,stat.S_IFDIR|0o755,b'','host public toolchain')
   for c in sorted(q.iterdir()):add_host(c)
  elif q.is_file():write(n,stat.S_IFREG|(q.stat().st_mode&0o777),q.read_bytes(),'host public toolchain')
 for name in ('/usr/bin/x86_64-linux-gnu-gcc-14','/usr/bin/x86_64-linux-gnu-as','/usr/bin/x86_64-linux-gnu-ld.bfd','/usr/bin/x86_64-linux-gnu-ld','/usr/bin/x86_64-linux-gnu-nm','/usr/bin/x86_64-linux-gnu-objcopy','/usr/bin/x86_64-linux-gnu-ar','/usr/bin/x86_64-linux-gnu-ranlib','/usr/bin/x86_64-linux-gnu-strip','/usr/lib/gcc/x86_64-linux-gnu/14','/usr/libexec/gcc/x86_64-linux-gnu/14/cc1','/usr/libexec/gcc/x86_64-linux-gnu/14/collect2','/usr/libexec/gcc/x86_64-linux-gnu/14/liblto_plugin.so','/usr/include','/usr/lib/linux/uapi'):
  add_host(P(name))
 for name,target in [('usr/bin/cc','x86_64-linux-gnu-gcc-14'),('usr/bin/gcc','x86_64-linux-gnu-gcc-14'),('usr/bin/as','x86_64-linux-gnu-as'),('usr/bin/ld','x86_64-linux-gnu-ld')]:write(name,stat.S_IFLNK|0o777,target.encode(),'explicit compiler alias')
 lib=P('/usr/lib/x86_64-linux-gnu')
 for glob in ('libisl.so.23*','libmpc.so.3*','libmpfr.so.6*','libgmp.so.10*','libbfd-2.44-system.so','libctf.so.0*','libjansson.so.4*','libsframe.so.1*','*crt*.o','libc.so','libc_nonshared.a','libgcc_s.so.1'):
  for x in sorted(lib.glob(glob)):add_host(x)
 for x in sorted(stage.rglob('*')):
  n=x.relative_to(stage).as_posix();parent(n)
  if x.is_dir():write(n,stat.S_IFDIR|0o755,b'','new guest seed')
  elif x.is_file():write(n,stat.S_IFREG|(x.stat().st_mode&0o777),x.read_bytes(),'new guest seed')
  else:raise ValueError('unexpected staged path')
 assert not any(n.startswith('opt/') or n.endswith('/construct.c') for n in seen)
 write('TRAILER!!!',0,b'','trailer')
a.manifest.write_text(json.dumps({'schema':'carpstem.guest-file-manifest/v1','source_initrd_sha256':hashlib.sha256(infile.read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'records':records},indent=2))
print('Guest initramfs bytes',out.stat().st_size,'files',len(records))
