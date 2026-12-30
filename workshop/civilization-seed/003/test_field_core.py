"""Run browser JavaScript contract against native Python field planner without browser dependencies."""
import json, pathlib, subprocess, sys
import village as V
R=V.R
rows=[]
for n in [1,7,13,256]:
 for cap in [1,2,3,16]:
    for qty in [0,4,256]:
        rows.append({'schema':'village.field/v1','mode':'practice','item':'ordinary matching objects','need':n,'capacity':cap,'checked_load':True,'lots':[{'id':str(i),'quantity':q,'identity':a,'permission':b,'condition':c} for i,(q,a,b,c) in enumerate([(qty,'checked','allowed','usable'),(2,'unknown','allowed','usable'),(5,'checked','denied','usable'),(3,'checked','allowed','failed')])]})
script="""const V=require('./field-core.js'),assert=require('node:assert/strict');let s='';process.stdin.on('data',c=>s+=c);process.stdin.on('end',()=>{const rows=JSON.parse(s),f=rows[0],p=V.plan(f);assert.throws(()=>V.plan({...f,checked_load:false}));assert.throws(()=>V.plan({...f,lots:[f.lots[0],f.lots[0]]}));assert.throws(()=>V.witness(f,p,0,'not tried'));const real={...f,mode:'personal'},q=V.plan(real);assert.throws(()=>V.witness(real,q,q.planned+1,'helped'));assert.throws(()=>V.witness(real,{...q,planned:99},0,'not tried'));const w=V.witness(real,q,0,'not tried');assert.equal(w.report.independent_confirmation,false);assert.equal(w.report.status,'NOT_TRIED');console.log(JSON.stringify(rows.map(V.plan)));});"""
out=subprocess.run(['node','-e',script],cwd=R,input=json.dumps(rows),text=True,capture_output=True,check=True)
assert json.loads(out.stdout)==[V.direct(f) for f in rows]
html=(R/'The-Village-That-Builds-Itself.html').read_text()
assert (R/'field-core.js').read_text() in html
# Source parser: no remote assets, forms, or scripts and embedded script syntax checked.
from html.parser import HTMLParser
class Check(HTMLParser):
 def handle_starttag(self,tag,attrs):
    assert not any(k in ('src','href','action') and v and v.startswith(('http:', 'https:','//')) for k,v in attrs),(tag,attrs)
Check().feed(html)
import re
for block in re.findall(r'<script>(.*?)</script>',html,re.S):
    subprocess.run(['node','--check','-'],input=block,text=True,check=True,capture_output=True)
r={'cross_embodiment_fixtures':len(rows),'js_negative_controls':5,'js_source_syntax':True,'no_remote_asset_references':True,'browser_ui':'HOLD: Chromium executable absent in current environment','actual_human_use':False}
(R/'proof'/'field-core-receipt.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))
