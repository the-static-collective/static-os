"""Local, receipt-bearing source crossings. Crossing 001: portable JavaScript to Rust."""
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile
import uuid

import ark_shards as shards
import ark_workshop as shop

PROFILE = "living-ark.portable-javascript-001"
MAX_SOURCE = 1024 * 1024


class CrossingError(ValueError):
    pass


@dataclass(frozen=True)
class Token:
    value: str
    line: int
    column: int


def _error(token, message):
    raise CrossingError(f"{message} at line {token.line}, column {token.column}.")


def _string(raw, token):
    quote = raw[0]
    out = []
    i = 1
    escapes = {'n': '\n', 'r': '\r', 't': '\t', 'b': '\b', 'f': '\f', 'v': '\v', '0': '\0'}
    while i < len(raw) - 1:
        c = raw[i]
        if c != '\\':
            out.append(c); i += 1; continue
        i += 1
        if i >= len(raw) - 1: _error(token, 'Unfinished string escape')
        c = raw[i]
        if c in escapes: out.append(escapes[c]); i += 1
        elif c in ('\\', "'", '"'): out.append(c); i += 1
        elif c == 'x' and i + 2 < len(raw) - 1:
            try: out.append(chr(int(raw[i+1:i+3], 16)))
            except ValueError: _error(token, 'Invalid hexadecimal string escape')
            i += 3
        elif c == 'u' and i + 4 < len(raw) - 1:
            try: out.append(chr(int(raw[i+1:i+5], 16)))
            except ValueError: _error(token, 'Invalid Unicode string escape')
            i += 5
        elif c in ('\n', '\r'):
            if c == '\r' and i + 1 < len(raw) and raw[i+1] == '\n': i += 1
            i += 1
        else:
            # JavaScript's legacy behavior retains the escaped character.
            out.append(c); i += 1
    value=''.join(out)
    if any(0xD800<=ord(c)<=0xDFFF for c in value):_error(token,'Surrogate string escapes are not part of portable JavaScript 001')
    return value


def tokenize(source):
    tokens = []
    i = 0; line = 1; column = 1
    multi = ('===','!==','**','<=','>=','==','!=','&&','||','+=','-=','*=','/=','++','--','=>')
    while i < len(source):
        c = source[i]
        if c in ' \t\f\v': i += 1; column += 1; continue
        if c in '\r\n':
            if c == '\r' and i + 1 < len(source) and source[i+1] == '\n': i += 1
            i += 1; line += 1; column = 1; continue
        if source.startswith('//', i):
            end = source.find('\n', i + 2)
            if end < 0: break
            i = end; continue
        if source.startswith('/*', i):
            start = Token('/*', line, column); end = source.find('*/', i + 2)
            if end < 0: _error(start, 'Unclosed block comment')
            text = source[i:end+2]
            count = text.count('\n')
            if count: line += count; column = len(text.rsplit('\n',1)[1]) + 1
            else: column += len(text)
            i = end + 2; continue
        start = Token('', line, column)
        if c in ('"', "'"):
            quote = c; j = i + 1; escaped = False
            while j < len(source):
                q = source[j]
                if q in '\r\n' and not escaped: _error(start, 'Unclosed string')
                if q == quote and not escaped: break
                if q == '\\' and not escaped: escaped = True
                else: escaped = False
                j += 1
            if j >= len(source): _error(start, 'Unclosed string')
            raw = source[i:j+1]; tokens.append(Token(raw, line, column)); i = j + 1; column += len(raw); continue
        if c.isdigit() or (c == '.' and i + 1 < len(source) and source[i+1].isdigit()):
            match = re.match(r'(?:0[xX][0-9a-fA-F]+|0[bB][01]+|0[oO][0-7]+|(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)', source[i:])
            if not match: _error(start, 'Invalid number')
            value = match.group(0); tokens.append(Token(value,line,column)); i += len(value); column += len(value); continue
        if c.isalpha() or c in '_$':
            match = re.match(r'[A-Za-z_$][A-Za-z0-9_$]*',source[i:]); value=match.group(0)
            tokens.append(Token(value,line,column));i+=len(value);column+=len(value);continue
        operator = next((op for op in multi if source.startswith(op,i)),None)
        if operator:
            tokens.append(Token(operator,line,column));i+=len(operator);column+=len(operator);continue
        if c in '{}();,.+-*/%<>=!':
            tokens.append(Token(c,line,column));i+=1;column+=1;continue
        _error(start, f'Unsupported character {c!r}')
    tokens.append(Token('<eof>',line,column))
    return tokens


