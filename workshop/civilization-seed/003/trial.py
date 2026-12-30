"""Independent disposable local nodes. No network/real people or supplies."""
import json, pathlib, tempfile, subprocess, sys, shutil, hashlib, zipfile, copy
import village as V, cultivate as A
from guild import Guild
R=V.R
checks=[]
def check(name,fn):
    fn();checks.append(name)
def yes(v):
    assert v
def refuse(fn):
    try:fn()
    except (ValueError,OSError,KeyError,TypeError):return
    raise AssertionError('unexpected success')
def field(item,need,cap,quantities):
    return {'schema':'village.field/v1','mode':'practice','item':item,'need':need,'capacity':cap,'checked_load':True,'lots':[{'id':f'lot-{i+1}','quantity':n,'identity':'checked','permission':'allowed','condition':'usable'} for i,n in enumerate(quantities)]}
def out(f,ad=None,frozen=None):return V.compose(f,ad,frozen)[1]['outputs']['result']
def main():
 with tempfile.TemporaryDirectory(prefix='village-') as d:
    root=pathlib.Path(d)
    # Recover exact delivered parent archives without weakening original validation.
    for file,folder in [('Civilization-Seed-002.zip','genesis'),('JOHNNY-APPLESEED-004-MUTUAL-CULTIVATION.zip','apple'),('WELLSPRING-001-Source-and-Practice.zip','well')]:
        dest=root/folder;dest.mkdir()
        with zipfile.ZipFile(R/'ancestors'/file) as z:
            assert all(not pathlib.PurePosixPath(i.filename).is_absolute() and '..' not in pathlib.PurePosixPath(i.filename).parts for i in z.infolist())
            z.extractall(dest)
    genesis=root/'genesis'
    m=json.loads((genesis/'MANIFEST.json').read_text())
    check('exact Genesis 002 manifest verified',lambda:yes(all(V.sha(genesis/k)==v for k,v in m.items())))
    def run_gen(cmd):return subprocess.run([sys.executable,'-B',cmd],cwd=genesis,check=True,capture_output=True,text=True).stdout
    for cmd in ['growth.py','audit_growth.py','register_capability.py','continuation.py','audit_continuation.py']:run_gen(cmd)
    reg=json.loads((genesis/'evidence/registry.json').read_text())
    check('original Genesis independent witness and capability registry reproduced',lambda:yes(reg['status']=='DIGITAL_REUSE_ADMITTED_ONLY' and V.sha(genesis/'evidence/registry.json')==m['evidence/registry.json']))
    # Native inherited regressions use unchanged files.
    inherited=[]
    for cwd,argv in [(genesis,['-m','unittest','-v','test_growth']),(genesis/'native',['-m','unittest','-v','test_factory'])]:
        p=subprocess.run([sys.executable,'-B',*argv],cwd=cwd,check=True,capture_output=True,text=True)
        inherited.append({'suite':str(cwd.name)+'/'+argv[-1],'output':p.stdout+p.stderr})
    # Exact Wellspring native fixture (not a real offer): distinct regions, expired, missing
    # permission, and partial deliveries stay separate; actual native test runner.
    wells=root/'well'/'WELLSPRING-001'
    p=subprocess.run(['node','proof.mjs'],cwd=wells,check=True,capture_output=True,text=True)
    native_w=json.loads((wells/'native-crossing-receipt.json').read_text())
    check('Wellspring native signed routing and partial actual-aid-zero witness',lambda:yes(native_w['actualAid']==0 and len(native_w['checks'])>=20))
    # Separate node files and every action in a separate native process.
    engine=R/'native/appleseed/cultivate.py'
    nodes={n:root/n for n in ('NorthWorkshop','SouthWorkshop','Traveler')}
    def call(n,*args,fail=False):
        p=subprocess.run([sys.executable,'-B',str(engine),'--state',str(nodes[n]),*map(str,args)],check=False,capture_output=True,text=True)
        if fail:
            assert p.returncode!=0;return p.stderr
        assert p.returncode==0,p.stderr
        return json.loads(p.stdout)
    for n in nodes:call(n,'init',n)
    ids={n:call(n,'board')['world']['id'] for n in nodes}
    check('three independently born identities',lambda:yes(len(set(ids.values()))==3))
    def transfer(src,dst,id,filename):
        file=root/filename;call(src,'carry',id,file,'--confirm')
        envelope=json.loads(file.read_text())
        assert 'challenge' not in envelope['payload'] and 'lots' not in envelope['payload']
        r=call(dst,'receive',file);assert r['id']==id
        return V.sha(file)
    def roundtrip(recv,build,cap,examples,holdout,tag):
        req=call(recv,'ask','Count packing groups','Arithmetic-only reusable handoff',[0,256].__str__(),json.dumps(examples),json.dumps(holdout),'--confirm')['id']
        assert transfer(recv,'Traveler',req,tag+'-q1.json')==transfer('Traveler',build,req,tag+'-q2.json')
        response=call(build,'respond',req,'--confirm');assert response['status']=='PROPOSED';rid=response['id']
        assert transfer(build,'Traveler',rid,tag+'-r1.json')==transfer('Traveler',recv,rid,tag+'-r2.json')
        call(recv,'run',rid,7,'--confirm',fail=True)
        assert call(recv,'test',rid,'--confirm')['passed']
        call(recv,'decide',rid,'accept','--confirm')
        assert response['recipe']=={'family':'ceil-div','divisor':cap}
        return {'request':req,'response':rid,'recipe':response['recipe'],'state':str(nodes[recv])}
    a=roundtrip('NorthWorkshop','SouthWorkshop',3,[[1,1],[3,1],[4,2],[6,2]],[[0,0],[7,3],[16,6]],'water')
    b=roundtrip('SouthWorkshop','NorthWorkshop',4,[[1,1],[4,1],[5,2],[8,2]],[[0,0],[9,3],[19,5]],'books')
    check('two reciprocal traveling tools, held-out local tests, no pre-admission invocation',lambda:yes(a['response']!=b['response']))
    # Use actual admitted recipe as a typed operator in a compound instrument.
    f=field('sealed identical water jugs (fictional)',9,3,[5,2,4]);f['lots'][2]['permission']='unknown'
    g=field('book boxes (fictional)',11,4,[6,8])
    def recv(x):return {'state':x['state'],'response':x['response']}
    route,report=V.compose(f,recv(a));r=report['outputs']['result']
    route2,report2=V.compose(g,recv(b));s=report2['outputs']['result']
    check('NorthWorkshop: partial 7 of 9, 3+3+1, unknown stock never used',lambda:yes(r['planned']==7 and r['shortfall']==2 and r['batches']==[3,3,1] and r['lots'][2]['allocated']==0))
    check('SouthWorkshop: 11 boxes, 4+4+3, three remain',lambda:yes(s['planned']==11 and s['batches']==[4,4,3] and sum(x['unallocated'] for x in s['lots'])==3))
    check('strong direct arithmetic baseline agrees on both cases',lambda:yes(V.direct(f)==r and V.direct(g)==s))
    check('frozen compound route runs without replanning',lambda:yes(out(f,recv(a),route)==r))
    check('changed capacity cannot borrow prior authority',lambda:refuse(lambda:out({**f,'capacity':4},recv(a),route)))
    check('unknown and failed goods excluded',lambda:yes(out({**f,'lots':[{'id':'bad','quantity':99,'identity':'unknown','permission':'allowed','condition':'failed'}]})['planned']==0))
    check('no checked load, no plan',lambda:refuse(lambda:out({**f,'checked_load':False})))
    check('negative quantity rejected',lambda:refuse(lambda:out({**f,'need':-1})))
    check('duplicate lot rejected',lambda:refuse(lambda:out({**f,'lots':[f['lots'][0]]*2})))
    altered=copy.deepcopy(route);altered['steps'].reverse()
    check('changed frozen instructions refused',lambda:refuse(lambda:out(f,recv(a),altered)))
    bad=copy.deepcopy(f);bad['lots'][0]['permission']='denied'
    check('permission withdrawal changes proposed stock',lambda:yes(out(bad,recv(a))['planned']==2))
    # One surviving settlement, removed predecessor and carrier. Fresh process
    # actually invokes the compound instrument against survivor SQLite.
    shutil.rmtree(nodes['SouthWorkshop']);shutil.rmtree(nodes['Traveler'])
    for p in root.glob('*.json'):p.unlink()
    f2=field('sealed identical jugs (fictional)',13,3,[15])
    inp=root/'field.json';inp.write_text(json.dumps(f2));froz=root/'frozen.json';froz.write_text(json.dumps(route))
    p=subprocess.run([sys.executable,'-B',str(R/'village.py'),str(inp),'--state',a['state'],'--response',a['response'],'--frozen',str(froz)],check=True,capture_output=True,text=True)
    cold=json.loads(p.stdout)['return']['outputs']['result']
    check('offline survivor retains compound instrument after donor and relay removed',lambda:yes(cold['planned']==13 and cold['batches']==[3,3,3,3,1]))
    # Native Guild: one real software receipt in synthetic local desk, no human
    # observation or review invented. Its field quest remains blocked until reviewed.
    seed={'schema':'reclamation.guild-world/v1','mission':'Test practical village tool locally','context':{},'quests':[]}
    path=root/'guild.json';path.write_text(json.dumps(seed));guild=Guild(root/'guild.sqlite',path)
    for i,role in [('owner','owner'),('builder','agent'),('witness','witness')]:guild.record(i,'join',{'role':role,'name':i,'skill':'all'})
    q={'id':'village-pack','district':'hearth','title':'Assemble supply plan','kind':'compute','skill':'planning','requires':[],'goal':'Propose feasible batches','acceptance':'Machine receipt first; field witness separately','effort':1}
    h={**q,'id':'field-witness','kind':'human','title':'Try it on an ordinary real need','requires':['village-pack'],'goal':'Record actual usefulness if voluntarily tried'}
    for quest in (q,h):guild.record('owner','commission',{'quest':quest,'request':'Synthetic local rehearsal'})
    guild.record('builder','claim',{'id':'village-pack','seconds':360})
    receipt={'finding':'Native recipient recipe composed into local supply plan','evidence':[{'kind':'EXECUTED_TEST','source':'Civilization Seed 003 trial','claim':'7 of 9 and independent replay; no physical action'}],'missing':['Actual field use and independent feedback'],'next':'Try on personally checked ordinary items','boundary':'Software only; no external effects'}
    guild.record('builder','submit',{'id':'village-pack','receipt':receipt})
    refuse(lambda:guild.record('builder','review',{'id':'village-pack','reason':'self','verdict':'accept'}))
    board=guild.export();states={x['id']:x['state'] for x in board['quests']}
    check('native Guild receipt REVIEW; human gate not falsely completed',lambda:yes(states=={'village-pack':'REVIEW','field-witness':'BLOCKED'}))
    # Export shared tool, never the underlying private stock or observation.
    export={'schema':'village.reusable/v1','tool':a['recipe'],'route':route,'scope':'bounded arithmetic and typed input','contains_private_stock':False,'authority':'NONE','recipient_admission_required':True}
    check('clean transferable compound specification',lambda:yes('lots' not in export and 'field' not in export and 'response' not in export and 'item' not in export))
    # New independent settlement receives the *same* frozen compound specification.
    # Retained, admitted recipe is copied into a native response; no candidate search.
    V.validate_spec(export);nodes['Fourth']=root/'Fourth';call('Fourth','init','Fourth Garden')
    assert call('Fourth','board')['parcels']==[]
    req=call('Fourth','ask','Group ordinary craft packets','Arithmetic only',json.dumps([0,256]),json.dumps([[2,1],[3,1],[7,3]]),json.dumps([[0,0],[11,4],[17,6]]),'--confirm')['id']
    transfer('Fourth','NorthWorkshop',req,'fourth-q.json')
    donor=A.World(nodes['NorthWorkshop'])
    try:
        rid=V.extend_from_admitted(donor,a['response'],req,export,True)
        check('inherited recipe cannot be sent without donor choice',lambda:refuse(lambda:V.extend_from_admitted(donor,a['response'],req,export,False)))
    finally:donor.db.close()
    transfer('NorthWorkshop','Fourth',rid,'fourth-r.json')
    call('Fourth','run',rid,11,'--confirm',fail=True)
    assert call('Fourth','test',rid,'--confirm')['passed']
    call('Fourth','decide',rid,'accept','--confirm')
    fourth=out(field('ordinary craft packets (fictional)',17,3,[18]),{'state':str(nodes['Fourth']),'response':rid},export['route'])
    check('fresh settlement reuses compound route and retained recipe without candidate discovery',lambda:yes(fourth['planned']==17 and fourth['batches']==[3,3,3,3,3,2]))
    shutil.rmtree(nodes['NorthWorkshop'])
    fourthcold=out(field('blanket bundles (fictional)',5,3,[6]),{'state':str(nodes['Fourth']),'response':rid},export['route'])
    check('fourth survives removal of all original settlement histories',lambda:yes(fourthcold['batches']==[3,2]))
    result={'schema':'village.receipt/v1','checks':checks,'inherited':inherited,'wellspring_checks':len(native_w['checks']),'genesis_registry_id':reg['registry_id'],'examples':[r,s,cold,fourth,fourthcold],'cold_return':True,'direct_baseline_equal':True,'guild_states':states,'field_witness':'OUTSTANDING','actual_aid':0,'physical_actions':0,'export':export}
    (R/'proof'/'village-receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    (R/'proof'/'transferable-spec.json').write_text(json.dumps(export,indent=2)+'\n')
    (R/'proof'/'practice-field.json').write_text(json.dumps(f,indent=2)+'\n')
    (R/'proof'/'local-recipe.json').write_text(json.dumps(V.compose(f)[0],indent=2)+'\n')
    print(f'{len(checks)} new integration controls passed; {len(native_w["checks"])} Wellspring controls; Genesis suites rerun. Human use outstanding.')
if __name__=='__main__':main()
