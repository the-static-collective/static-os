"""Linux local proof. Deny network socket creation and connect in the child processes."""
import ctypes,ctypes.util,errno,os,subprocess,sys,json,hashlib
from pathlib import Path
root=Path(sys.argv[1]).resolve()
lib=ctypes.CDLL(ctypes.util.find_library('seccomp'),use_errno=True)
lib.seccomp_init.argtypes=[ctypes.c_uint32];lib.seccomp_init.restype=ctypes.c_void_p
lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p];lib.seccomp_syscall_resolve_name.restype=ctypes.c_int
lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint];lib.seccomp_load.argtypes=[ctypes.c_void_p];lib.seccomp_release.argtypes=[ctypes.c_void_p]
ctx=lib.seccomp_init(0x7fff0000);assert ctx
for name in ('socket','connect','sendto','sendmsg','sendmmsg'):
 nr=lib.seccomp_syscall_resolve_name(name.encode());assert nr>=0;assert lib.seccomp_rule_add(ctx,0x00050000|errno.EPERM,nr,0)==0
assert lib.seccomp_load(ctx)==0;lib.seccomp_release(ctx)
import socket
try:socket.socket();raise AssertionError('socket unexpectedly allowed')
except PermissionError:pass
m=json.loads((root/'MANIFEST.json').read_text())
assert all(hashlib.sha256((root/k).read_bytes()).hexdigest()==v for k,v in m.items())
commands=[['quarry.py'],['witness.py'],['-m','unittest','-v','test_quarry'],['coordinate.py'],['make_book.py']]
for cmd in commands:
 subprocess.run([sys.executable,'-B',*cmd],cwd=root,check=True)
# CAD output reimport without rebuilding; browser may view field book without CAD.
for k in ['evidence/plan.json','evidence/witness.json','evidence/match-inspection.json','evidence/failed-inspection.json','START-HERE.html','design/board.step','design/board.stl','design/layout.svg']:
 assert hashlib.sha256((root/k).read_bytes()).hexdigest()==m[k],k
print(json.dumps({'status':'PASS_COLD_RESTORE','network_socket_refused':True,'manifest_file_count':len(m),'exact_replay_files':8,'test_commands':len(commands),'physical_execution':False}))