class Parser:
    precedence = {'||':1,'&&':2,'===':3,'!==':3,'==':3,'!=':3,'<':4,'<=':4,'>':4,'>=':4,'+':5,'-':5,'*':6,'/':6,'%':6,'**':7}
    def __init__(self, source): self.tokens=tokenize(source);self.i=0;self.last=self.tokens[0]
    def peek(self, offset=0): return self.tokens[min(self.i+offset,len(self.tokens)-1)]
    def accept(self,value):
        if self.peek().value==value:self.last=self.peek();self.i+=1;return self.last
        return None
    def expect(self,value):
        token=self.accept(value)
        if not token:_error(self.peek(),f'Expected {value!r}, found {self.peek().value!r}')
        return token
    def identifier(self):
        token=self.peek()
        if not re.fullmatch(r'[A-Za-z_$][A-Za-z0-9_$]*',token.value) or token.value in {'true','false','null','undefined'}:_error(token,'Expected an identifier')
        self.i+=1;self.last=token;return token
    def finish(self,line):
        if self.accept(';'):return
        if self.peek().value in ('}','<eof>') or self.peek().line>line:return
        _error(self.peek(),'Expected a semicolon or line break')
    def program(self):
        items=[]
        while self.peek().value!='<eof>':items.append(self.statement(top=True))
        return {'kind':'program','items':items}
    def block(self):
        token=self.expect('{');items=[]
        while self.peek().value!='}':
            if self.peek().value=='<eof>':_error(token,'Unclosed block')
            items.append(self.statement())
        self.expect('}');return {'kind':'block','items':items,'token':token}
    def statement(self,top=False):
        token=self.peek();value=token.value
        if value==';':self.i+=1;self.last=token;return {'kind':'empty','token':token}
        if value=='{':return self.block()
        if value in ('const','let'):
            self.i+=1;self.last=token;name=self.identifier();self.expect('=');expr=self.expression();self.finish(self.last.line)
            return {'kind':'var','mode':value,'name':name.value,'expr':expr,'token':token}
        if value=='var':_error(token,'The first crossing uses const or let, not function-scoped var')
        if value=='function':
            if not top:_error(token,'Nested functions are not part of portable JavaScript 001')
            self.i+=1;self.last=token;name=self.identifier();self.expect('(');params=[]
            if self.peek().value!=')':
                while True:
                    params.append(self.identifier().value)
                    if not self.accept(','):break
            self.expect(')');body=self.block()
            return {'kind':'function','name':name.value,'params':params,'body':body,'token':token}
        if value=='return':
            if top:_error(token,'Return is only valid inside a function')
            self.i+=1;self.last=token
            if self.peek().value==';':self.i+=1;self.last=self.tokens[self.i-1];expr={'kind':'literal','literal_type':'undefined','value':None,'token':token}
            elif self.peek().value in ('}','<eof>') or self.peek().line>token.line:expr={'kind':'literal','literal_type':'undefined','value':None,'token':token}
            else:expr=self.expression();self.finish(self.last.line)
            return {'kind':'return','expr':expr,'token':token}
        if value=='if':
            self.i+=1;self.expect('(');cond=self.expression();self.expect(')');yes=self.statement();no=None
            if self.accept('else'):no=self.statement()
            return {'kind':'if','cond':cond,'yes':yes,'no':no,'token':token}
        if value=='while':
            self.i+=1;self.expect('(');cond=self.expression();self.expect(')');body=self.statement()
            return {'kind':'while','cond':cond,'body':body,'token':token}
        if re.fullmatch(r'[A-Za-z_$][A-Za-z0-9_$]*',value) and self.peek(1).value=='=':
            name=self.identifier();self.expect('=');expr=self.expression();self.finish(self.last.line)
            return {'kind':'assign','name':name.value,'expr':expr,'token':token}
        expr=self.expression();self.finish(self.last.line);return {'kind':'expr','expr':expr,'token':token}
    def expression(self,minimum=0):
        token=self.peek()
        if token.value in ('!','-','+'):
            self.i+=1;self.last=token;left={'kind':'unary','op':token.value,'expr':self.expression(8),'token':token}
        else:left=self.primary()
        while True:
            op=self.peek();prec=self.precedence.get(op.value,0)
            if prec<minimum or not prec:break
            self.i+=1;self.last=op;right=self.expression(prec if op.value=='**' else prec+1)
            left={'kind':'binary','op':op.value,'left':left,'right':right,'token':op}
        return left
    def primary(self):
        token=self.peek();value=token.value
        if value=='(':
            self.i+=1;self.last=token;node=self.expression();self.expect(')')
        elif value[0:1] in ('"',"'"):
            self.i+=1;self.last=token;node={'kind':'literal','literal_type':'string','value':_string(value,token),'token':token}
        elif re.fullmatch(r'(?:0[xX][0-9a-fA-F]+|0[bB][01]+|0[oO][0-7]+|(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)',value):
            self.i+=1;self.last=token
            if value.lower().startswith(('0x','0b','0o')):number=float(int(value,0))
            else:number=float(value)
            if not math.isfinite(number):_error(token,'Non-finite numeric literals are not part of portable JavaScript 001')
            node={'kind':'literal','literal_type':'number','value':number,'token':token}
        elif value in ('true','false','null','undefined'):
            self.i+=1;self.last=token;mapping={'true':('boolean',True),'false':('boolean',False),'null':('null',None),'undefined':('undefined',None)};literal_type,literal=mapping[value];node={'kind':'literal','literal_type':literal_type,'value':literal,'token':token}
        elif re.fullmatch(r'[A-Za-z_$][A-Za-z0-9_$]*',value):
            self.i+=1;self.last=token;node={'kind':'name','name':value,'token':token}
        else:_error(token,f'Expected an expression, found {value!r}')
        while True:
            if self.accept('.'):
                prop=self.identifier();node={'kind':'member','object':node,'property':prop.value,'token':prop}
            elif self.accept('('):
                args=[]
                if self.peek().value!=')':
                    while True:
                        args.append(self.expression())
                        if not self.accept(','):break
                end=self.expect(')');node={'kind':'call','callee':node,'args':args,'token':end}
            else:break
        return node


