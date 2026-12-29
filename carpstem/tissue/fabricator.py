"""Standalone native source generator. No imported code, shell, or eval."""
import json,sys
CAP=1_000_000
def emit(p):
 if not isinstance(p,dict) or set(p)!={'schema','inputs','tokens','result'} or p['schema']!='carpstem.plan/v1':raise ValueError('plan schema')
 ins,tokens=p['inputs'],p['tokens']
 if not isinstance(ins,list) or not 1<=len(ins)<=8 or any(t not in ('int','bool') for t in ins) or not isinstance(tokens,list) or not 1<=len(tokens)<=64:raise ValueError('budget/types')
 # Fixed templates from the bounded CARP SEED family, never supplied by the request.
 ops={'add':('int','int','{a}+{b}'),'sub':('int','int','{a}-{b}'),'mul':('int','int','{a}*{b}'),'min':('int','int','{a}<{b}?{a}:{b}'),'max':('int','int','{a}>{b}?{a}:{b}'),'eq':('int','bool','{a}=={b}'),'lt':('int','bool','{a}<{b}'),'and':('bool','bool','{a}&&{b}'),'or':('bool','bool','{a}||{b}')}
 lines=['#include <stdio.h>','#include <stdlib.h>','#include <errno.h>',
 'static int rd(const char*s,long long*v){char*e;const char*q=s;if(*q==\'-\'||*q==\'+\')q++;if(!*q)return 0;for(;*q;q++)if(*q<\'0\'||*q>\'9\')return 0;errno=0;*v=strtoll(s,&e,10);return !errno&&!*e&&*v>=-1000000LL&&*v<=1000000LL;}',
 'int main(int argc,char**argv){',f'if(argc!={len(ins)+1})return 2;']
 for i,t in enumerate(ins):
  lines.append(f'long long arg{i};if(!rd(argv[{i+1}],&arg{i}))return 2;')
  if t=='bool':lines.append(f'if(arg{i}!=0&&arg{i}!=1)return 2;')
 stack=[]
 for i,tok in enumerate(tokens):
  name=f'v{i}'
  if isinstance(tok,dict):
   if len(tok)!=1:raise ValueError('literal')
   t,v=next(iter(tok.items()))
   if not ((t=='int' and type(v) is int and abs(v)<=CAP) or (t=='bool' and type(v) is bool)):raise ValueError('literal type')
   lines.append(f'long long {name}={int(v)}LL;')
  elif isinstance(tok,str) and tok in [f'arg{k}' for k in range(len(ins))]:
   t=ins[int(tok[3:])];lines.append(f'long long {name}={tok};')
  else:
   if not isinstance(tok,str) or tok not in ops or len(stack)<2:raise ValueError('unknown operation/stack')
   b,bt=stack.pop();a,at=stack.pop();operand,t,expr=ops[tok]
   if at!=operand or bt!=operand:raise ValueError('operand types')
   lines.append(f'long long {name}=({expr.format(a=a,b=b)});')
   if t=='int':lines.append(f'if({name}<-1000000LL||{name}>1000000LL)return 2;')
  stack.append((name,t))
 if len(stack)!=1 or stack[0][1]!=p['result']:raise ValueError('result type/stack')
 name,t=stack[0];lines.append(f'puts({name}?"true":"false");' if t=='bool' else f'printf("%lld\\n",{name});')
 return '\n'.join(lines+['return ferror(stdout)?3:0;}',''])
def read_request():
 raw=sys.stdin.buffer.read(32769)
 if len(raw)>32768:raise ValueError('payload budget')
 return json.loads(raw)
if __name__=='__main__':
 try:sys.stdout.write(emit(read_request()))
 except (ValueError,TypeError,KeyError,IndexError) as e:print('REFUSE: '+str(e),file=sys.stderr);sys.exit(2)
