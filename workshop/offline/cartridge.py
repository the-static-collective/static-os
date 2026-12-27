"""One portable, inert CarpCrater lesson. No code, authority, notebook, or archive transfer."""
import hashlib, json
from pathlib import Path
from school import canonical, normalized, text, verify

ROOT=Path(__file__).resolve().parent
SCHEMA='static.apprentice-cartridge/v1'
ENGINE={
 'owner':'the-static-collective/static-os',
 'commit':'13e1418ffd9af8c51828b51046922348f43bd23f',
 'tool_schema':'carpcrater.tool/v2',
 'browser_sha256':'f2a7c03ea2a7edd2af30b86318b29edb69334c524e7b306cdc2794106c18b2e1',
 'python_sha256':'a9e0bef5280cf152c5f3ca8f6ac55641702620c1e756a3d19bb531c8acbac0dd'
}
def digest(value):return hashlib.sha256(canonical(value).encode('utf8')).hexdigest()
def runtime_check():
 for rel,expected in [('web/carp-engine.js',ENGINE['browser_sha256']),('donors/carpcrater/line_tool.py',ENGINE['python_sha256'])]:
  if hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()!=expected:raise ValueError('Local recipe runtime differs from the pinned edition.')
def make(goal,tool,holdout):
 runtime_check()
 goal=text(goal,500,False)
 if not verify(tool,holdout)['passed']:raise ValueError('Fresh check did not pass. No cartridge made.')
 body={'schema':SCHEMA,'engine':dict(ENGINE),'goal':goal,'tool':tool,'independent_check':holdout}
 return {'body':body,'sha256':digest(body)}
def replay(c):
 runtime_check()
 if type(c) is not dict or set(c)!={'body','sha256'} or type(c['body']) is not dict:raise ValueError('Choose one Apprentice Forge cartridge, not a notebook or program.')
 b=c['body']
 if set(b)!={'schema','engine','goal','tool','independent_check'} or b['schema']!=SCHEMA:raise ValueError('Unsupported cartridge shape.')
 if b['engine']!=ENGINE:raise ValueError('This cartridge needs a different pinned runtime.')
 if len(canonical(c).encode('utf8'))>48000:raise ValueError('Cartridge exceeds the transfer limit.')
 if c['sha256']!=digest(b):raise ValueError('Cartridge checksum differs. Ask for the original copy.')
 text(b['goal'],500,False)
 check=verify(b['tool'],b['independent_check'])
 if check['passed'] is not True:raise ValueError('Independent check disagrees. Nothing kept.')
 return {'goal':b['goal'],'tool':b['tool'],'independent_check':b['independent_check'],'sha256':c['sha256'],'check':check}
def own_check(c,trial):
 p=replay(c)
 if not isinstance(trial,dict) or set(trial)!={'input','expected'}:raise ValueError('Provide a fresh receiver example.')
 if trial['input']==p['independent_check']['input']:raise ValueError('Try new input, not the sender’s fresh check.')
 r=verify(p['tool'],trial)
 return dict(r,cartridge_sha256=p['sha256'],review_sha256=digest({'cartridge_sha256':p['sha256'],'trial':trial}))
def catalog(school):
 with school.lock:
  d=school.read();current={}
  for r in d['lessons']:
   if r.get('status')=='confirmed' and verify(r['tool'],r['holdout'])['passed']:current[normalized(r['goal'])]=r
  return [{'goal':r['goal'],'id':r['id']} for r in reversed(list(current.values()))]
def export_one(school,goal):
 r=school.state(goal)['lesson']
 if not r:raise ValueError('Keep a verified lesson first.')
 return make(r['goal'],r['tool'],r['holdout'])
def preview(school,c):
 p=replay(c)
 r=school.state(p['goal'])['lesson']
 body={'goal':p['goal'],'tool':p['tool'],'holdout':p['independent_check'],'receipt':p['check'],'status':'confirmed'}
 p['existing']='same' if r and r['id']==digest(body) else 'conflict' if r else 'none'
 return p
def keep(school,c,trial,review_sha256,confirmed):
 if confirmed is not True:raise ValueError('Choose to keep this skill after reviewing the checks.')
 p=replay(c);r=own_check(c,trial)
 if r['passed'] is not True:raise ValueError('Your fresh check failed. Nothing kept.')
 if r['review_sha256']!=review_sha256:raise ValueError('The reviewed example changed. Run the check again.')
 # Original rule and third point remain attached, recipient's check is separate local evidence.
 # save() refuses an accidental revision, even if a conflicting local version appeared after preview.
 return school.save(p['goal'],p['tool'],p['independent_check'],True,provenance={
  'kind':'apprentice-cartridge','sha256':p['sha256'],'receiver_check':trial,'receiver_receipt':r
 })
PRACTICE_GOAL='Make song titles from a filename list'
PRACTICE_TOOL={'schema':'carpcrater.tool/v2','name':PRACTICE_GOAL,'steps':['audio','basename','stem'],
 'tests':[['album/Aurora.wav\ncover.jpg\nalbum/Blue.flac','Aurora\nBlue'],
          ['album/Canopy.ogg\nalbum/Drift.mp3\nnotes.txt','Canopy\nDrift']]}
PRACTICE_CHECK={'input':'set\\Zebra.wav\ncover.png\nset\\Amber.FLAC\nset\\Zebra.wav\nset\\Moon.ogg','expected':'Zebra\nAmber\nZebra\nMoon'}
PRACTICE_RECEIVER={'input':'pass/Last.WAV\nposter.jpg\npass/First.opus\npass/Last.WAV','expected':'Last\nFirst\nLast'}
def practice():
 return {'cartridge':make(PRACTICE_GOAL,PRACTICE_TOOL,PRACTICE_CHECK),'trial':PRACTICE_RECEIVER}
