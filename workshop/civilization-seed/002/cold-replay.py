"""Linux cold test: verify every packed file, then deny external network sockets to child processes."""
import ctypes,ctypes.util,errno,subprocess,sys,json,hashlib,tempfile
from pathlib import Path
root=Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve()
lib=ctypes.CDLL(ctypes.util.find_library('seccomp'),use_errno=True)
lib.seccomp_init.argtypes=[ctypes.c_uint32];lib.seccomp_init.restype=ctypes.c_void_p
lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p];lib.seccomp_syscall_resolve_name.restype=ctypes.c_int
lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint];lib.seccomp_load.argtypes=[ctypes.c_void_p];lib.seccomp_release.argtypes=[ctypes.c_void_p]
ctx=lib.seccomp_init(0x7fff0000);assert ctx
for name in ('socket','connect','sendto','sendmsg','sendmmsg'):
 nr=lib.seccomp_syscall_resolve_name(name.encode());assert nr>=0;assert lib.seccomp_rule_add(ctx,0x00050000|errno.EPERM,nr,0)==0
assert lib.seccomp_load(ctx)==0;lib.seccomp_release(ctx)
import socket
try:socket.socket();raise AssertionError('socket unexpectedly admitted')
except PermissionError:pass
m=json.loads((root/'MANIFEST.json').read_text())
assert all(hashlib.sha256((root/k).read_bytes()).hexdigest()==v for k,v in m.items())
def run(args,cwd=root):
 subprocess.run([sys.executable,'-B',*args],cwd=cwd,check=True)
# First episode and second episode are different processes, not a same-process state trick.
for cmd in ['growth.py','audit_growth.py','register_capability.py','continuation.py','audit_continuation.py','make_gauge.py','make_book.py']:run([cmd])
run(['-m','unittest','-v','test_growth'])
run(['-m','unittest','-v','test_factory'],root/'native')
with tempfile.TemporaryDirectory(prefix='genesis002-memory-') as t:
 run(['memory_bridge.py','keep',t])
 run(['memory_bridge.py','return',t])
exact=['evidence/growth.json','evidence/independent-witness.json','evidence/registry.json','evidence/continuation.json','evidence/continuation-witness.json','design/reference-gauge.svg','design/gauge-receipt.json','START-HERE.html']
for k in exact:assert hashlib.sha256((root/k).read_bytes()).hexdigest()==m[k],k
print(json.dumps({'status':'PASS_COLD_RESTORE','network_socket_refused':True,'manifest_file_count':len(m),'exact_replay_files':len(exact),'physical_execution':False}))