def validate(program):
    functions={x['name'] for x in program['items'] if x['kind']=='function'}
    if len(functions)!=sum(x['kind']=='function' for x in program['items']):raise CrossingError('Function names must be unique.')
    def expression(node,scope,role=None):
        kind=node['kind']
        if kind=='name':
            name=node['name']
            if name in functions:
                if role!='callee':_error(node['token'],'Portable crossing 001 does not use functions as values')
            elif name in ('Number','String'):
                if role!='callee':_error(node['token'],f'{name} is only supported as a conversion call')
            elif name in ('Math','console'):
                if role!='member-object':_error(node['token'],f'{name} is only supported through its documented methods')
            elif name not in scope:_error(node['token'],f"Unknown name {name!r}")
        elif kind in ('unary',):expression(node['expr'],scope)
        elif kind=='binary':
            if node['op'] in ('==','!='):_error(node['token'],'Use strict equality === or !== in portable JavaScript 001')
            expression(node['left'],scope);expression(node['right'],scope)
        elif kind=='member':
            if role!='callee':_error(node['token'],'Methods are callable here but are not portable values')
            expression(node['object'],scope,'member-object')
            if node['object'].get('kind')!='name' or (node['object']['name'],node['property']) not in {
                ('console','log'),('Math','abs'),('Math','floor'),('Math','ceil'),('Math','round'),('Math','max'),('Math','min'),('Math','pow')
            }:_error(node['token'],'Only console.log and the documented Math bridge are supported')
        elif kind=='call':
            expression(node['callee'],scope,'callee')
            callee=node['callee']
            if callee['kind']=='name' and callee['name'] not in functions|{'Number','String'}:_error(callee['token'],'Only local functions, Number, String, console.log, and documented Math calls are supported')
            for arg in node['args']:expression(arg,scope)
    def statement(node,scope,in_function):
        kind=node['kind']
        if kind=='var':
            expression(node['expr'],scope)
            if node['name'] in scope:_error(node['token'],f"Duplicate local name {node['name']!r}")
            scope[node['name']]=node['mode']
        elif kind=='assign':
            if node['name'] not in scope:_error(node['token'],f"Assignment to unknown name {node['name']!r}")
            if scope[node['name']]=='const':_error(node['token'],f"Cannot assign to const name {node['name']!r}")
            expression(node['expr'],scope)
        elif kind in ('expr','return'):
            if kind=='return' and not in_function:_error(node['token'],'Return is only valid inside a function')
            expression(node['expr'],scope)
        elif kind=='block':
            child=dict(scope)
            for item in node['items']:statement(item,child,in_function)
        elif kind=='if':
            expression(node['cond'],scope);statement(node['yes'],dict(scope),in_function)
            if node['no']:statement(node['no'],dict(scope),in_function)
        elif kind=='while':expression(node['cond'],scope);statement(node['body'],dict(scope),in_function)
        elif kind=='function':
            if not in_function:
                if len(set(node['params']))!=len(node['params']):_error(node['token'],'Function parameters must be unique')
                # No implicit closure conversion: the first crossing keeps functions self-contained.
                local={name:'let' for name in node['params']}
                for item in node['body']['items']:statement(item,local,True)
    # Validate function bodies against top-level lexical names, then validate top-level execution in order.
    for item in program['items']:
        if item['kind']=='function':statement(item,{},False)
    top={}
    for item in program['items']:
        if item['kind']!='function':statement(item,top,False)


