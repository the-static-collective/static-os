"""Standalone bounded evaluator; independently checks untrusted plan and values."""
import json,sys
CAP=1_000_000
def checked(t,v):
 if t=='bool' and type(v) is bool:return v
 if t=='int' and type(v) is int and -CAP<=v<=CAP:return v
 raise ValueError('value/type/range')
def evaluate(packet):
 if not isinstance(packet,dict) or set(packet)!={'plan','values'}:raise ValueError('request')
 plan=packet['plan'];vals=packet['values']
 if not isinstance(plan,dict) or set(plan)!={'schema','inputs','tokens','result'} or plan['schema']!='carpstem.plan/v1':raise ValueError('plan schema')
 ins,tokens=plan['inputs'],plan['tokens']
 if not isinstance(ins,list) or not 1<=len(ins)<=8 or not isinstance(vals,list) or len(vals)!=len(ins) or not isinstance(tokens,list) or not 1<=len(tokens)<=64:raise ValueError('budget')
 args=[checked(t,v) for t,v in zip(ins,vals)]
 stack=[]
 for tok in tokens:
  if isinstance(tok,dict):
   if len(tok)!=1:raise ValueError('literal')
   t,v=next(iter(tok.items()));stack.append(checked(t,v));continue
  if isinstance(tok,str) and tok in [f'arg{i}' for i in range(len(args))]:stack.append(args[int(tok[3:])]);continue
  if not isinstance(tok,str) or len(stack)<2:raise ValueError('operation/stack')
  b,a=stack.pop(),stack.pop()
  if tok in ('and','or'):
   if type(a) is not bool or type(b) is not bool:raise ValueError('boolean operands')
   v=a and b if tok=='and' else a or b
  else:
   if type(a) is not int or type(b) is not int:raise ValueError('integer operands')
   if tok=='add':v=a+b
   elif tok=='sub':v=a-b
   elif tok=='mul':v=a*b
   elif tok=='min':v=min(a,b)
   elif tok=='max':v=max(a,b)
   elif tok=='eq':v=a==b
   elif tok=='lt':v=a<b
   else:raise ValueError('unknown operation')
  stack.append(checked('bool' if type(v) is bool else 'int',v))
 if len(stack)!=1:raise ValueError('unbalanced stack')
 return checked(plan['result'],stack[0])
def read_request():
 raw=sys.stdin.buffer.read(32769)
 if len(raw)>32768:raise ValueError('payload budget')
 return json.loads(raw)
if __name__=='__main__':
 try:print(json.dumps(evaluate(read_request())))
 except (ValueError,TypeError,KeyError,IndexError) as e:print('REFUSE: '+str(e),file=sys.stderr);sys.exit(2)
