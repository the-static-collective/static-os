"""Standalone type-checking organ. Emits a bounded canonical stack plan."""
import json,sys
LIMIT=1_000_000
# Operation names and signatures recovered from CARP SEED 032 construct.c.
SIG={**{k:('int','int') for k in ('add','sub','mul','min','max')},
     **{k:('int','bool') for k in ('eq','lt')},
     **{k:('bool','bool') for k in ('and','or')}}
def require(ok,message):
 if not ok:raise ValueError(message)
def plan(req):
 require(isinstance(req,dict) and set(req)=={'schema','inputs','tokens'} and req['schema']=='carpstem.program/v1','program schema')
 inputs,tokens=req['inputs'],req['tokens'];require(isinstance(inputs,list) and 1<=len(inputs)<=8 and all(t in ('int','bool') for t in inputs),'input types');require(isinstance(tokens,list) and 1<=len(tokens)<=64,'token budget')
 stack=[]
 for token in tokens:
  if isinstance(token,dict):
   require(len(token)==1,'literal');t,v=next(iter(token.items()));require((t=='int' and type(v) is int and abs(v)<=LIMIT) or (t=='bool' and type(v) is bool),'literal type/range');stack.append(t)
  elif isinstance(token,str) and token in [f'arg{i}' for i in range(len(inputs))]:stack.append(inputs[int(token[3:])])
  else:
   require(isinstance(token,str) and token in SIG,'unknown operation');i,o=SIG[token];require(stack[-2:]==[i,i],'operand types');stack[-2:]=[o]
 require(len(stack)==1,'unbalanced stack')
 return {'schema':'carpstem.plan/v1','inputs':inputs,'tokens':tokens,'result':stack[0]}
def read_request():
 raw=sys.stdin.buffer.read(32769)
 if len(raw)>32768:raise ValueError('payload budget')
 return json.loads(raw)
if __name__=='__main__':
 try:print(json.dumps(plan(read_request()),sort_keys=True,separators=(',',':')))
 except (ValueError,TypeError,KeyError,IndexError) as e:print('REFUSE: '+str(e),file=sys.stderr);sys.exit(2)