def _rust_name(name,prefix='v'):
    safe=re.sub(r'[^A-Za-z0-9_]','_',name)
    return prefix+'_'+safe


RUNTIME = r'''// Generated by Living Ark Crossforge. Dependency-free Rust.
#[derive(Clone, Debug)]
enum JsValue { Number(f64), Bool(bool), String(String), Null, Undefined }

fn js_string(v: &JsValue) -> String {
    match v {
        JsValue::Number(n) => if n.is_nan() { "NaN".into() } else if n.is_infinite() { if n.is_sign_negative(){"-Infinity".into()}else{"Infinity".into()} } else if *n == 0.0 { if n.is_sign_negative(){"-0".into()}else{"0".into()} } else if n.fract() == 0.0 { format!("{:.0}", n) } else { format!("{}", n) },
        JsValue::Bool(b) => b.to_string(), JsValue::String(s) => s.clone(),
        JsValue::Null => "null".into(), JsValue::Undefined => "undefined".into()
    }
}
fn js_number(v: &JsValue) -> f64 { match v { JsValue::Number(n)=>*n, JsValue::Bool(true)=>1.0, JsValue::Bool(false)|JsValue::Null=>0.0, JsValue::String(s)=>if s.trim().is_empty(){0.0}else{s.trim().parse().unwrap_or(f64::NAN)}, JsValue::Undefined=>f64::NAN } }
fn js_truthy(v: &JsValue) -> bool { match v { JsValue::Bool(b)=>*b, JsValue::Number(n)=>*n!=0.0&&!n.is_nan(), JsValue::String(s)=>!s.is_empty(), JsValue::Null|JsValue::Undefined=>false } }
fn js_add(a:&JsValue,b:&JsValue)->JsValue { if matches!(a,JsValue::String(_))||matches!(b,JsValue::String(_)){JsValue::String(js_string(a)+&js_string(b))}else{JsValue::Number(js_number(a)+js_number(b))} }
fn js_numeric(op:&str,a:&JsValue,b:&JsValue)->JsValue { let (x,y)=(js_number(a),js_number(b)); JsValue::Number(match op{"-"=>x-y,"*"=>x*y,"/"=>x/y,"%"=>x%y,"**"=>x.powf(y),_=>f64::NAN}) }
fn js_strict_eq(a:&JsValue,b:&JsValue)->bool { match(a,b){(JsValue::Number(x),JsValue::Number(y))=>x==y,(JsValue::Bool(x),JsValue::Bool(y))=>x==y,(JsValue::String(x),JsValue::String(y))=>x==y,(JsValue::Null,JsValue::Null)|(JsValue::Undefined,JsValue::Undefined)=>true,_=>false} }
fn js_loose_eq(a:&JsValue,b:&JsValue)->bool { if js_strict_eq(a,b){true}else if (matches!(a,JsValue::Null)&&matches!(b,JsValue::Undefined))||(matches!(a,JsValue::Undefined)&&matches!(b,JsValue::Null)){true}else{let(x,y)=(js_number(a),js_number(b));!x.is_nan()&&!y.is_nan()&&x==y} }
fn js_compare(op:&str,a:&JsValue,b:&JsValue)->bool { match(a,b){(JsValue::String(x),JsValue::String(y))=>match op{"<"=>x<y,"<="=>x<=y,">"=>x>y,">="=>x>=y,_=>false},_=>{let(x,y)=(js_number(a),js_number(b));match op{"<"=>x<y,"<="=>x<=y,">"=>x>y,">="=>x>=y,_=>false}}} }
fn js_console_log(args:Vec<JsValue>)->JsValue { println!("{}",args.iter().map(js_string).collect::<Vec<_>>().join(" "));JsValue::Undefined }
fn js_math(name:&str,args:Vec<JsValue>)->JsValue { let n=|i:usize|args.get(i).map(js_number).unwrap_or(f64::NAN); JsValue::Number(match name{"abs"=>n(0).abs(),"floor"=>n(0).floor(),"ceil"=>n(0).ceil(),"round"=>(n(0)+0.5).floor(),"max"=>args.iter().map(js_number).fold(f64::NEG_INFINITY,f64::max),"min"=>args.iter().map(js_number).fold(f64::INFINITY,f64::min),"pow"=>n(0).powf(n(1)),_=>f64::NAN}) }
'''


