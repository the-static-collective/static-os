#!/usr/bin/env python3
"""Prove install, first home session and cold memory return. Only a newly created virtual disk file is accepted."""
import argparse,os,subprocess,selectors,time,pathlib
p=argparse.ArgumentParser(description=__doc__);p.add_argument('iso',type=pathlib.Path);p.add_argument('new_output',type=pathlib.Path);p.add_argument('--qemu',default='qemu-system-x86_64');p.add_argument('--firmware',type=pathlib.Path)
a=p.parse_args();iso=a.iso.resolve();d=a.new_output.resolve()
if not iso.is_file():raise SystemExit('ISO file required')
d.mkdir()
disk=d/'disposable-home.raw'
with disk.open('xb') as f:f.truncate(3*1024**3)
def run(mode):
 cmd=[a.qemu,'-machine','pc,accel=tcg','-m','2600','-smp','4','-display','none','-vga','std','-nic','none','-no-reboot','-drive',f'file={disk},if=none,id=proofdisk,format=raw','-device','virtio-blk-pci,drive=proofdisk,serial=STATICHOME002']
 if a.firmware:cmd+=['-L',str(a.firmware)]
 log=d/(mode+'.log')
 if mode=='install':
  cmd+=['-serial','stdio','-monitor','none','-cdrom',str(iso),'-boot','d']
  proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  sel=selectors.DefaultSelector();sel.register(proc.stdout,selectors.EVENT_READ);selected=False;end=time.monotonic()+300
  with log.open('wb') as f:
   while time.monotonic()<end:
    if sel.select(.2):
     b=os.read(proc.stdout.fileno(),65536)
     if not b:break
     f.write(b);f.flush()
     if not selected and b'boot:' in log.read_bytes():proc.stdin.write(b'install-proof\r');proc.stdin.flush();selected=True
    if proc.poll() is not None:break
  if proc.poll() is None:proc.terminate()
  proc.wait(timeout=15)
  required=[b'rootfs.tar.gz: OK',b'STATIC_HOME_INSTALL_OK']
 else:
  cmd+=['-serial',f'file:{log}','-monitor','stdio','-boot','c']
  with (d/(mode+'-monitor.log')).open('wb') as ml:
   proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=ml,stderr=subprocess.STDOUT)
   sent=set();end=time.monotonic()+240
   while time.monotonic()<end and proc.poll() is None:
    body=log.read_bytes() if log.exists() else b''
    for mark,name in [(b'STATIC_HOME_GUI_SCREENSHOT_WINDOW','porch'),(b'STATIC_HOME_GUI_NATIVE_WORKSHOP_OPENED','workshop'),(b'STATIC_HOME_GUI_RETURNED','return')]:
     if mark in body and mark not in sent:
      time.sleep(1);proc.stdin.write(f'screendump {d}/{mode}-{name}.ppm\n'.encode());proc.stdin.flush();sent.add(mark)
    if b'STATIC_HOME_HELD' in body or b'STATIC_HOME_LOADER_HELD' in body:break
    time.sleep(.5)
   if proc.poll() is None:
    proc.stdin.write(b'quit\n');proc.stdin.flush()
   try:proc.wait(timeout=15)
   except subprocess.TimeoutExpired:proc.terminate();proc.wait()
  required=[b'STATIC_HOME_DISK_ROOT_MOUNTED',b'STATIC_HOME_PERSISTENT_MOUNT_OK',b'STATIC_HOME_XORG_OK',b'STATIC_HOME_PORCH_READY 1',b'STATIC_HOME_GUI_READY',b'STATIC_HOME_GUI_NATIVE_WORKSHOP_OPENED',b'STATIC_HOME_GUI_RETURNED',b'STATIC_HOME_SHUTDOWN',b'STATIC_HOME_SYNTHETIC_RESULT_KEPT' if mode=='first' else b'STATIC_HOME_REAL_MEMORY_AND_HELPFULNESS_RECALLED']
 data=log.read_bytes() if log.exists() else b''
 missing=[x.decode() for x in required if x not in data]
 if missing or proc.returncode!=0 or b'STATIC_HOME_HELD' in data or b'STATIC_HOME_LOADER_HELD' in data:raise SystemExit(f'{mode}: HOLD missing={missing} exit={proc.returncode}; inspect {log.name}')
 print(mode,'PASS',flush=True)
for mode in ('install','first','cold'):run(mode)
print('HOME_PROOF_PASS; no physical disk or network adapter attached.')
