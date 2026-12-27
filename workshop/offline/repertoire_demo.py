"""Real Git mirror, old native Apprentice cartridge, signed independent receipt,
new source-bound macro entering 025's finite composition search. All data fictional.
"""
from __future__ import annotations
import argparse, json, os, subprocess, tempfile, shutil
from pathlib import Path
import repertoire as r
import repertoire_transport as rt
import laboratory as lab
from static_memory import MemoryHome

REPO='gitlab.com/fictional/laboratory/instrument-donor'
ROUTE=['line-trim','line-audio','line-basename','line-stem','line-lower','line-underscores','line-unique']
MANIFEST={'schema':r.MANIFEST,'instruments':[{'name':'clean-track-keys','description':'Normalize and deduplicate audio filenames into lowercase underscore-separated track keys','input':'text','output':'text','route':ROUTE}]}
REVIEW=[{'input':'  music/Blue Moon.WAV \nposter.jpg\nmusic/Blue Moon.wav\nset/Quiet Night.flac','expected':'blue_moon\nquiet_night'},{'input':'    one/First Song.mp3\ncover.png\n  two/First Song.ogg\nother/Last Song.aac ','expected':'first_song\nlast_song'}]
CARP_REVIEW=[{'input':'hold/West.wav\ncover.jpg\nhold/East.flac\nhold/West.wav','expected':'West\nEast\nWest'},{'input':'green/Light.OPUS\nposter.png\ngreen/Wind.mp3','expected':'Light\nWind'}]

def html(*v):return '<html><body>'+''.join('<p>'+x+'</p>' for x in v)+'</body></html>'
TASK={'goal':'Recover sorted unique lowercase underscore-separated track keys from copied HTML','input_kind':'html','train':[{'input':html('set/Red Sky.WAV','cover.jpg','set/A Blue.flac','set/Red Sky.wav'),'expected':'a_blue\nred_sky'},{'input':html('set/Moon Rise.ogg','notes.txt','other/Fire Light.mp3','set/Moon Rise.wav'),'expected':'fire_light\nmoon_rise'}]}
PROBES=[html('set/Zebra Song.wav','cover.png','set/Amber Dawn.mp3','other/ZEBRA SONG.flac','set/Blue Moon.opus'),html('one/Willow Tree.aac','one/Apple Seed.ogg','one/Willow Tree.wav')]
EXPECTED=['amber_dawn\nblue_moon\nzebra_song','apple_seed\nwillow_tree']

def git(root,*args):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')};env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_TERMINAL_PROMPT='0')
    p=subprocess.run(['git','-c','user.name=Workshop fixture','-c','user.email=fixture@example.invalid','-c','commit.gpgsign=false','-c','core.hooksPath='+os.devnull,*args],cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,check=True,timeout=20);return p.stdout.strip()

def fixture(root):
    work=root/'working';work.mkdir();git(work,'init','-b','main');(work/'.static').mkdir();(work/'.static/instruments.json').write_text(json.dumps(MANIFEST),encoding='utf-8');(work/'lessons').mkdir();shutil.copyfile(lab.ROOT/'practice/playlist-title.carp.json',work/'lessons/playlist-title.carp.json')
    (work/'legacy-contract.json').write_text('{"schema":"fictional.unreviewed-contract/v1"}',encoding='utf-8')
    git(work,'add','.');git(work,'commit','-m','Fictional archived instruments');donor=git(work,'rev-parse','HEAD');git(work,'branch','dormant-donor');git(work,'branch','same-object-witness')
    git(work,'rm','.static/instruments.json','lessons/playlist-title.carp.json');git(work,'commit','-m','Current branch leaves archived capability dormant');current=git(work,'rev-parse','HEAD')
    mirror=root/'archive.git';git(root,'clone','--bare','--no-hardlinks',str(work),str(mirror));return mirror,donor,current

