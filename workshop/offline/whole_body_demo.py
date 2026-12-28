"""Native two-runtime receiver crossing and successful composition, entirely synthetic."""
from pathlib import Path
import argparse,copy,json,tempfile
import repertoire as r
import repertoire_transport as rt
import laboratory as lab
import whole_body as wb
from static_memory import MemoryHome
from repertoire_demo import fixture,REPO,REVIEW,TASK,PROBES,EXPECTED
def run(out=None):
 with tempfile.TemporaryDirectory() as td:
  root=Path(td);mirror,donor,current=fixture(root);b=r.binds({REPO:str(mirror)});offer=r.inspect(REPO,donor,b)[0];home=MemoryHome(root/'memory')
  baseline=lab.Lab().plan(TASK);assert baseline['candidates']==[]
  mode='portable' if __import__('os').name=='nt' else 'native'
  native_root=root/'native-receiver';e=wb.init(native_root,True,mode)
  rt.keygen(root/'sender.pem',root/'sender.json',True);public=lab.read_json(root/'sender.json');packet=rt.seal(offer,rt.key(root/'sender.pem'),e['public_key'],b,True)
  proof=wb.receive(packet,public,e,native_root,b,True)
  assert wb.verify_stored(proof,offer) and r.state(home)[0] is None
  # Repeated delivery does not create extra journal events.
  assert wb.receive(packet,public,e,native_root,b,True)==proof
  reviewed=r.review(offer,REVIEW,b);assert reviewed['verdict']=='SUPPORTS_RECEIVER_EXAMPLES'
  parent=wb.admit(home,proof,reviewed,b,None,True)
  living=r.LivingLab(MemoryHome(root/'memory'),b);report=living.discover();assert len(report['offers'])==15 and not report['received_holds']
  plan=living.plan(TASK);assert plan['candidates'];challenge=living.challenge(plan,PROBES);expected=EXPECTED[challenge['selected_index']]
  receipt,artifact=living.evaluate(plan,challenge,expected,True);lab.verify_receipt(receipt);assert artifact==expected
  chosen=next(x for x in receipt['checks'] if x['candidate']==receipt['selected']);assert offer['alias'] in chosen['route'];expanded=sum(len(living.expansion.get(x,[x])) for x in chosen['route']);assert expanded==9
  kept=lab.keep(home,receipt,None,True)
  # Tampering with independent custody bytes must withdraw availability, even though memory stays.
  f=next((native_root/'payloads').iterdir());original=f.read_bytes();f.write_bytes(b'changed synthetic proof')
  available,held=r.LivingLab(home,b).available();assert offer['alias'] not in available and held['received_holds']
  f.write_bytes(original);assert wb.verify_stored(proof,offer)
  # Native HOLD remains intact while local admission has separate evidence.
  native=proof['native'];assert native['snapshot']['admitted']==[]
  summary={'schema':'whole-body-027-benchmark/v1','scope':'Fictional actual local Git mirror and bounded typed text operations. Native reLATTE TypeScript protocol/custody and independent GHoT Python signature profile. No private archives or network exchange.',
   'source':{'native_repo':'the-static-collective/reLATTE','commit':'d2f18b0a26d177c76ebfe45edcf93aa60c10fd49','donor_fixture_commit':donor,'current_fixture_commit':current,'filename_profile':mode},
   'transport':{'crossing':packet['envelope']['crossing_id'],'sender':packet['envelope']['source_particular'],'native_receiver':e['receiver_particular'],'receipt_ids':[native[x]['receipt_id'] for x in ('received','disposition','custody')],'receipt_kinds':[native[x]['kind'] for x in ('received','disposition','custody')],'payload_sha256':native['custody']['extensions']['local_receiver']['payload_custody']['sha256'],'native_journal_events':3,'native_admitted':0,'independent_python_signature_checks':3,'cold_replay':True,'idempotent_delivery':True,'tampered_custody_withdraws_availability':True},
   'review':{'receiver_examples':len(REVIEW),'supported':sum(x['result']=='SUPPORTS' for x in reviewed['checks']),'local_repertoire_memory':parent['id']},
   'composition':{'baseline_candidates':len(baseline['candidates']),'available_instruments':len(report['offers']),'candidate_routes':len(plan['candidates']),'matches':receipt['ambiguity'],'selected_route':chosen['route'],'expanded_operations':expanded,'artifact':artifact,'experiment_memory':kept['id'],'graph_verified':True},
   'private_keys_in_distribution':False,'authority':'Only separate confirmed Workshop-local admission; native custody is HOLD.'}
  if out:
   # Public-only specimen: no key file, executable archive code, or actual receiver root.
   for name,data in [('benchmark',summary),('enrollment-public',e),('signed-crossing',packet),('native-receipts',native),('independent-review',reviewed),('plan',plan),('challenge',challenge),('experiment-receipt',receipt)]:lab.write_json(out/(name+'.json'),data)
   lab.write_new(out/'artifact.txt',artifact.encode())
  return summary
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path);a=p.parse_args()
 if a.out:a.out.mkdir(parents=True,exist_ok=False)
 print(json.dumps(run(a.out),indent=2,ensure_ascii=False))
