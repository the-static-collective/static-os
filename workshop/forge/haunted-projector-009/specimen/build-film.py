from pathlib import Path
import sys,shutil,json,traceback
BASE=Path('projector009').resolve();sys.path.insert(0,str(BASE/'source'));from projector import *
w=BASE/'work';proj=w/'film';proj.mkdir(exist_ok=True);assets=proj/'assets';assets.mkdir(exist_ok=True);versions=proj/'versions';versions.mkdir(exist_ok=True)
def one(src,target):shutil.copyfile(src,target);return target
stills=[one(w/'stills'/n,assets/n) for n in ['01-room.png','02-water.png','03-return.png']]
audio=one(w/'Morning-Carp-mix.wav',assets/'morning-carp.wav');field=one(w/'field.json',assets/'field.json');need(hashfile(audio)=='5644228e9c2496fbbb8f9627f958e80176ef26f737d12272bd0fe05bed6e9a11','Original prior mix differs')
ap=assets/'aperture-motion.mp4'
if not ap.exists():make_aperture(stills[0],ap)
manifest={'schema':'static.projector.source/v1','project':'the-window-remembers','title':'The Window Remembers','duration':60,'canvas':[640,360,24],'sources':{p.name:media_asset(p,'still' if p.suffix=='.png' else 'audio' if p.suffix=='.wav' else 'field' if p.suffix=='.json' else 'procedural-motion') for p in [*stills,audio,field,ap]},'origin':'Three newly rendered fictional Blender stills; prior original Recording Room mix; no personal archive photos; original sources preserved','publication':False}
atomic(proj/'source-manifest.json',canonical(manifest));studio=Studio(w/'projector-home');root=proj/'staging';root.mkdir(exist_ok=True)
def version(n,parent,feature,fn):
 target=versions/f'gen-{n:03}.mp4';need(not target.exists(),'Never overwrite generation')
 q=studio.submit_native({'schema':'static.projector.screening-job/v1','project':'the-window-remembers','generation':n,'source_manifest_sha256':sha(canonical(manifest))},True);print('QUEUE',n,q['id'],flush=True)
 def render():
  result,notes=fn(target);need(result['decoded'] and abs(result['duration']-60)<.12 and result['audio_codec'],'Full film coverage')
  r={'schema':'static.projector.screening-receipt/v1','generation':n,'parent':parent,'film_sha256':result['sha256'],'feature':feature,'witness':result,'notes':notes,'source_manifest_sha256':sha(canonical(manifest)),'publication':False}
  atomic(versions/f'gen-{n:03}.json',canonical(r));return r
 return studio.run(q['id'],manifest,render,True)['receipt']
r0=version(0,None,'three-stills',lambda out:(baseline(stills,audio,root/'base',out),{'music':'Original Morning Carp mix repeated and faded; no new soundtrack generation','stills':'synthetic Blender stage'}))
print('GEN000',r0['witness'],flush=True)
r1=version(1,r0['film_sha256'],'native-phi-cinematic-cues',lambda out:apply_field(versions/'gen-000.mp4',field,root,out));print('GEN001',r1['witness'],flush=True)
def do_ap(out):
 r,n,bit=insert(versions/'gen-001.mp4',ap,root/'aperture',out,{'x':53,'y':59,'width':106,'height':76,'border':2},4.0,18.0)
 one(bit,assets/'harvested-moving-bit.mp4')
 return r,n
r2=version(2,r1['film_sha256'],'native-moving-aperture',do_ap);print('GEN002',r2['witness'],flush=True)
