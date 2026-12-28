from pathlib import Path
import sys,shutil,json
BASE=Path('projector009').resolve();sys.path.insert(0,str(BASE/'source'));from projector import *
w=BASE/'work';p=w/'film';assets=p/'assets';versions=p/'versions';root=p/'staging';studio=Studio(w/'projector-home')
native=w/'dream-take.avi';native_receipt=read_json(BASE/'proof/video-generation.json');need(hashfile(native)==native_receipt['sha256'],'Native output changed')
shutil.copyfile(native,assets/'dream-take.avi')
# The tiny generated take is deliberately treated as abstract light, never as a claim of photographed reality.
ff(['-stream_loop','3','-i',native,'-vf','fps=24,scale=212:154:force_original_aspect_ratio=increase,crop=212:154,eq=saturation=0.38:brightness=-0.06,format=yuv420p','-t','4','-c:v','libx264','-crf','22','-an',assets/'dream-light.mp4'])
prior=read_json(p/'source-manifest.json');manifest={**prior,'parentManifest':sha(canonical(prior)),'sources':{**prior['sources'],'dream-take.avi':media_asset(assets/'dream-take.avi','native-generated-video'),'dream-light.mp4':media_asset(assets/'dream-light.mp4','graded-generated-video'),'harvested-moving-bit.mp4':media_asset(assets/'harvested-moving-bit.mp4','harvested-procedural-video')},'dreamReceipt':native_receipt}
atomic(p/'dream-source-manifest.json',canonical(manifest))
q=studio.submit_native({'schema':'static.projector.screening-job/v1','project':'the-window-remembers','generation':3,'source_manifest_sha256':sha(canonical(manifest))},True)
def go():
 r,n,bit=insert(versions/'gen-002.mp4',assets/'dream-light.mp4',root/'dream',versions/'gen-003.mp4',{'x':167,'y':59,'width':105,'height':76,'border':2},11.0,14.0)
 shutil.copyfile(bit,assets/'harvested-dream-bit.mp4')
 rec={'schema':'static.projector.screening-receipt/v1','generation':3,'parent':hashfile(versions/'gen-002.mp4'),'film_sha256':r['sha256'],'feature':'native-diffusion-tiny-dream-aperture','source_manifest_sha256':sha(canonical(manifest)),'witness':r,'notes':{'aperture':n,'native_model_take':native_receipt,'grade':'desaturated visual material, original native output retained'},'publication':False}
 atomic(versions/'gen-003.json',canonical(rec));return rec
r=studio.run(q['id'],manifest,go,True)['receipt'];print(json.dumps(r,indent=2))
