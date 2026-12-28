"""Local adapter for the exact JAR;VIS-vendored MOTIF 022–027 goal chain.
Only compose and prepare local data. No arbitrary source execution or mail URI.
"""
import hashlib, importlib.util, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PINS=json.loads((ROOT/'receipts/dialogue-pins.json').read_text())
def verify_pins():
 for path,info in PINS.items():
  raw=(ROOT/path).read_bytes()
  if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=info['blob']:
   raise ValueError('Dialogue source differs from its pinned Git blob.')
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
verify_pins()
composer=load('dialogue_composer','donors/jarvis/experiments/025/example_composer.py')
owner=load('dialogue_prepare','donors/jarvis/experiments/026/prepare_work.py')
def compose(args):
 allowed={'text','choice','own_example','freshness_hours','confirmed','expected_contract_id','correction_of_id'}
 if set(args)-allowed:raise ValueError('Unrecognized dialogue field.')
 result=composer.compose(**args)
 if result['network_requests_sent']!=0 or result['authority'] is not False:raise ValueError('Unexpected dialogue authority.')
 return result
def prepare(args):
 result=owner.prepare(args)
 if result.get('external_effect') is not False or result.get('authority') is not False:raise ValueError('Unexpected work authority.')
 return result
