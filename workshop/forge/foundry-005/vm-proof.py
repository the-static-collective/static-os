"""Reproduce 005 fresh-file proof, never a real disk. Requires QEMU, xorriso and e2fsprogs."""
import argparse,pathlib,hashlib,shutil,subprocess
P=pathlib.Path;HERE=P(__file__).resolve().parent
ISO='b11107c18b1d7da4ac8b45d327f2fc76c60b7b4e58f9ddeb0d765493503ba677'
INIT='c67d413c1591e31861a0e6bc5495bde64a17be6d7c6c07fd3a30bb56f849c4f7'
WORK='3da98d86cdf94924575a6bf84edf6258d96dd903deb25744b880e153fd3ec085'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def run(cmd,**kw):return subprocess.run([str(x) for x in cmd],check=True,**kw)
def main():
 p=argparse.ArgumentParser();p.add_argument('iso',type=P);p.add_argument('synthetic_work_copy',type=P);p.add_argument('output',type=P);p.add_argument('--forge',type=P,required=True,help='checked Static OS workshop/forge directory');p.add_argument('--qemu',default='qemu-system-x86_64');p.add_argument('--firmware',type=P);p.add_argument('--xorriso',default='xorriso');p.add_argument('--debugfs',default='debugfs');p.add_argument('--e2fsck',default='e2fsck');a=p.parse_args()
 iso=a.iso.resolve();w=a.synthetic_work_copy.resolve();assert iso.is_file() and sha(iso)==ISO and w.is_file() and sha(w)==WORK
 d=a.output.resolve();assert not any(c.isspace() for c in str(d)),'use a new path without whitespace for debugfs';d.mkdir()
 disk=d/'fresh.raw'
 with disk.open('xb') as f:f.truncate(3*1024**3)
 boot=d/'boot';run([a.xorriso,'-osirrox','on','-indev',iso,'-extract','/boot',boot],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 def boot_vm(mode):
  cmd=[a.qemu,'-machine','pc,accel=tcg','-m','2600','-smp','4','-display','none','-vga','std','-nic','none','-no-reboot','-drive',f'file={disk},if=none,id=proofdisk,format=raw','-device','virtio-blk-pci,drive=proofdisk,serial=STATICHOME002','-kernel',boot/'vmlinuz','-initrd',boot/'initrd.gz','-serial',f'file:{d/mode}.log','-monitor','none']
  if a.firmware:cmd+=['-L',a.firmware]
  if mode=='install':cmd+=['-cdrom',iso,'-append','console=ttyS0,115200 static.home.install=1 quiet']
  else:cmd+=['-append','console=ttyS0,115200 static.home.installed=1 static.foundry.proof=1 quiet']
  run(cmd,timeout=360)
  return (d/(mode+'.log')).read_text(errors='replace')
 log=boot_vm('install');assert 'STATIC_HOME_INSTALL_OK' in log and 'rootfs.tar.gz: OK' in log
 part=d/'part.img';run(['dd',f'if={disk}',f'of={part}','bs=1M','skip=1','conv=sparse','status=none'])
 check=subprocess.run([a.e2fsck,'-p',str(part)]);assert check.returncode in (0,1)
 old=d/'original-init';run([a.debugfs,'-R',f'dump /init {old}',part]);assert sha(old)==INIT
 stage=d/'stage';(stage/'platform').mkdir(parents=True);(stage/'source').mkdir()
 for n in ('toolshed.py','catalog.json'):shutil.copyfile(a.forge/'toolshed-003'/n,stage/'platform'/n)
 for n in ('room_shed.py','room-catalog.json','room_runtime.py','research.html','research.css','research.js'):shutil.copyfile(a.forge/'furnish-004'/n,stage/'platform'/n)
 for n in ('foundry.py','book-adapter.cjs','adapter-manifest.json','discovery.json','pins.json'):shutil.copyfile(HERE/n,stage/'source'/n)
 for f in (HERE/'native').rglob('*'):
  if f.is_file() and '__pycache__' not in f.parts:
   dest=stage/'source'/f.relative_to(HERE);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dest)
 shutil.copyfile(w,stage/'Four-Little-Windows-work-copy.zip');shutil.copyfile(HERE/'proof-init.sh',stage/'init-foundry-proof.sh')
 lines=['mkdir /opt/static-foundry']
 for q in sorted([x for x in stage.rglob('*') if x.is_dir()],key=lambda x:len(x.parts)):lines.append('mkdir /opt/static-foundry/'+q.relative_to(stage).as_posix())
 for f in stage.rglob('*'):
  if f.is_file():
   t='/opt/static-foundry/'+f.relative_to(stage).as_posix();lines.extend([f'write {f} {t}',f'set_inode_field {t} mode 0100644'])
 lines.extend([f'write {old} /init-previous-home','set_inode_field /init-previous-home mode 0100755','rm /init',f'write {stage/"init-foundry-proof.sh"} /init','set_inode_field /init mode 0100755'])
 batch=d/'patch.txt';batch.write_text('\n'.join(lines)+'\n')
 run([a.debugfs,'-w','-f',batch,part]);run(['dd',f'if={part}',f'of={disk}','bs=1M','seek=1','conv=notrunc','status=none'])
 log=boot_vm('restore');assert 'STATIC_FOUNDRY_FRESH_DISK_EMPTY' in log and 'STATIC_FOUNDRY_FRESH_DISK_PASS' in log and 'STATIC_FOUNDRY_SHUTDOWN' in log and 'STATIC_FOUNDRY_HELD' not in log
 print('Fresh disk recovery passed; no old disk, media folder or network attached.')
if __name__=='__main__':main()
