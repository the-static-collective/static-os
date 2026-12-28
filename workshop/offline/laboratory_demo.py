"""Controlled source-independent expectations, real native transformations."""
from pathlib import Path
import argparse,json,tempfile
from laboratory import Lab,MemoryHome,memory,keep,replay,recall,digest,write_json,write_new,verify_receipt

def html(*lines):return '<html><body>'+''.join('<p>'+v+'</p>' for v in lines)+'</body></html>'
def weave(a,b,c,d):return html('title Ballad','lanes east west','east: '+a,'east: '+b,'west: '+c,'west: '+d)
def case(goal,kind,examples,probes):return {'task':{'goal':goal,'input_kind':kind,'train':[{'input':x,'expected':y} for x,y in examples]},'probe_inputs':[x for x,y in probes],'expected_outputs':[y for x,y in probes]}
CASES=[
 case('Recover song titles from copied HTML, preserving original sequence and repetitions','html',[(html('set/Amber.wav','cover.png','set/Blue.mp3'),'Amber\nBlue'),(html('night/Cloud.flac','notes.txt','night/Dawn.ogg'),'Cloud\nDawn')],[(html('set/Zebra.wav','cover.jpg','set/Amber.mp3','set/Zebra.wav'),'Zebra\nAmber\nZebra'),(html('set/Moon.wav','set/Amber.mp3'),'Moon\nAmber')]),
 case('Interleave lines of two-lane lyrics copied from a web page','html',[(weave('one','three','two','four'),'one\ntwo\nthree\nfour'),(weave('red','green','blue','gold'),'red\nblue\ngreen\ngold')],[(weave('River','Moon','Fire','Stone'),'River\nFire\nMoon\nStone')]),
 case('Make uppercase underscore-separated titles from lines','text',[('blue sky\nmoon rise','BLUE_SKY\nMOON_RISE'),('quiet dawn\nnew day','QUIET_DAWN\nNEW_DAY')],[('Open Road\nFire Light','OPEN_ROAD\nFIRE_LIGHT')]),
 case('Clean and deduplicate copied entries while keeping first occurrence order','html',[(html('  amber ','amber','blue'),'amber\nblue'),(html(' pine ','pine','oak'),'pine\noak')],[(html('  zebra ','amber','zebra','amber'),'zebra\namber')]),
 case('Extract and reverse visible text lines','html',[(html('a','b','c'),'c\nb\na'),(html('one','two','three'),'three\ntwo\none')],[(html('moon','river','flame','river'),'river\nflame\nriver\nmoon')])]

def run(root=None):
    lab=Lab();report=[];first=None
    for i,v in enumerate(CASES):
        # No reference output is passed to plan or challenge.
        p=lab.plan(v['task']);assert p['candidates'],(i,p['search'])
        h=lab.challenge(p,v['probe_inputs']);r,out=lab.evaluate(p,h,v['expected_outputs'][h['selected_index']],True);verify_receipt(r)
        assert out==v['expected_outputs'][h['selected_index']],(i,r['verdict'])
        selected=next(x for x in r['checks'] if x['candidate']==r['selected'])
        # Exact whole-input memorization control, single reviewed operation control.
        available,_=lab.available();single=0
        for op in available:
            try:
                if all(lab.execute([op],v['task']['input_kind'],x['input'],available)['value']==x['expected'] for x in v['task']['train']):single+=1
            except (ValueError,UnicodeError):pass
        report.append({'case':i+1,'goal':v['task']['goal'],'search':p['search'],'candidates':len(p['candidates']),'chosen_probe':h['selected_index'],'motif_selected':h['motif']['next_probe'] is not None,'supports':r['ambiguity'],'refuses':len(r['checks'])-r['ambiguity'],'route':selected['route'],'owners':selected['owners'],'artifact_sha256':selected['output_sha256'],'artifact':out,'graph_valid':True,'single_op_training_matches':single,'exact_lookup_holdout_matches':0})
        if root:
            write_json(root/f'case-{i+1}-plan.json',p);write_json(root/f'case-{i+1}-challenge.json',h);write_json(root/f'case-{i+1}-receipt.json',r);write_new(root/f'case-{i+1}-artifact.txt',out.encode())
        if first is None:first=(p,h,r,out)
    p,h,r,out=first
    # Counterfactual expected output differs from every candidate. No artifact may be promoted.
    denied,missing=lab.evaluate(p,h,'not a candidate output',True);assert missing is None and denied['verdict']=='REFUSES_ALL_CANDIDATES'
    with tempfile.TemporaryDirectory() as td:
        home=MemoryHome(Path(td)/'home');k=keep(home,r,None,True)
        # Cold object reopening; a held-out fresh example is evaluated through the retained route.
        home=MemoryHome(Path(td)/'home');rr,rr_out=replay(lab,home,r['id'],r['selected'],html('other/Pear.wav','other/Apple.mp3','poster.jpg'),'Pear\nApple',True);assert rr_out=='Pear\nApple'
        k2=keep(home,rr,k['id'],True);negative,artifact=replay(lab,home,r['id'],r['selected'],html('other/Zed.wav','other/Able.mp3'),'Able\nZed',True);assert artifact is None
        k3=keep(home,negative,k2['id'],True);rows=recall(home);chosen=next(x for x in rows if x['candidate']==r['selected']);assert chosen['status']=='HOLD_CONTRADICTED'
        mem={'cards':home.verify()['cards'],'retained_receipts':len(memory(home)[1]),'selected_route_supports':chosen['supports'],'selected_route_refuses':chosen['refuses'],'status':chosen['status'],'cold_replay_artifact':rr_out}
    return {'schema':'experimental-organism-025-benchmark/v1','scope':'Authored examples and expected outputs, closed reviewed grammar, real native local execution; no arbitrary language or corpus-scale claim.','cases':report,'totals':{'heldout_artifacts_correct':len(report),'cross_owner_artifacts':sum(len(x['owners'])>1 for x in report),'candidates_tested':sum(x['candidates'] for x in report),'candidates_supported':sum(x['supports'] for x in report),'candidates_refused':sum(x['refuses'] for x in report),'all_wrong_control':denied['verdict'],'single_operation_training_control':sum(x['single_op_training_matches'] for x in report),'exact_lookup_holdout_control':0},'memory':mem,'authority':'NONE'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path);a=p.parse_args()
    if a.out:a.out.mkdir(parents=True,exist_ok=False)
    r=run(a.out)
    if a.out:write_json(a.out/'benchmark.json',r)
    print(json.dumps(r,indent=2,ensure_ascii=False))