class Rust:
    def __init__(self, program):self.program=program;self.lines=[]
    def emit(self,line='',indent=0):self.lines.append('    '*indent+line)
    def expr(self,node):
        kind=node['kind']
        if kind=='literal':
            value=node['value']
            literal_type=node['literal_type']
            if literal_type=='undefined':return 'JsValue::Undefined'
            if literal_type=='null':return 'JsValue::Null'
            if literal_type=='boolean':return f'JsValue::Bool({str(value).lower()})'
            if literal_type=='number':
                if value.is_integer():literal=f'{int(value)}.0'
                else:literal=repr(value)
                return f'JsValue::Number({literal})'
            encoded=json.dumps(value,ensure_ascii=False)
            encoded=re.sub(r'\\u([0-9a-fA-F]{4})',lambda m:'\\u{'+format(int(m.group(1),16),'x')+'}',encoded)
            return 'JsValue::String('+encoded+'.to_string())'
        if kind=='name':
            if node['name']=='undefined':return 'JsValue::Undefined'
            return _rust_name(node['name'],'f') if any(x['kind']=='function' and x['name']==node['name'] for x in self.program['items']) else _rust_name(node['name'])+'.clone()'
        if kind=='unary':
            value=self.expr(node['expr'])
            return {'!':f'JsValue::Bool(!js_truthy(&({value})))','-':f'JsValue::Number(-js_number(&({value})))','+':f'JsValue::Number(js_number(&({value})))'}[node['op']]
        if kind=='binary':
            left=self.expr(node['left']);right=self.expr(node['right']);op=node['op']
            if op=='+':return f'js_add(&({left}),&({right}))'
            if op in ('-','*','/','%','**'):return f'js_numeric("{op}",&({left}),&({right}))'
            if op in ('===','!==','==','!='):
                base=('js_strict_eq' if len(op)==3 else 'js_loose_eq')+f'(&({left}),&({right}))'
                if op in ('!==','!='):base='!'+base
                return f'JsValue::Bool({base})'
            if op in ('<','<=','>','>='):return f'JsValue::Bool(js_compare("{op}",&({left}),&({right})))'
            if op=='&&':return f'{{let cf_left={left};if js_truthy(&cf_left){{{right}}}else{{cf_left}}}}'
            if op=='||':return f'{{let cf_left={left};if js_truthy(&cf_left){{cf_left}}else{{{right}}}}}'
        if kind=='call':
            args=','.join(self.expr(x) for x in node['args']);callee=node['callee']
            if callee['kind']=='name':
                if callee['name']=='Number':return f'JsValue::Number(js_number(&({self.expr(node["args"][0]) if node["args"] else "JsValue::Number(0.0)"})))'
                if callee['name']=='String':return f'JsValue::String(js_string(&({self.expr(node["args"][0]) if node["args"] else "JsValue::String(String::new())"})))'
                return f'{_rust_name(callee["name"],"f")}(vec![{args}])'
            owner=callee['object']['name'];prop=callee['property']
            if owner=='console':return f'js_console_log(vec![{args}])'
            return f'js_math("{prop}",vec![{args}])'
        raise CrossingError('Internal crossing error: unsupported expression.')
    def statement(self,node,indent,in_function=True):
        kind=node['kind']
        if kind=='empty':return
        if kind=='var':self.emit(f'let {"mut " if node["mode"]=="let" else ""}{_rust_name(node["name"])} = {self.expr(node["expr"])};',indent)
        elif kind=='assign':self.emit(f'{_rust_name(node["name"])} = {self.expr(node["expr"])};',indent)
        elif kind=='expr':self.emit(f'let _ = {self.expr(node["expr"])};',indent)
        elif kind=='return':self.emit(f'return {self.expr(node["expr"])};',indent)
        elif kind=='block':
            self.emit('{',indent)
            for item in node['items']:self.statement(item,indent+1,in_function)
            self.emit('}',indent)
        elif kind=='if':
            self.emit(f'if js_truthy(&({self.expr(node["cond"])})) {{',indent);self.statement_body(node['yes'],indent+1,in_function);self.emit('}',indent)
            if node['no']:
                self.lines[-1]+=' else {';self.statement_body(node['no'],indent+1,in_function);self.emit('}',indent)
        elif kind=='while':
            self.emit(f'while js_truthy(&({self.expr(node["cond"])})) {{',indent);self.statement_body(node['body'],indent+1,in_function);self.emit('}',indent)
    def statement_body(self,node,indent,in_function):
        if node['kind']=='block':
            for item in node['items']:self.statement(item,indent,in_function)
        else:self.statement(node,indent,in_function)
    def render(self):
        self.lines=RUNTIME.rstrip().splitlines();self.emit()
        for fn in (x for x in self.program['items'] if x['kind']=='function'):
            self.emit(f'fn {_rust_name(fn["name"],"f")}(cf_args: Vec<JsValue>) -> JsValue {{')
            for index,param in enumerate(fn['params']):self.emit(f'let mut {_rust_name(param)} = cf_args.get({index}).cloned().unwrap_or(JsValue::Undefined);',1)
            for item in fn['body']['items']:self.statement(item,1,True)
            self.emit('JsValue::Undefined',1);self.emit('}');self.emit()
        self.emit('fn main() {')
        for item in self.program['items']:
            if item['kind']!='function':self.statement(item,1,False)
        self.emit('}')
        return '\n'.join(self.lines)+'\n'


