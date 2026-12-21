#!/usr/bin/env python3
"""Build and cold-boot the two Static OS Resurrection profiles on x86-64 Linux."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess as sp
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'resurrection'
TCC = '3d75aa81765c1231b00a54249e3febb3619f0fb0'
PROFILES = ('humkin','library')
LIB = Path('/usr/lib/x86_64-linux-gnu')
INPUTS = ['compiler.c','args.c','support.c','init.c','humkin.c','library.c',
          'crt1.o','crti.o','crtn.o','lib/libc.so.6','lib64/ld-linux-x86-64.so.2','cc']


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, obj):
    with path.open('x', encoding='utf-8') as f:
        json.dump(obj,f,sort_keys=True,indent=2)
        f.write('\n')


def compile_c(w, cc, source, output):
    sp.run([cc,'-nostdlib','-nostdinc','-B.','-o',output,'crt1.o','crti.o',
            source,'support.c','args.c','lib/libc.so.6','crtn.o'],cwd=w,check=True)


def prepare(tc, dest, kernel=None):
    """Prepare once on x86-64 Debian/Ubuntu. Upstream inputs are local files."""
    require(platform.system()=='Linux' and platform.machine()=='x86_64','Linux x86-64 required')
    tc=tc.resolve(strict=True)
    dest.mkdir()
    (dest/'lib').mkdir()
    (dest/'lib64').mkdir()
    for name in ['crt1.o','crti.o','crtn.o']:
        shutil.copyfile(LIB/name,dest/name)
    shutil.copyfile(LIB/'libc.so.6',dest/'lib/libc.so.6')
    shutil.copyfile(LIB/'ld-linux-x86-64.so.2',dest/'lib64/ld-linux-x86-64.so.2')
    for name,source in [('compiler','tcc.c'),('support','lib/libtcc1.c'),('args','lib/va_list.c'),
                        *[(n,SRC/(n+'.c')) for n in ('init',*PROFILES)]]:
        with (dest/(name+'.c')).open('xb') as out:
            sp.run([tc/'tcc','-B.','-I.','-E','-P','-DONE_SOURCE=1',source],
                   cwd=tc,check=True,stdout=out)
    compile_c(dest,tc/'tcc','compiler.c','cc')
    if kernel:
        shutil.copyfile(kernel,dest/'vmlinuz')
    files=INPUTS+(['vmlinuz'] if kernel else [])
    write(dest/'origin.json',{'schema':'static-os.resurrection/3','tcc_reference':TCC,
          'stage0_sha256':sha(tc/'tcc'),'files':{name:sha(dest/name) for name in files}})
    print('Seed manifest SHA-256',sha(dest/'origin.json'))


def verify(seed):
    receipt=json.loads((seed/'origin.json').read_bytes())
    required=set(INPUTS)
    if 'vmlinuz' in receipt['files']:
        required.add('vmlinuz')
    require(receipt['schema']=='static-os.resurrection/3' and set(receipt['files'])==required,
            'unexpected seed manifest')
    for n in required:
        f=seed/n
        require(f.is_file() and not f.is_symlink() and sha(f)==receipt['files'][n],
                'changed seed file '+n)
    return receipt


def image(seed, profile, output):
    """Recompile the compiler, PID 1 and profile from a sealed, prepared seed."""
    require(profile in PROFILES,'invalid profile')
    verify(seed)
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp)
        for n in INPUTS+['origin.json']:
            (w/n).parent.mkdir(exist_ok=True)
            shutil.copyfile(seed/n,w/n)
        (w/'cc').chmod(0o755)
        compile_c(w,'./cc','init.c','init')
        sp.run(['./init','--build',profile],cwd=w,check=True)
        with output.open('xb') as out:
            out.write((w/'next.cpio').read_bytes())
    print(profile,sha(output),output,flush=True)


def qemu(kernel, root, ram):
    require(ram>=384,'Give this x86-64 profile at least 384 MiB')
    return ['qemu-system-x86_64','-accel','tcg','-cpu','max','-m',str(ram),'-no-reboot',
            '-nic','none','-monitor','none','-display','none','-kernel',str(kernel),
            '-initrd',str(root)]


def boot(kernel, root, current, child, dest, ram):
    log=dest.with_suffix('.log')
    cmd=qemu(kernel,root,ram)+['-serial','file:'+str(log),'-serial','file:'+str(dest),
        '-append','console=ttyS0,115200 panic=1 quiet rdinit=/init -- spawn '+child]
    deadline=time.monotonic()+300
    start=time.monotonic()
    with sp.Popen(cmd,stdin=sp.DEVNULL) as vm:
        try:
            while True:
                trace=log.read_text(errors='replace') if log.exists() else ''
                if 'STATIC EXPORTED' in trace:
                    break
                if time.monotonic()>deadline or vm.poll() is not None or 'STATIC FAILURE' in trace:
                    raise RuntimeError('guest failed, bytes='+str(dest.stat().st_size if dest.exists() else 0))
                time.sleep(0.2)
        finally:
            vm.terminate()
            try:
                vm.wait(timeout=5)
            except sp.TimeoutExpired:
                vm.kill()
            print(trace[-2000:],flush=True)
    for mark in ['STATIC BOOT '+current,'PASS '+current,'STATIC COMPILER MATCH',
                 'STATIC INIT MATCH','PASS '+child,'STATIC BUILT '+child,'STATIC EXPORTED']:
        require(mark in trace,'missing guest proof '+mark)
    return {'from':current,'to':child,'seconds':round(time.monotonic()-start,2),
            'input':sha(root),'output':sha(dest),'log':log.name}


def prove(seed,dest,ram):
    require('vmlinuz' in verify(seed)['files'],'a Linux kernel is required for boot')
    dest.mkdir()
    kernel=seed/'vmlinuz'
    initial=dest/'humkin.cpio'
    expected=dest/'reference-library.cpio'
    image(seed,'humkin',initial)
    image(seed,'library',expected)
    events=[]
    current=initial
    for i,(before,after,reference) in enumerate([('humkin','library',expected),
                                                ('library','humkin',initial)],1):
        child=dest/f'guest-{i}.cpio'
        events.append(boot(kernel,current,before,after,child,ram))
        require(child.read_bytes()==reference.read_bytes(),'descendant differs from clean rebuild')
        current=child
    receipt={'schema':'static-os.boot-proof/3','kernel':sha(kernel),'memory_mib':ram,
             'network':'-nic none','seed':sha(seed/'origin.json'),'boots':events,
             'scope':'Linux initramfs only. Both boots use the supplied kernel.'}
    write(dest/'verified.json',receipt)
    print(json.dumps(receipt,indent=2))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='action',required=True)
    p=sub.add_parser('prepare')
    p.add_argument('tcc',type=Path)
    p.add_argument('seed',type=Path)
    p.add_argument('--kernel',type=Path)
    p=sub.add_parser('build')
    p.add_argument('seed',type=Path)
    p.add_argument('profile',choices=PROFILES)
    p.add_argument('output',type=Path)
    for op in ('prove','run'):
        p=sub.add_parser(op)
        p.add_argument('seed',type=Path)
        p.add_argument('path',type=Path)
        p.add_argument('--ram',type=int,default=512)
    a=cli.parse_args()
    if a.action=='prepare':
        prepare(a.tcc,a.seed,a.kernel)
    elif a.action=='build':
        image(a.seed,a.profile,a.output)
    elif a.action=='prove':
        prove(a.seed,a.path,a.ram)
    else:
        verify(a.seed)
        sp.run(qemu(a.seed/'vmlinuz',a.path,a.ram)+['-serial','stdio','-serial','null',
                '-append','console=ttyS0,115200 quiet rdinit=/init'],check=True)


if __name__=='__main__':
    main()
