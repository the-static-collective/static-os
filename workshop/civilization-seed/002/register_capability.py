"""Promote only a witnessed bounded digital behavior into a reusable inert cartridge."""
from growth import *
from audit_growth import audit
def registry_for(packet):
 w=audit(packet);full=w['checks']['full'];p=packet['full']['grown'];fixed=packet['full']['fixed']
 require(full['independent_expected_pairs']==2 and p['stock_g'].get('matched-kit')==4 and fixed['stock_g'].get('matched-kit',0)==0,'New operation has not passed discriminating experiment')
 require(p['stock_g']['reference-gauge']==2 and p['stock_g']['sorting-board']==68,'Reusable instrument missing')
 receipt=read(R/'design/gauge-receipt.json');require(receipt['svg_sha256']==sha(R/'design/reference-gauge.svg') and receipt['nominal_mm']==[30,20] and receipt['physical_print'] is False,'Changed surface gauge design')
 body={'schema':'genesis-quarry.registry/v1','parent_seed_sha256':PARENT_SHA,'native_factory_sha256':FACTORY_SHA,
       'operation':PAIR_CONTRACT,'gauge_design_sha256':receipt['svg_sha256'],'operation_code_sha256':sha(R/'growth.py'),'fixture_receipt_sha256':digest(packet),'independent_witness_sha256':digest(w),
       'status':'DIGITAL_REUSE_ADMITTED_ONLY','physical_admission':False,'publication':False,'authority':'NONE'}
 return {**body,'registry_id':digest(body)}
def validate_registry(packet,candidate):
 require(registry_for(packet)==candidate,'Changed, missing or unproved operation registry')
 return candidate
if __name__=='__main__':
 x=registry_for(read(R/'evidence/growth.json'));save(R/'evidence/registry.json',x);print(x['status'],x['registry_id'])
