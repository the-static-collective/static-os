from pathlib import Path
import sys,json
B=Path('projector009').resolve();sys.path.insert(0,str(B/'source'));from projector import *
p=B/'work/film';assets=p/'assets';v=p/'versions';manifest=read_json(p/'source-manifest.json')
plan={'schema':'haunted-blender/zero-dollar-film-plan/v1','id':'projector-adapted-three-still-plan','targetSeconds':60,'slugs':[{'id':'shot-'+str(i+1),'durationSeconds':20,'recipe':'fit' if i==0 else 'push' if i==1 else 'pull','sourceAssetId':n,'sourceSha256':manifest['sources'][n]['sha256']} for i,n in enumerate(['01-room.png','02-water.png','03-return.png'])]}
reports=[]
for i in range(4):
 r=weakest_window_doctor.scan(v/f'gen-{i:03}.mp4',plan,window_seconds=4,sample_fps=4)
 print('GEN',i,'mean weakness',r['meanWeakness'],'weakest',r['weakest'],next(a for a in r['windows'] if a['id']==r['weakest'])['start'],flush=True)
 # Source path is private local coordinate; portable report uses version name.
 reports.append({**r,'sourceVideo':f'gen-{i:03}.mp4'})
compare=[weakest_window_doctor.compare(reports[i],reports[i+1]) for i in range(3)]
out={'schema':'static.projector.screening-comparison/v1','method':'Native Weakest Window Doctor on actual decoded movies; adapter maps still source ancestry to 008e-compatible plan; weakness is not aesthetic truth','plan':plan,'reports':reports,'comparisons':compare}
atomic(p/'screening-comparison.json',canonical(out));print(json.dumps(compare,indent=2))
