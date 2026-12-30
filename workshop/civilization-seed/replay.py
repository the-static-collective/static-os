"""Restore exact privately held donors beside the clean source; never fetches archives."""
import argparse, hashlib, json, pathlib, subprocess, sys, zipfile
R=pathlib.Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def demand(ok,message):
    if not ok: raise SystemExit('HOLD: '+message)
def run(d,*args):
    subprocess.run([sys.executable,'-B',*args],cwd=d,check=True)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('archives',type=pathlib.Path,help='directory containing the three original private ZIPs')
    ap.add_argument('destination',type=pathlib.Path,help='new separate directory, never a Git working tree')
    ap.add_argument('--test',action='store_true',help='explicitly execute synthetic-only source tests; optional CAD and browser excluded')
    args=ap.parse_args()
    lock=json.loads((R/'source-lock.json').read_text())
    out=args.destination.resolve()
    demand(not out.exists(),'restore destination must not exist')
    demand(not any((p/'.git').exists() for p in (out,*out.parents)),'refusing to put private donor material in a Git checkout')
    demand(not out.is_relative_to(R),'restore outside clean source')
    payloads={}
    for label,row in lock.items():
        src=args.archives/row['archive']
        demand(src.is_file(),f'missing {row["archive"]}')
        demand(sha(src.read_bytes())==row['archive_sha256'],f'changed {row["archive"]}')
        with zipfile.ZipFile(src) as z:
            names=set()
            for i in z.infolist():
                p=pathlib.PurePosixPath(i.filename)
                demand(not p.is_absolute() and all(k not in ('..','.git') for k in p.parts) and '\\' not in i.filename and ':' not in i.filename and (i.external_attr>>16)&0o170000!=0o120000 and i.filename not in names and not i.is_dir(),f'unsafe ZIP member {i.filename}')
                names.add(i.filename)
            demand(sum(i.file_size for i in z.infolist())<=10_000_000,'archive expansion exceeds bound')
            demand(z.testzip() is None,'archive CRC failed')
            payloads[label]={i.filename:z.read(i) for i in z.infolist()}
            for path,h in row['files'].items():
                demand(sha(payloads[label][path])==h['source_sha256'],f'archive source changed: {label}/{path}')
                demand(sha((R/label/path).read_bytes())==h['clean_sha256'],f'clean source changed: {label}/{path}')
    out.mkdir(parents=True,exist_ok=False)
    for label,entries in payloads.items():
        for path,data in entries.items():
            p=out/label/path
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(data)
    print('Restored exact source archives privately; do not publish the restored directory.')
    # The original manifest must be checked before overlaying the two neutral test names and
    # explanatory README text. All untouched, pinned donor files remain byte-for-byte.
    run(out/'003','verify_manifest.py')
    for label,row in lock.items():
        for path in row['files']:
            (out/label/path).write_bytes((R/label/path).read_bytes())
    print('Applied clean source overlays; original delivery manifest can differ only where source-lock documents changes.')
    if args.test:
        a,b,c=(out/k for k in ('001','002','003'))
        run(a,'-m','unittest','-v','test_quarry')
        for f in ('quarry.py','witness.py','coordinate.py'):run(a,f)
        for f in ('growth.py','audit_growth.py','register_capability.py','continuation.py','audit_continuation.py'):run(b,f)
        run(b,'-m','unittest','-v','test_growth')
        run(b/'native','-m','unittest','-v','test_factory')
        run(c,'test_field_core.py')
        if sys.platform.startswith('linux'): run(c,'native/hand/offline-linux.py',sys.executable,'-B','trial.py')
        else:run(c,'trial.py')
        print('Software tests completed. No actual human use or physical capability established.')
if __name__=='__main__':main()
