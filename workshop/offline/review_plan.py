"""A bounded real review-planning adapter for the original MOTIF GENIUS007.
Hypothetical variables describe whether a person can attest a review, not physical truth.
"""
import sys
from pathlib import Path
from functools import lru_cache
sys.path.insert(0,str(Path(__file__).resolve().parent/'donors/question-foundry'))
from foundry import Literal,Capability,Instrument,Task,Planner
LABELS={'scope':'confirm that the folder selections cover the intended files','missing':'look into missing original paths','changed':'review changed file contents','added':'review additional files','recoverability':'record a separate restore or readability check'}
def plan(goal,counts,reviewed,pace='balanced'):
 if goal not in ('verify-backup','review-changes') or set(counts)!= {'missingFromPrimary','onlyInPrimary','changed','unchanged'} or any(type(x) is not int or x<0 or x>5000 for x in counts.values()):raise ValueError('Invalid collection facts.')
 allowed={'scope','missing','changed','recoverability' if goal=='verify-backup' else 'added'}
 if not isinstance(reviewed,list) or not set(reviewed)<=allowed or pace not in ('balanced','fewer','none'):raise ValueError('Invalid review state.')
 if goal=='verify-backup':
  focus='missing' if counts['missingFromPrimary'] else 'changed' if counts['changed'] else 'recoverability'
 else:focus='changed' if counts['changed'] else 'missing' if counts['missingFromPrimary'] else 'added'
 required=('scope',focus)
 missing=[k for k in required if k not in reviewed]
 if not missing or pace=='none':return {'status':'STOP','items':[],'why':'Already recorded or optional questions disabled. No new evidence inferred.'}
 # A declared teaching value for making the highest-priority review attestable.
 # Cost units are explicit interaction budgets, not measured time.
 budget=3 if pace=='balanced' else 2
 task=Task('collection review',Instrument(tuple(missing),direct_cost=2,pair_cost=3,can_pair=len(missing)==2,source_ref='Workshop: explicit self-reviewed checkbox attestations'),(Capability('priority-review',tuple(Literal(k,1) for k in missing),reward=8),),budget)
 engine=Planner(task)
 try:answer=engine.choose(engine.root,budget,'FOUNDRY_LOOKAHEAD2')
 finally:
  Planner.branches.cache_clear();Planner.bellman.cache_clear()
 q=answer['query']
 if q is None:return {'status':'STOP','items':[],'why':'No supported question under the declared budget.'}
 # Zero expected capability gain means that with the current budget a question
 # is not sufficient to certify this specific authored target. Do not interrupt.
 top=answer['proposals'][0]
 if top['expected_lookahead_value']<=0:return {'status':'STOP','items':[],'why':'One optional question cannot complete the priority review under your budget. Choose the worksheet checks yourself.','native':top}
 return {'status':answer['status'],'items':[{'id':x.variable,'label':LABELS[x.variable]} for x in q.tests],
         'why':'MOTIF composed or selected a question using declared relative review costs and a finite hypothetical model. Record each review separately; this is not evidence of recoverability.',
         'native':top,'budget':budget,'hypotheses':answer['public_hypotheses_remaining']}
