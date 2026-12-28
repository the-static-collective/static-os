"""028 native Ring + CANNON/GRAFT + first reviewed composed instrument."""
from pathlib import Path
import argparse,json,os,tempfile
import repertoire as r,repertoire_transport as rt,whole_body as wb,laboratory as lab,ring_body as body
from static_memory import MemoryHome
from repertoire_demo import fixture,REPO,REVIEW,TASK,PROBES,EXPECTED,html
NEW_REVIEW=[{'input':html('x/Green Apple.WAV','cover.jpg','y/Blue Berry.ogg','x/Green Apple.flac'),'expected':'blue_berry\ngreen_apple'},{'input':html('k/Yellow Star.aac','a/Amber Sun.opus','cover.png','k/Yellow Star.wav'),'expected':'amber_sun\nyellow_star'}]
NEXT_INPUT=html('x/Purple Rain.WAV','cover.jpg','y/A Golden Day.ogg','x/Purple Rain.flac')
NEXT_EXPECTED='A_GOLDEN_DAY\nPURPLE_RAIN'
def run(out=None):
 with tempfile.TemporaryDirectory() as td:
  root=Path(td);mirror,donor,current=fixture(root);bindings=r.binds({REPO:str(mirror)});home=MemoryHome(root/'memory')
  offer=r.inspect(REPO,donor,bindings)[0];receiver=root/'receiver';e=wb.init(receiver,True,'portable' if os.name=='nt' else 'native')
  rt.keygen(root/'sender.pem',root/'sender.json',True);pub=lab.read_json(root/'sender.json');p=rt.seal(offer,rt.key(root/'sender.pem'),e['public_key'],bindings,True);proof=wb.receive(p,pub,e,receiver,bindings,True);review=r.review(offer,REVIEW,bindings);saved=wb.admit(home,proof,review,bindings,None,True)
  native=body.cannon('native-constellation')
  living=r.LivingLab(home,bindings);plan=living.plan(TASK);excluded=[];attempts=[]
  # First probe is evidence. Retries on the same example are corrective training,
  # not fresh independent tests. NEW_REVIEW is reserved for independent promotion.
  for _ in range(len(plan['candidates'])):
   ring=body.route_select(living,plan,excluded=excluded)
   result=body.compose(living,ring,[PROBES[0]],[EXPECTED[0]],True);receipt=result['receipt'];attempts.append({'ring':ring['ring'],'receipt':receipt})
   if receipt['selected']:break
   excluded.extend(x['candidate'] for x in receipt['checks'])
  assert receipt['selected'];selected=next(x for x in receipt['checks'] if x['candidate']==receipt['selected'])
  # Fresh receiver examples not used to choose the composition.
  mem,card=body.promote(home,living,result,NEW_REVIEW,None,True)
  grown=body.ComposedLab(MemoryHome(root/'memory'),bindings);a,report=grown.available();assert card['alias'] in a
  next_result=grown.execute([card['alias'],'line-upper'],'html',NEXT_INPUT,a,trace=True);assert next_result['value']==NEXT_EXPECTED
  # The next bounded search can choose the composed capability without being told its route.
  next_task={'goal':'Uppercase track keys after HTML cleanup','input_kind':'html','train':[{'input':q['input'],'expected':q['expected'].upper()} for q in NEW_REVIEW]}
  next_plan=grown.plan(next_task);alias_candidates=[q for q in next_plan['candidates'] if card['alias'] in q['route']];assert alias_candidates
  # Native parent withdrawal removes the derived capability without deleting history.
  r.withdraw(home,offer['alias'],saved['id'],'Synthetic parent withdrawal',True)
  after=body.ComposedLab(home,bindings);a,h=after.available();assert card['alias'] not in a and h['composition_holds']
  summary={'schema':'whole-body-028-benchmark/v1','scope':'Synthetic file names and local Git fixtures; real native reLATTE custody; exact CANNON constellation slice on native historical source-owned public attention feed, no people contacted. Source-only stage verified, full GRAFT Hypercross/live scout and full CANNON packet not invoked.',
   'native_constellation':{'crossings':len(native['crossings']),'receiver_cases':[{k:x[k] for k in ('receiverPolicy','storedObservations','signaturesVerified','duplicateAppended','revoked')} for x in native['receiver']['cases']],'graft_html_sha256':native['html_sha256']},
   'ring':{'before':ring['candidate_count_before'],'after':ring['candidate_count_after'],'selected_methods':ring['ring']['selected']['selected'],'covered':ring['ring']['all_goals_covered'],'subsets':ring['ring']['subsets_evaluated'],'greedy_coverage':ring['ring']['baselines']['greedy_single_addition']['covered'],'exact_declared_only':True,'training_replayed':True,'observations':len(attempts),'refused_subsets':sum(x['receipt']['selected'] is None for x in attempts),'correction_is_not_fresh_independent_test':True},
   'composition':{'artifact':result['artifact'],'review_sheet_sha256':result['review_sheet']['html_sha256'],'route':selected['route'],'expanded_operations':card['expanded_count'],'new_receiver_examples':len(NEW_REVIEW),'composite_alias':card['alias'],'memory':mem['id'],'next_artifact':next_result['value'],'next_planner_candidates_using_alias':len(alias_candidates),'withdrawn_parent_holds_composite':True},'authority':'NONE apart from explicit local review/admission; no external effects'}
  if out:
   # Public-only fictional demo artifacts; private keys and receiver roots excluded.
   for n,v in [('benchmark',summary),('native-constellation',native),('ring-selection',ring),('selection-attempts',attempts),('experiment-receipt',receipt),('composition-card',card),('next-plan',next_plan),('next-result',next_result)]:
    # Plans can include transient local filesystem paths but only synthetic fixture paths.
    lab.write_json(out/(n+'.json'),v)
   lab.write_new(out/'native-graft-field-kit.html',native['graft_html'].encode());lab.write_new(out/'composition-review.html',result['review_sheet']['html'].encode());lab.write_new(out/'next-artifact.txt',next_result['value'].encode())
  return summary
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path);a=p.parse_args()
 if a.out:a.out.mkdir(parents=True,exist_ok=False)
 print(json.dumps(run(a.out),indent=2,ensure_ascii=False))
