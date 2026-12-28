#!/usr/bin/env python3
"""Boot an already prepared *disposable file-backed* HOME proof disk (not a physical disk).
See README; this does not modify the partition or enable a test flag itself.
"""
import argparse,pathlib,subprocess,time
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--disposable-test-disk',type=pathlib.Path,required=True);p.add_argument('new_output',type=pathlib.Path);p.add_argument('--qemu',default='qemu-system-x86_64');p.add_argument('--firmware',type=pathlib.Path)
a=p.parse_args();disk=a.disposable_test_disk
if disk.is_symlink() or not disk.is_file() or disk.stat().st_size!=3*1024**3:raise SystemExit('Expected the stopped 3 GiB regular-file HOME proof disk')
disk=disk.resolve();d=a.new_output.resolve();d.mkdir()
def run(mode):
 log=d/(mode+'.log')
 cmd=[a.qemu,'-machine','pc,accel=tcg','-m','2600','-smp','4','-display','none','-vga','std','-nic','none','-no-reboot','-drive',f'file={disk},if=none,id=proofdisk,format=raw','-device','virtio-blk-pci,drive=proofdisk,serial=STATICHOME002','-serial',f'file:{log}','-monitor','stdio','-boot','c']
 if a.firmware:cmd+=['-L',str(a.firmware)]
 with (d/(mode+'-monitor.log')).open('wb') as ml:
  proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=ml,stderr=subprocess.STDOUT)
  sent=set();end=time.monotonic()+280
  while time.monotonic()<end and proc.poll() is None:
   body=log.read_bytes() if log.exists() else b''
   for marker,name in [(b'TOOLSHED_MANAGER_RENDERED','manager'),(b'TOOLSHED_BROWSER_003_UPDATE_PRESERVED_EXACT_BOOK_AND_GAME','updated'),(b'TOOLSHED_COLD_BROWSER_BOOK_AND_GAME_EXACT','cold')]:
    if marker in body and marker not in sent:
     time.sleep(2)
     try:proc.stdin.write(f'screendump {d}/{mode}-{name}.ppm\n'.encode());proc.stdin.flush()
     except BrokenPipeError:break
     sent.add(marker)
   if b'STATIC_HOME_HELD' in body or b'STATIC_HOME_LOADER_HELD' in body:break
   time.sleep(.5)
  try:
   if proc.poll() is None:proc.stdin.write(b'quit\n');proc.stdin.flush()
  except BrokenPipeError:pass
  try:proc.wait(timeout=15)
  except subprocess.TimeoutExpired:proc.terminate();proc.wait()
 data=log.read_bytes() if log.exists() else b''
 expected=[b'TOOLSHED_GUEST_SESSION_PASS',b'STATIC_HOME_SHUTDOWN',b'TOOLSHED_BROWSER_ROLLBACK_PRESERVED_NEWER_BOOK',b'TOOLSHED_BROWSER_REACTIVATED_WITHOUT_DATA_RESET'] if mode=='first' else [b'TOOLSHED_GUEST_SESSION_PASS',b'STATIC_HOME_SHUTDOWN',b'TOOLSHED_COLD_BROWSER_BOOK_AND_GAME_EXACT',b'TOOLSHED_COLD_REGISTRY_HISTORY_EXACT']
 if proc.returncode!=0 or any(x not in data for x in expected) or b'STATIC_HOME_HELD' in data:raise SystemExit(f'{mode}: HOLD; inspect {log.name}')
 print(mode,'PASS',flush=True)
run('first');run('cold')
