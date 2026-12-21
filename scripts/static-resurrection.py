#!/usr/bin/env python3
"""Build and cold-boot Static OS Resurrection profiles on x86-64 Linux."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess as sp
import tempfile
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'resurrection'
TCC = '3d75aa81765c1231b00a54249e3febb3619f0fb0'
PROFILES = ('humkin','library')
LIB = Path('/usr/lib/x86_64-linux-gnu')
INPUTS = ['compiler.c','args.c','support.c','init.c','humkin.c','library.c',
          'crt1.o','crti.o','crtn.o','lib/libc.so.6','lib64/ld-linux-x86-64.so.2','cc']


MUSL_INPUTS = [n for n in INPUTS if '/' not in n] + ['lib/libc.so']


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
    musl=(w/'lib/libc.so').is_file()
    linker=['-Wl,-dynamic-linker=./lib/libc.so'] if musl else []
    libc='lib/libc.so' if musl else 'lib/libc.so.6'
    sp.run([cc,*linker,'-nostdlib','-nostdinc','-B.','-o',output,'crt1.o','crti.o',
            source,'support.c','args.c',libc,'crtn.o'],cwd=w,check=True)


def prepare(tc, dest, kernel=None, checkout=None, musl=None, compose=False):
    """Prepare once on x86-64 Debian/Ubuntu. Upstream inputs are local files."""
    require(platform.system()=='Linux' and platform.machine()=='x86_64','Linux x86-64 required')
    tc=tc.resolve(strict=True)
    revision=None
    checkout=checkout or tc
    if (checkout/'.git').exists():
        revision=sp.check_output(['git','rev-parse','HEAD'],cwd=checkout,text=True).strip()
        require(revision==TCC,'unexpected TinyCC checkout')
        sp.run(['git','diff','--quiet','HEAD','--'],cwd=checkout,check=True)
    dest.mkdir()
    (dest/'lib').mkdir()
    flags=[]
    if musl:
        musl=musl.resolve(strict=True)
        shutil.copy(musl/'lib/libc.so',dest/'lib/libc.so')
        flags=['-nostdinc','-Iinclude','-I'+str(musl/'include'),'-DMOON_MUSL=1']
    else:
        (dest/'lib64').mkdir()
        shutil.copyfile(LIB/'libc.so.6',dest/'lib/libc.so.6')
        shutil.copyfile(LIB/'ld-linux-x86-64.so.2',dest/'lib64/ld-linux-x86-64.so.2')
    for name in ['crt1.o','crti.o','crtn.o']:
        shutil.copyfile((musl/'lib' if musl else LIB)/name,dest/name)
    compose=compose or bool(musl)
    if compose:
        flags+=['-DMOON=1']
    for name,source in [('compiler','tcc.c'),('support','lib/libtcc1.c'),('args','lib/va_list.c'),
                        *[(n,SRC/(n+'.c')) for n in ('init',*PROFILES,*(['parts'] if compose else []))]]:
        with (dest/(name+'.c')).open('xb') as out:
            sp.run([tc/'tcc','-B.','-I.',*flags,'-E','-P','-DONE_SOURCE=1',source],
                   cwd=tc,check=True,stdout=out)
    compile_c(dest,tc/'tcc','compiler.c','cc')
    if kernel:
        shutil.copyfile(kernel,dest/'vmlinuz')
    files=(MUSL_INPUTS if musl else INPUTS)+(['parts.c'] if compose else [])+(['vmlinuz'] if kernel else [])
    write(dest/'origin.json',{'schema':'static-os.resurrection/4' if compose else 'static-os.resurrection/3','tcc_reference':TCC,
          'checkout_commit':revision,'stage0_sha256':sha(tc/'tcc'),'files':{name:sha(dest/name) for name in files}})
    print('Seed manifest SHA-256',sha(dest/'origin.json'))


def verify(seed):
    receipt=json.loads((seed/'origin.json').read_bytes())
    required=set(INPUTS)
    if receipt['schema']=='static-os.resurrection/4':
        if 'lib/libc.so' in receipt['files']:
            required=set(MUSL_INPUTS)
        required.add('parts.c')
    if 'vmlinuz' in receipt['files']:
        required.add('vmlinuz')
    require(receipt['schema'] in ('static-os.resurrection/3','static-os.resurrection/4') and set(receipt['files'])==required,
            'unexpected seed manifest')
    for n in required:
        f=seed/n
        require(f.is_file() and not f.is_symlink() and sha(f)==receipt['files'][n],
                'changed seed file '+n)
    return receipt


def valid(name):
    return isinstance(name,str) and (name in PROFILES or bool(re.fullmatch(r'mix-(?=.)[tb]?f?[du]?n?',name)))


def image(seed, profile, output, ancestors=()):
    """Recompile the compiler, PID 1 and profile from a sealed, prepared seed."""
    require(valid(profile) and len(ancestors)<=40 and all(valid(p) for p in ancestors),'invalid profile')
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    manifest=verify(seed)
    require('parts.c' in manifest['files'] or (profile in PROFILES and not ancestors),'requires a MoonKarp seed')
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp)
        for n in (set(manifest['files'])-{'vmlinuz'})|{'origin.json'}:
            (w/n).parent.mkdir(exist_ok=True)
            shutil.copyfile(seed/n,w/n)
        if (w/'lib/libc.so').exists():
            (w/'lib/libc.so').chmod(0o755)
        (w/'cc').chmod(0o755)
        if ancestors:
            (w/'lineage').write_text(''.join(n+'\n' for n in ancestors))
        compile_c(w,'./cc','init.c','init')
        sp.run(['./init','--build',profile],cwd=w,check=True)
        with output.open('xb') as out:
            out.write((w/'next.cpio').read_bytes())
    print(profile,sha(output),output,flush=True)


def realize(seed, plan, dest, fence=None):
    """Accept a data-only CarpCrater plan. A build never starts a VM implicitly."""
    sys.path.insert(0,str(ROOT/'carpcrater/vendor'))
    from loadout.bind import evaluate_binding, validate_execution_attempt
    require(type(plan) is dict and plan.get('schema') in ('static-os.plan/3','static-os.plan/4'),'unknown plan')
    moon=plan['schema']=='static-os.plan/4'
    keys={'schema','architecture','purpose','memory_mib'}
    require(set(plan)==(keys|{'cpus'} if moon else keys),'unknown plan')
    require(plan['architecture']=='x86_64','unsupported target architecture')
    purpose=plan['purpose']
    ram=plan['memory_mib']
    require(type(ram) is int and ram in (512,768),'select 512 or 768 MiB for a tested profile')
    if moon:
        cpus=plan['cpus']
        require(type(cpus) is int and cpus in (1,2),'select one or two virtual CPUs')
        require(valid(purpose) and purpose.startswith('mix-'),'unsupported recipe')
        require(('f' not in purpose or cpus==2) and
                (not set('du').intersection(purpose) or ram==768),'recipe exceeds policy budget')
    else:
        require(purpose in PROFILES,'unsupported purpose')
    parameters={'plan':plan,'seed':sha(seed/'origin.json'),'output':str(dest.absolute())}
    effects=['LOCAL_READ','LOCAL_COMPUTE','COMPILE_SEED','CREATE_LOCAL_ARTIFACT']
    gate=evaluate_binding({'capability':'static-os.resurrection','parameters':parameters,
                           'reachable_effects':effects},effects if fence is None else fence)
    require(validate_execution_attempt(gate,parameters)['disposition']=='BIND','LOADOUT refused build')
    manifest=verify(seed)
    require(not moon or 'parts.c' in manifest['files'],'requires a MoonKarp seed')
    dest.mkdir()
    output=dest/'root.cpio'
    image(seed,plan['purpose'],output)
    receipt={'schema':'static-os.build/4' if moon else 'static-os.build/3','plan':plan,'gate':gate,'seed':parameters['seed'],
             'initramfs_sha256':sha(output),'kernel_sha256':manifest['files'].get('vmlinuz'),
             'boot':'not attempted'}
    write(dest/'build.json',receipt)
    return receipt


def qemu(kernel, root, ram, cpus=1):
    require(ram>=384,'Give this x86-64 profile at least 384 MiB')
    return ['qemu-system-x86_64','-accel','tcg','-cpu','max','-smp',str(cpus),'-m',str(ram),'-no-reboot',
            '-nic','none','-monitor','none','-display','none','-kernel',str(kernel),
            '-initrd',str(root)]


def boot(kernel, root, current, child, dest, ram, request=None, cpus=1):
    log=dest.with_suffix('.log')
    cmd=qemu(kernel,root,ram,cpus)+['-serial','file:'+str(log),'-serial','file:'+str(dest),
        '-append','console=ttyS0,115200 panic=1 quiet rdinit=/init -- spawn '+(request or child)]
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
    require(',' not in str(dest),'choose a proof path without a comma')
    require('vmlinuz' in verify(seed)['files'],'a Linux kernel is required for boot')
    dest.mkdir()
    kernel=seed/'vmlinuz'
    initial=dest/'humkin.cpio'
    expected=dest/'reference-library.cpio'
    image(seed,'humkin',initial)
    moon='parts.c' in verify(seed)['files']
    image(seed,'library',expected,['humkin'] if moon else [])
    events=[]
    current=initial
    for i,(before,after,reference) in enumerate([('humkin','library',expected),
                                                ('library','humkin',initial)],1):
        child=dest/f'guest-{i}.cpio'
        events.append(boot(kernel,current,before,after,child,ram))
        if moon and i==2:
            reference=dest/'reference-return.cpio'
            image(seed,'humkin',reference,['humkin','library'])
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
    p.add_argument('--musl',type=Path)
    p.add_argument('--compose',action='store_true',help='Develop recipes on the stock runtime')
    p.add_argument('--source-checkout',type=Path,help='Record the origin used by the seed helper')
    p=sub.add_parser('build')
    p.add_argument('seed',type=Path)
    p.add_argument('profile')
    p.add_argument('output',type=Path)
    p=sub.add_parser('realize')
    p.add_argument('seed',type=Path)
    p.add_argument('plan',type=Path)
    p.add_argument('output',type=Path)
    for op in ('prove','run'):
        p=sub.add_parser(op)
        p.add_argument('seed',type=Path)
        p.add_argument('path',type=Path)
        p.add_argument('--ram',type=int,default=512)
        if op=='run':
            p.add_argument('--cpus',type=int,choices=[1,2],default=1)
            p.add_argument('--export',type=Path,help='Fresh file for one :export command')
    a=cli.parse_args()
    if a.action=='prepare':
        prepare(a.tcc,a.seed,a.kernel,a.source_checkout,a.musl,a.compose)
    elif a.action=='build':
        image(a.seed,a.profile,a.output)
    elif a.action=='realize':
        with a.plan.open('rb') as f:
            raw=f.read(4097)
        require(len(raw)<=4096,'oversized plan')
        result=realize(a.seed,json.loads(raw),a.output)
        print(json.dumps(result,indent=2))
    elif a.action=='prove':
        prove(a.seed,a.path,a.ram)
    else:
        require('vmlinuz' in verify(a.seed)['files'],'missing kernel')
        output=a.export or a.path.with_name(a.path.name+'.descendant')
        require(',' not in str(output),'choose a serial capture path without a comma')
        output.touch(exist_ok=False)
        print('One :export per session. Serial output file',output,flush=True)
        sp.run(qemu(a.seed/'vmlinuz',a.path,a.ram,a.cpus)+['-serial','stdio','-serial','file:'+str(output),
                '-append','console=ttyS0,115200 quiet rdinit=/init'],check=True)


if __name__=='__main__':
    main()
