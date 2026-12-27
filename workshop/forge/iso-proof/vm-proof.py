#!/usr/bin/env python3
"""Run a BIOS/amd64 proof on a new, disposable file-backed QEMU VM. Never accepts a disk path."""
import argparse, pathlib, os, selectors, subprocess, time
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("iso",type=pathlib.Path);p.add_argument("new_output",type=pathlib.Path)
p.add_argument("--qemu",default="qemu-system-x86_64")
p.add_argument("--firmware",type=pathlib.Path)
a=p.parse_args();iso=a.iso.resolve();out=a.new_output.resolve()
if not iso.is_file():raise SystemExit("ISO file required")
out.mkdir()
disk=out/"disposable.raw"
with disk.open("xb") as f:f.truncate(768*1024*1024)
def run(mode):
 cmd=[a.qemu,'-machine','pc,accel=tcg','-m','1800','-smp','2','-display','none','-serial','stdio','-monitor','none','-nic','none','-no-reboot','-drive',f'file={disk},if=none,id=proofdisk,format=raw','-device','virtio-blk-pci,drive=proofdisk,serial=STATICPROOF001']
 if a.firmware:cmd+=['-L',str(a.firmware)]
 cmd+=['-cdrom',str(iso),'-boot','d'] if mode=='install' else ['-boot','c']
 log=out/(mode+'.log');proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 sel=selectors.DefaultSelector();sel.register(proc.stdout,selectors.EVENT_READ);end=time.monotonic()+240;selected=False
 with log.open('wb') as f:
  try:
   while time.monotonic()<end:
    if sel.select(.2):
     b=os.read(proc.stdout.fileno(),65536)
     if not b:break
     f.write(b);f.flush()
     if mode=='install' and not selected and b'boot:' in log.read_bytes():
      proc.stdin.write(b'install-proof\r');proc.stdin.flush();selected=True
    if proc.poll() is not None:break
  finally:
   if proc.poll() is None:proc.terminate()
   proc.wait(timeout=15)
 data=log.read_bytes()
 markers=[b'STATIC_OS_BOOTED_001',b'STATIC_SOURCE_REPLAY_OK',b'STATIC_WORKSHOP_HTTP_OK',b'STATIC_WORKSHOP_TESTS_OK',b'STATIC_WINDOWSEED_BYTE_REBUILD_OK']
 markers+=([b'STATIC_ISO_REMATERIALIZED_OK',b'STATIC_INSTALL_TO_VIRTUAL_DISK_OK'] if mode=='install' else [b'STATIC_INSTALLED_COLD_RETURN_OK'])
 missing=[x.decode() for x in markers if x not in data]
 if missing or b'STATIC_PROOF_HELD' in data or proc.returncode!=0:raise SystemExit(f'{mode}: HOLD missing={missing} exit={proc.returncode}; inspect {log.name}')
 print(mode,'PASS',flush=True)
run('install');run('cold')
print('VM_PROOF_PASS; no physical disk or network adapter was attached.')
