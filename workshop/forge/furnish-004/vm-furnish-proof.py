#!/usr/bin/env python3
"""Boot the already prepared *disposable file-backed* HOME 003→004 proof disk (not a physical disk).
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
   for marker,name in [(b'FURNISH_COLD_HOME_FOUR_KEPT_RESULTS','home'),(b'FURNISH_GUI_MANAGER_RENDERED','manager'),(b'FURNISH_GUI_FIRST_LIGHT_RENDERED','first-light'),(b'FURNISH_GUI_FOLDER_CHECK_RENDERED','folder-check'),(b'FURNISH_GUI_RESEARCH_RENDERED','research')]:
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
 expected=[b'TOOLSHED_GUEST_SESSION_PASS',b'STATIC_HOME_SHUTDOWN',b'FURNISH_WINDOWSEED_003_BOOK_AND_REGISTRY_EXACT',b'FURNISH_BROWSER_PROOF_PASS first',b'FURNISH_NATIVE_FIRST_LIGHT_WORK_KEPT',b'FURNISH_NATIVE_FOLDER_CHECK_WORK_KEPT',b'FURNISH_NATIVE_RESEARCH_WORK_KEPT'] if mode=='first' else [b'TOOLSHED_GUEST_SESSION_PASS',b'STATIC_HOME_SHUTDOWN',b'FURNISH_WINDOWSEED_003_BOOK_AND_REGISTRY_EXACT',b'FURNISH_BROWSER_PROOF_PASS cold',b'FURNISH_COLD_FIRST_LIGHT_EXACT',b'FURNISH_COLD_FOLDER_CHECK_EXACT',b'FURNISH_COLD_RESEARCH_EXACT',b'FURNISH_COLD_HOME_DIRECT_DOORS',b'FURNISH_COLD_HOME_FOUR_KEPT_RESULTS']
 if proc.returncode!=0 or any(x not in data for x in expected) or b'STATIC_HOME_HELD' in data:raise SystemExit(f'{mode}: HOLD; inspect {log.name}')
 print(mode,'PASS',flush=True)
run('first');run('cold')
