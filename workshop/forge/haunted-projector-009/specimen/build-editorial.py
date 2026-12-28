from pathlib import Path
import sys,json,shutil
B=Path('projector009').resolve();sys.path.insert(0,str(B/'source'));from projector import *
w=B/'work';p=w/'film';v=p/'versions';a=p/'assets';comp=read_json(p/'screening-comparison.json',4*1024**2);r3=comp['reports'][3];weak=next(x for x in r3['windows'] if x['id']==r3['weakest'])
need(weak['start']==4.0,'This bounded specimen is selected for the known 4-second weak shot')
manifest=read_json(p/'dream-source-manifest.json');studio=Studio(w/'projector-home')
q=studio.submit_native({'schema':'static.projector.screening-job/v1','project':'the-window-remembers','generation':4,'source_manifest_sha256':sha(canonical(manifest))},True)
def render():
 r,n,bit=insert(v/'gen-002.mp4',a/'dream-light.mp4',p/'staging/editorial',v/'gen-004.mp4',{'x':167,'y':59,'width':105,'height':76,'border':2},4.5,5.5)
 shutil.copyfile(bit,a/'harvested-editorial-bit.mp4')
 r4=weakest_window_doctor.scan(v/'gen-004.mp4',comp['plan'],window_seconds=4,sample_fps=4);r4['sourceVideo']='gen-004.mp4';comparison=weakest_window_doctor.compare(r3,r4)
 rec={'schema':'static.projector.screening-receipt/v1','generation':4,'parent':hashfile(v/'gen-002.mp4'),'influenced_by':[hashfile(v/'gen-003.mp4'),r3['id']],'film_sha256':r['sha256'],'feature':'selective-editorial-dream','source_manifest_sha256':sha(canonical(manifest)),'witness':r,'notes':{'aperture':n,'method':'Native doctor identified the 4s window; shorter existing dream, no new diffusion; retain all alternatives','weakest_before':{'start':weak['start'],'end':weak['end'],'score':weak['weaknessScore']},'machine_rescore':comparison,'human_verdict':None},'publication':False}
 atomic(v/'gen-004.json',canonical(rec));comp['reports'].append(r4);comp['comparisons'].append(comparison);atomic(p/'screening-comparison.json',canonical(comp));return rec
res=studio.run(q['id'],manifest,render,True)['receipt'];print(json.dumps(res['notes']['machine_rescore'],indent=2))
