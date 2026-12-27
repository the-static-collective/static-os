"""027 native reLATTE reception + existing source-bound Workshop admission.
Two distinct decisions: native HOLD/custody, then independent review and local repertoire admission.
The native receiver's HOLD is never rewritten as ADMIT.
"""
from pathlib import Path
import argparse,base64,json,os,shutil,subprocess,sys
import repertoire as r
import repertoire_transport as rt
import laboratory as lab
from static_memory import MemoryHome,req
PROFILE='static-workshop.native-custody/v1'
ROOT=Path(__file__).resolve().parent
def node(q):
    exe=shutil.which('node');req(exe,'Node.js 24+ with native TypeScript stripping required.')
    raw=json.dumps(q,ensure_ascii=False,allow_nan=False).encode();req(len(raw)<=256*1024,'Native receiver input limit.')
    p=subprocess.run([exe,'--experimental-strip-types',str(ROOT/'relatte-receiver-027.mjs')],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=45,check=False)
    req(p.returncode==0,'Native receiver held: '+p.stderr.decode('utf8','replace')[:400]);req(len(p.stdout)<=512*1024,'Receiver output bound.');return json.loads(p.stdout)
def init(root,confirm,filename_profile=None):
    req(confirm is True,'Explicit new private native receiver required.')
    p=Path(root).expanduser();req(p.is_absolute() and not p.exists() and not p.is_symlink(),'Choose new absolute private receiver directory.')
    return node({'action':'init','root':str(p),'filename_profile':filename_profile})
def check_enrollment(e):
    req(type(e) is dict and set(e)=={'schema','world_id','contract_ref','receiver_particular','public_key','audience','filename_profile'} and e['schema']=='static-workshop.native-receiver-enrollment/v1' and e['world_id']=='static-workshop:whole-body-receiver/v1' and e['contract_ref']==PROFILE and e['filename_profile'] in ('native','portable'),'Wrong native receiver enrollment.')
    n=rt.native();req(n.particular_for_public_key(e['public_key'])==e['audience'] and type(e['receiver_particular']) is str and e['receiver_particular'].startswith('local-receiver:'),'Enrollment key/identity mismatch.')
    return e
def receive(packet,trusted_sender,enrollment,root,bindings,confirm):
    req(confirm is True,'Explicit native receiver custody approval required.');e=check_enrollment(enrollment)
    offer=rt.verify_packet(packet,trusted_sender,e['public_key']);r.verify_offer(offer,bindings,lab.Lab())
    # Offer ID hashes the exact canonical body, not a self-referential JSON file.
    body=r.c.canonical({k:v for k,v in offer.items() if k!='id'}).encode()
    req(lab.bytes_sha(body)==offer['id'],'Offer canonical body mismatch.')
    result=node({'action':'receive','root':str(Path(root).expanduser()),'enrollment':e,'packet':packet,'trusted_sender':trusted_sender,'body_b64':base64.b64encode(body).decode()})
    proof={'schema':PROFILE,'packet':packet,'trusted_sender':rt.public(trusted_sender),'enrollment':e,'receiver_root':str(Path(root).expanduser()),'native':result}
    verify_stored(proof,offer,cold=False);return proof
def verify_stored(proof,offer,cold=True):
    req(type(proof) is dict and set(proof)=={'schema','packet','trusted_sender','enrollment','receiver_root','native'} and proof['schema']==PROFILE,'Wrong native custody proof.')
    e=check_enrollment(proof['enrollment']);n=rt.native()
    o=rt.verify_packet(proof['packet'],proof['trusted_sender'],e['public_key']);req(o==offer,'Native custody binds different offer.')
    cid=proof['packet']['envelope']['crossing_id'];v=proof['native']
    req(type(v) is dict and set(v)=={'received','disposition','custody','snapshot','journal_events','native_scope'} and v['journal_events']==3,'Incomplete native custody.')
    for name,kind in [('received','RECEIVED'),('disposition','R3_HOLD'),('custody','PAYLOAD_BYTES_VERIFIED')]:
        q=v[name];req(n.verify_receipt(q,expected_public_key=e['public_key'],expected_receiver_particular=e['receiver_particular']),'Python witness refused native TypeScript receipt signature.')
        req(q['crossing_id']==cid and q['kind']==kind and q['semantic_effect']=='none' and q['world_id']==e['world_id'] and q['contract_ref']==e['contract_ref'],'Native receipt crossing/policy mismatch.')
    c=v['custody']['extensions']['local_receiver']['payload_custody']
    body=r.c.canonical({k:x for k,x in o.items() if k!='id'}).encode()
    req(c['sha256']==o['id']==lab.bytes_sha(body) and c['byte_length']==len(body) and c['retained'] is True and c['disposition']=='HOLD' and c['receive_receipt_id']==v['received']['receipt_id'] and c['disposition_receipt_id']==v['disposition']['receipt_id'],'Custody material mismatch.')
    snap=v['snapshot'];req(snap['received']==[cid] and snap['held']==[cid] and snap['admitted']==[] and snap['world_id']==e['world_id'] and snap['receiver_particular']==e['receiver_particular'],'Native snapshot does not preserve HOLD.')
    if cold:
        actual=node({'action':'replay','root':proof['receiver_root'],'enrollment':e,'crossing_id':cid,'offer_id':offer['id']});req(actual==v,'Native cold replay no longer matches the recorded custody proof.')
    return True
def admit(home,proof,review,bindings,parent,confirm):
    req(confirm is True,'Explicit Workshop-local admission required.')
    offer=proof['packet']['offer'];verify_stored(proof,offer);return r.admit(home,offer,review,bindings,parent,True,transport=proof)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--home',type=Path);p.add_argument('--bindings',type=Path);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('init');a.add_argument('root');a.add_argument('--out',required=True);a.add_argument('--portable',action='store_true')
    a=s.add_parser('seal');a.add_argument('offer');a.add_argument('sender_key');a.add_argument('enrollment');a.add_argument('--out',required=True)
    a=s.add_parser('receive');a.add_argument('packet');a.add_argument('sender_public');a.add_argument('enrollment');a.add_argument('root');a.add_argument('--out',required=True)
    a=s.add_parser('admit');a.add_argument('proof');a.add_argument('review');a.add_argument('--parent');a.add_argument('--out',required=True)
    for q in s.choices.values():q.add_argument('--confirm',action='store_true')
    a=p.parse_args();req(a.confirm,'Use --confirm for deliberate local action.')
    if a.cmd=='init':out=init(a.root,True,'portable' if a.portable else None)
    else:
        req(a.bindings is not None,'Provide --bindings for exact local source.')
        b=r.binds(r.strict_json(lab.checked_file(a.bindings,65536)))
        if a.cmd=='seal':out=rt.seal(lab.read_json(a.offer),rt.key(a.sender_key),check_enrollment(lab.read_json(a.enrollment))['public_key'],b,True)
        elif a.cmd=='receive':out=receive(lab.read_json(a.packet),lab.read_json(a.sender_public),lab.read_json(a.enrollment),a.root,b,True)
        else:out=admit(MemoryHome(a.home),lab.read_json(a.proof),lab.read_json(a.review),b,a.parent,True)
    lab.write_json(a.out,out);print(json.dumps(out,indent=2,ensure_ascii=False))
if __name__=='__main__':
    try:main()
    except (ValueError,OSError,subprocess.SubprocessError,KeyError,TypeError) as e: print('HOLD:',str(e),file=sys.stderr);sys.exit(1)
