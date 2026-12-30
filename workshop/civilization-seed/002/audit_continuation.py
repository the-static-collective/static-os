from audit_growth import *
def check_return(previous,arr,p,withdraw=False,cal=True):
 require(p['ancestor_sha256']==digest(previous) and p['arrival_sha256']==digest(arr) and p['withdrawn']==withdraw and p['authority']=='NONE' and p['physical_execution'] is False,'Cold ancestry or scope changed')
 reg=read(R/'evidence/registry.json')
 body={k:v for k,v in reg.items() if k!='registry_id'}
 require(reg['registry_id']==digest(body) and p['operation_registry_sha256']==digest(reg) and reg['fixture_receipt_sha256']==digest(previous) and reg['independent_witness_sha256']==digest(audit(previous)) and reg['operation_code_sha256']==hashlib.sha256((R/'growth.py').read_bytes()).hexdigest() and reg['gauge_design_sha256']==hashlib.sha256((R/'design/reference-gauge.svg').read_bytes()).hexdigest() and reg['status']=='DIGITAL_REUSE_ADMITTED_ONLY' and reg['physical_admission'] is False,'Operation registry evidence changed')
 old=audit(previous)['checks']['full']['grown']
 f=p['fixture'];stock=old['final_stock_g'].copy();held=old['untouched_held_g'].copy()
 if withdraw:held['reference-gauge']=stock.pop('reference-gauge')
 good=check_arrivals(arr,p['arrival_evidence'],R/'fixtures/frames')
 xy,h=measure(R/'fixtures/frames'/('calibration.pgm' if cal else 'calibration-bad.pgm'))
 require(p['calibration']=={'sha256':h,'match':xy==[30,20]},'Cold calibration mismatch')
 for row in arr['parts']:(stock if row['id'] in good else held)['tab:'+row['id']]=1
 require(f['stock_g']==stock and f['quarantine_g']==held,'Resume stock differs from checked ancestor plus arrivals')
 expected={f'pair-{a}-{b}':({'tab:'+a:1,'tab:'+b:1},{'new-kit':2},'reference-gauge',3) for a,b in combinations(good,2)}
 actual={r['id']:(r['inputs_g'],r['outputs_g'],r.get('tool_stock'),r['minutes']) for r in f['recipes']}
 require(actual==expected,'Recipe drift')
 require(all(r['gates']==[r['id'],'calibration'] and r['tool_min_g']==2 and r['cell']=='hand' and r['cost_cents']==0 for r in f['recipes']),'Cold recipe prerequisites changed')
 require(f['gates']=={'calibration':'verified' if cal else 'denied',**{k:'verified' for k in expected}},'Gate drift')
 r=replay(f,p['plan'])
 target=2 if not withdraw and cal and len(good)>=2 and arr['manual_minutes']>=3 else 0
 require(r['final_stock_g'].get('new-kit',0)==target and r['final_stock_g']['matched-kit']==4,'Cold outcome wrong')
 require(r['final_stock_g']['sorting-board']==68 and (r['final_stock_g'].get('reference-gauge',0)==(0 if withdraw else 2)),'Tool unexpectedly consumed')
 require(r['total_grams']==old['total_grams']+len(arr['parts']),'Cross-episode mass mismatch')
 return {'new_pairs':target//2,'previous_kit_grams':4,'total_grams':r['total_grams'],'witness':r}
if __name__=='__main__':
 prior=read(R/'evidence/growth.json');arr=read(R/'fixtures/second-arrivals.json');p=read(R/'evidence/continuation.json')
 out={'retained':check_return(prior,arr,p['retained']),'withdrawn':check_return(prior,arr,p['withdrawn'],withdraw=True),'bad_calibration':check_return(prior,arr,p['bad_calibration'],cal=False)}
 (R/'evidence/continuation-witness.json').write_bytes(canonical(out)+b'\n');print({k:v['new_pairs'] for k,v in out.items()})
