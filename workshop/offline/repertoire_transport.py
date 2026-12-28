#!/usr/bin/env python3
"""Native GHoT reLATTE v0 P-256 signature profile + Workshop receiver policy.
This is not the full reLATTE TypeScript LocalReceiver. Signatures authenticate
an offer from a pinned key; only explicit local review admits a declarative alias.
No network and no private key data in packets, memory, or benchmark artifacts.
"""
from __future__ import annotations
import argparse, hashlib, json, shutil, tempfile, sys
from pathlib import Path
from types import ModuleType
import repertoire as r
import laboratory as lab
from static_memory import MemoryHome, req

PIN='3c20b45bc57809e92cb30ddca883cfedcffcdfb4027337bb4f242001332f067f'
BLOB='2b3b3ccb656e92597ba589735757667ed5bc1285'
PATH=lab.ROOT/'donors/ghot-026/relatte_identity.py'
PROFILE='static-workshop.repertoire-crossing/v1'
RECEIVER='static-workshop:repertoire-receiver/v1'
SENDER='static-workshop:repertoire-sender/v1'
CONTRACT='static-workshop.repertoire/v1'

def native():
    raw=PATH.read_bytes();req(lab.bytes_sha(raw)==PIN and hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==BLOB,'GHoT signature source pin mismatch.')
    req(shutil.which('openssl') is not None,'Install an offline OpenSSL executable to use signed transport; local unsigned review remains separate.')
    m=ModuleType('repertoire_native_relatte_identity');m.__file__=str(PATH);exec(compile(raw,str(PATH),'exec'),m.__dict__);return m

def key(path):
    p=Path(path);req(p.is_file() and not p.is_symlink() and p.stat().st_size<=16384,'Choose an existing bounded local private key file.');return native().IdentityKey(p)

def public(value):return native().normalize_public_jwk(value)

def keygen(key_path,pub_path,confirm):
    req(confirm is True,'Explicit local key generation approval required.')
    k,p=Path(key_path),Path(pub_path);req(k.resolve()!=p.resolve() and not k.exists() and not p.exists() and not k.is_symlink() and not p.is_symlink(),'Choose two new key paths.')
    with tempfile.TemporaryDirectory() as td:
        n=native();generated=n.IdentityKey.load_or_create(Path(td)/'private.pem');pub=generated.public_jwk()
        lab.write_new(k,(Path(td)/'private.pem').read_bytes());lab.write_json(p,pub)
    return {'particular':n.particular_for_public_key(pub),'public_key':pub,'private_key_exported':False,'scope':'Local new signing identity; no identity or repository ownership claim.'}

def crossing_draft(offer,sender,receiver,at):
    n=native();sp=n.particular_for_public_key(sender);rp=n.particular_for_public_key(receiver)
    req(sp!=rp,'Sender and receiver must be independent key identities.')
    return {'schema':'relatte.crossing-envelope/v0','protocol_version':'0','source_particular':sp,'source_world':SENDER,'source_history_head':offer['source']['commit'],'parents':[],'declared_kind':PROFILE,'payload_refs':[{'address':'sha256:'+offer['id'],'role':'instrument-offer','media_type':'application/json'}],'requested_effect':'REVIEW_ONLY','capability_ref':'sha256:'+r.digest(offer['primitive_contracts']),'privacy_policy':'PRIVATE_LOCAL_TRANSFER','audience_policy':rp,'return_address':sp,'created_at':at,'extensions':{'profile':PROFILE,'offer_id':offer['id'],'receiver_particular':rp,'source_manifest_sha256':offer['source']['manifest_sha256'],'authority':'NONE'}}

def seal(offer,sender_key,receiver_public,bindings,confirm):
    req(confirm is True,'Explicit local transfer approval required.')
    r.verify_offer(offer,bindings,lab.Lab());n=native();sender=sender_key.public_jwk();receiver=public(receiver_public)
    envelope=n.sign_crossing(crossing_draft(offer,sender,receiver,n.timestamp_now()),sender_key)
    req(n.verify_crossing(envelope),'Native signature self-check failed.')
    return {'schema':PROFILE,'offer':offer,'envelope':envelope}

def verify_packet(packet,sender_public,receiver_public):
    n=native();sender=public(sender_public);receiver=public(receiver_public)
    req(type(packet) is dict and set(packet)=={'schema','offer','envelope'} and packet['schema']==PROFILE,'Wrong crossing packet schema.')
    o=r.checkseal(packet['offer'],'offer');e=packet['envelope'];req(type(e) is dict,'Invalid envelope.')
    req(e.get('signing',{}).get('public_key')==sender,'Sender not the explicitly trusted key.')
    req(n.verify_crossing(e),'Native crossing signature refused.')
    expected=crossing_draft(o,sender,receiver,e['created_at'])
    req({k:v for k,v in e.items() if k not in ('signing','crossing_id')}==expected,'Crossing payload, audience or contract mismatch.')
    return o