def run(out=None):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);mirror,donor,current=fixture(root);bindings=r.binds({REPO:str(mirror)});home=MemoryHome(root/'memory')
        # Scan without checkout; dormant ref is distinct from main.
        page=r.page(REPO,bindings,limit=16,leads=True);offers=page['offers'];assert len(offers)==2,page
        macro=next(o for o in offers if o['adapter']==r.MANIFEST);carp=next(o for o in offers if o['adapter']==r.cartridge.SCHEMA)
        assert macro['source']['commit']==donor!=current
        a=r.review(macro,REVIEW,bindings);b=r.review(carp,CARP_REVIEW,bindings);assert a['verdict']==b['verdict']=='SUPPORTS_RECEIVER_EXAMPLES'
        # Existing native cartridge is received with separate sender/receiver keys.
        sender=root/'sender.pem';receiver=root/'receiver.pem';sp=root/'sender.json';rp=root/'receiver.json'
        rt.keygen(sender,sp,True);rt.keygen(receiver,rp,True);s_pub=lab.read_json(sp);r_pub=lab.read_json(rp)
        packet=rt.seal(macro,rt.key(sender),r_pub,bindings,True);transfer=rt.receive(packet,s_pub,rt.key(receiver),bindings,True)
        first=rt.signed_admit(home,transfer,a,s_pub,rt.key(receiver),bindings,None,True)
        second=r.admit(home,carp,b,bindings,first['memory']['id'],True)
        # Baseline is exact 025's actual search, not a manufactured no-route control.
        baseline=lab.Lab().plan(TASK)
        # Cold reopen and compose using newly received alias; candidate recipe not given to planner.
        living=r.LivingLab(MemoryHome(root/'memory'),bindings);report=living.discover();assert len(report['offers'])==16 and not report['received_holds']
        p=living.plan(TASK);assert p['candidates'],p['search'];challenge=living.challenge(p,PROBES);expected=EXPECTED[challenge['selected_index']]
        receipt,artifact=living.evaluate(p,challenge,expected,True);lab.verify_receipt(receipt);assert artifact==expected,(artifact,expected)
        chosen=next(x for x in receipt['checks'] if x['candidate']==receipt['selected']);assert macro['alias'] in chosen['route'],chosen
        lab_saved=lab.keep(home,receipt,None,True)
        # Withdrawal does not erase provenance. It makes the old plan stale.
        withdrawn=r.withdraw(home,macro['alias'],second['id'],'Fictional local withdrawal control',True)
        after=r.LivingLab(MemoryHome(root/'memory'),bindings);assert macro['alias'] not in after.catalog and carp['alias'] in after.catalog
        refused=False
        try:after.evaluate(p,challenge,expected,True)
        except ValueError:refused=True
        assert refused
        summary={'schema':'living-repertoire-026-benchmark/v1','scope':'Fictional locally created bare Git mirror, exact inherited Apprentice cartridge, native local pure operations and signed GHoT profile; no full archive, network, or native TypeScript receiver claim.','source':{'refs':page['total_refs'],'unique_heads_examined':len(page['commits']),'dormant_commit':donor,'current_commit':current,'discovered_offers':len(offers),'native_apprentice_offers':1},'review':{'independent_receiver_examples':len(REVIEW)+len(CARP_REVIEW),'supported':sum(x['result']=='SUPPORTS' for q in (a,b) for x in q['checks'])},'transport':{'sender_particular':packet['envelope']['source_particular'],'receiver_particular':transfer['receipt']['receiver_particular'],'crossing_id':packet['envelope']['crossing_id'],'received_receipt_id':transfer['receipt']['receipt_id'],'admission_receipt_id':first['disposition']['receipt_id'],'signing_profile':'native GHoT reLATTE v0 P-256 witness','private_keys_retained_in_distribution':False},'baseline':{'status':baseline['status'],'candidates':len(baseline['candidates']),'search':baseline['search']},'living':{'offers':len(report['offers']),'candidate_routes':len(p['candidates']),'selected_route':chosen['route'],'expanded_native_steps':sum(len(living.expansion.get(x,[x])) for x in chosen['route']),'artifact':artifact,'artifact_sha256':chosen['output_sha256'],'graph_valid':True,'search':p['search'],'heldout_matches':receipt['ambiguity'],'heldout_refusals':len(receipt['checks'])-receipt['ambiguity']},'memory':{'repertoire_events':len(r.state(home)[1]),'memory_cards':home.verify()['cards'],'experiment_memory':lab_saved['id'],'withdrawn_alias':macro['alias'],'withdrawal_rejected_old_plan':refused,'still_available_alias':carp['alias']},'authority':'NONE_EXCEPT_EXPLICIT_RECEIVER_LOCAL_ADMISSION'}
        if out:
            for name,data in [('discovery',page),('macro-offer',macro),('native-apprentice-offer',carp),('macro-review',a),('apprentice-review',b),('signed-crossing',packet),('signed-receive',transfer),('signed-admission',first),('baseline-plan',baseline),('composition-plan',p),('challenge',challenge),('experiment-receipt',receipt),('benchmark',summary)]:lab.write_json(out/(name+'.json'),data)
            lab.write_new(out/'artifact.txt',artifact.encode())
        return summary

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path);a=p.parse_args()
    if a.out:a.out.mkdir(parents=True,exist_ok=False)
    print(json.dumps(run(a.out),indent=2,ensure_ascii=False))