def translate(source):
    program=Parser(source).program();validate(program);return Rust(program).render()


def _version(command):
    try:return sp.check_output(command,stderr=sp.STDOUT,text=True,timeout=10).strip()
    except (OSError,sp.SubprocessError):return None


def _run(command,cwd,timeout=20,env=None):
    try:
        result=sp.run(command,cwd=cwd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout,env=env)
        return {'status':'passed' if result.returncode==0 else 'failed','exit_code':result.returncode,'stdout_sha256':hashlib.sha256(result.stdout.replace('\r\n','\n').encode()).hexdigest(),'stderr_sha256':hashlib.sha256(result.stderr.replace('\r\n','\n').encode()).hexdigest(),'stdout':result.stdout.replace('\r\n','\n')}
    except sp.TimeoutExpired:return {'status':'timeout','exit_code':None}


def cross_js_to_rust(root, source_path, prove=False):
    root=Path(root).resolve();source_path=Path(source_path)
    if source_path.is_symlink() or not source_path.is_file():raise CrossingError('Choose a regular JavaScript source file.')
    if source_path.suffix.lower() not in ('.js','.mjs'):raise CrossingError('Crossing 001 accepts .js or .mjs files.')
    if source_path.stat().st_size>MAX_SOURCE:raise CrossingError('JavaScript source exceeds the 1 MiB crossing limit.')
    raw=source_path.read_bytes()
    try:source=raw.decode('utf-8')
    except UnicodeDecodeError as e:raise CrossingError('JavaScript source must be UTF-8.') from e
    rust=translate(source)
    base=root/'workshop'/'crossforge';base.mkdir(parents=True,exist_ok=True)
    target=base/('js-to-rust-'+uuid.uuid4().hex[:8])
    node=shutil.which('node');cargo=shutil.which('cargo');rustc=shutil.which('rustc')
    receipt={'schema':'living-ark.crossforge.v1','crossing':'javascript-to-rust-001','profile':PROFILE,'source_language':'javascript','target_language':'rust','source_name':source_path.name,'source_sha256':hashlib.sha256(raw).hexdigest(),'created_utc':shards.now(),'execution':'not run','compile':'not run','behavior':'not compared','tools':{'node':_version([node,'--version']) if node else None,'cargo':_version([cargo,'--version']) if cargo else None,'rustc':_version([rustc,'--version']) if rustc else None}}
    with tempfile.TemporaryDirectory(dir=base) as temp:
        stage=Path(temp)/'project';(stage/'src').mkdir(parents=True)
        (stage/'source.js').write_bytes(raw)
        (stage/'Cargo.toml').write_text('[package]\nname = "living_ark_crossing"\nversion = "0.1.0"\nedition = "2021"\npublish = false\n\n[dependencies]\n',encoding='utf-8')
        (stage/'src'/'main.rs').write_text(rust,encoding='utf-8')
        if prove:
            if not cargo or not node:
                receipt['compile']='tool missing' if not cargo else 'not run'
                receipt['behavior']='not compared: install Rust/Cargo and Node.js' if not cargo or not node else 'not compared'
            else:
                env={**os.environ,'CARGO_NET_OFFLINE':'true','CARGO_TARGET_DIR':str(stage/'target')}
                built=_run([cargo,'build','--release','--offline'],stage,120,env);receipt['compile']=built['status'];receipt['compile_exit_code']=built.get('exit_code');receipt['compile_stderr_sha256']=built.get('stderr_sha256')
                if built['status']=='passed':
                    binary=stage/'target'/'release'/('living_ark_crossing.exe' if os.name=='nt' else 'living_ark_crossing')
                    original=_run([node,str(stage/'source.js')],stage,20);translated=_run([str(binary)],stage,20)
                    receipt['execution']='local proof run';receipt['source_run']={k:v for k,v in original.items() if k!='stdout'};receipt['rust_run']={k:v for k,v in translated.items() if k!='stdout'}
                    if original['status']=='passed' and translated['status']=='passed':receipt['behavior']='matched stdout' if original.get('stdout')==translated.get('stdout') else 'stdout mismatch'
                    else:receipt['behavior']='run failed or timed out'
        receipt['files']=shop.files(stage)
        (stage/'crossforge-receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True),encoding='utf-8')
        stage.rename(target)
    shards.atomic(target.with_name(target.name+'.receipt.json'),receipt)
    return target,receipt