def received_draft(packet,receiver_public,at):
    n=native();p=n.particular_for_public_key(receiver_public);e=packet['envelope'];o=packet['offer']
    return {'schema':'relatte.receipt/v0','crossing_id':e['crossing_id'],'world_id':RECEIVER,'receiver_particular':p,'kind':'RECEIVED','semantic_effect':'none','contract_ref':CONTRACT,'pre_state_ref':None,'post_state_ref':None,'descendant_refs':[],'residual_refs':['sha256:'+o['id']],'note':'Source offer received; HOLD for independent local review.','created_at':at,'extensions':{'profile':PROFILE,'disposition':'HOLD_FOR_REVIEW','offer_id':o['id'],'authority':'NONE'}}

def receive(packet,sender_public,receiver_key,bindings,confirm):
    req(confirm is True,'Explicit receiver custody approval required.');n=native();receiver=receiver_key.public_jwk()
    offer=verify_packet(packet,sender_public,receiver);r.verify_offer(offer,bindings,lab.Lab())
    receipt=n.sign_receipt(received_draft(packet,receiver,n.timestamp_now()),receiver_key)
    transfer={'packet':packet,'receipt':receipt,'trusted_sender':public(sender_public),'receiver_public':receiver}
    verify_stored(transfer,offer);return transfer

def verify_stored(transfer,offer):
    req(type(transfer) is dict and set(transfer)=={'packet','receipt','trusted_sender','receiver_public'},'Invalid retained crossing.')
    n=native();o=verify_packet(transfer['packet'],transfer['trusted_sender'],transfer['receiver_public']);req(o==offer,'Crossing binds a different offer.')
    receipt=transfer['receipt'];receiver=public(transfer['receiver_public']);particular=n.particular_for_public_key(receiver)
    req(n.verify_receipt(receipt,expected_public_key=receiver,expected_receiver_particular=particular),'Native receiver receipt signature refused.')
    req({k:v for k,v in receipt.items() if k not in ('signing','receipt_id')}==received_draft(transfer['packet'],receiver,receipt['created_at']),'Receiver receipt does not bind crossing and HOLD disposition.')
    return True

def signed_admit(home,transfer,review,sender_public,receiver_key,bindings,parent,confirm):
    req(confirm is True,'Explicit receiver admission required.');n=native();offer=transfer['packet']['offer']
    req(transfer['trusted_sender']==public(sender_public) and transfer['receiver_public']==receiver_key.public_jwk(),'Receiver or trusted sender key differs from the retained crossing.')
    verify_stored(transfer,offer)
    # Sign a separate local disposition, not a donor ownership or semantic-truth grant.
    saved=r.admit(home,offer,review,bindings,parent,True,transport=transfer)
    receipt=n.sign_receipt({'schema':'relatte.receipt/v0','crossing_id':transfer['packet']['envelope']['crossing_id'],'world_id':RECEIVER,'receiver_particular':receiver_key.particular(),'kind':'ADMIT','semantic_effect':'local-declarative-alias','contract_ref':CONTRACT,'pre_state_ref':parent,'post_state_ref':saved['id'],'descendant_refs':['sha256:'+offer['id']],'residual_refs':[],'note':'Local review only; no source code execution or donor authority.','created_at':n.timestamp_now(),'extensions':{'profile':PROFILE,'offer_id':offer['id'],'review_id':review['id'],'authority':'RECEIVER_LOCAL_ONLY'}},receiver_key)
    req(n.verify_receipt(receipt,expected_public_key=transfer['receiver_public'],expected_receiver_particular=receiver_key.particular()),'Admission receipt signing check failed after local memory commit.')
    return {'memory':saved,'disposition':receipt,'authority':'RECEIVER_LOCAL_ONLY','scope':'Signed local receiver decision, not reLATTE TypeScript LocalReceiver or donor adoption.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--home',type=Path);p.add_argument('--bindings',type=Path);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('keygen');a.add_argument('key');a.add_argument('public')
    a=s.add_parser('seal');a.add_argument('offer');a.add_argument('sender_key');a.add_argument('receiver_public');a.add_argument('--out',required=True)
    a=s.add_parser('receive');a.add_argument('packet');a.add_argument('sender_public');a.add_argument('receiver_key');a.add_argument('--out',required=True)
    a=s.add_parser('admit');a.add_argument('transfer');a.add_argument('review');a.add_argument('sender_public');a.add_argument('receiver_key');a.add_argument('--parent');a.add_argument('--out',required=True)
    for q in s.choices.values():q.add_argument('--confirm',action='store_true')
    a=p.parse_args();req(a.confirm,'Use --confirm for the explicit local action.')
    if a.cmd=='keygen':result=keygen(a.key,a.public,True)
    else:
        req(a.bindings is not None,'Provide explicit --bindings.')
        b=r.binds(r.strict_json(lab.checked_file(a.bindings,65536)))
        if a.cmd=='seal':result=seal(lab.read_json(a.offer),key(a.sender_key),lab.read_json(a.receiver_public),b,True)
        elif a.cmd=='receive':result=receive(lab.read_json(a.packet),lab.read_json(a.sender_public),key(a.receiver_key),b,True)
        else:result=signed_admit(MemoryHome(a.home),lab.read_json(a.transfer),lab.read_json(a.review),lab.read_json(a.sender_public),key(a.receiver_key),b,a.parent,True)
        lab.write_json(a.out,result)
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
if __name__=='__main__':main()
