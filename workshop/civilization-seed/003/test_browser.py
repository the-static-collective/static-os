"""Independent browser replay on mobile viewport and cross-embodiment comparison."""
import json, pathlib, subprocess, tempfile, sys
from playwright.sync_api import sync_playwright
import village as V
R=V.R
def case(n,cap,rows,mode='practice'):
    return {'schema':'village.field/v1','mode':mode,'item':'ordinary matching objects','need':n,'capacity':cap,'checked_load':True,'lots':[{'id':str(i),'quantity':q,'identity':a,'permission':b,'condition':c} for i,(q,a,b,c) in enumerate(rows)]}
fixtures=[]
for n in [1,7,13,256]:
 for cap in [1,2,3,16]:
    for qty in [0,4,256]:
        fixtures.append(case(n,cap,[(qty,'checked','allowed','usable'),(2,'unknown','allowed','usable'),(5,'checked','denied','usable'),(3,'checked','allowed','failed')]))
script="const V=require('./field-core.js');let s='';process.stdin.on('data',c=>s+=c);process.stdin.on('end',()=>console.log(JSON.stringify(JSON.parse(s).map(V.plan))));"
out=subprocess.run(['node','-e',script],cwd=R,input=json.dumps(fixtures),text=True,capture_output=True,check=True)
assert json.loads(out.stdout)==[V.direct(f) for f in fixtures]
with tempfile.TemporaryDirectory() as d, sync_playwright() as p:
    b=p.chromium.launch(executable_path=__import__("os").environ.get("CHROMIUM_PATH","/usr/bin/chromium"),headless=True,args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},is_mobile=True,device_scale_factor=1,accept_downloads=True,offline=True)
    page=ctx.new_page(); reqs=[];errors=[]
    page.on('request',lambda req:reqs.append(req.url) if req.url.startswith(('http://','https://')) else None)
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((R/'The-Village-That-Builds-Itself.html').as_uri())
    page.get_by_role('button',name='Try a practice run').click()
    assert page.locator('#metrics').inner_text().split()==['7','Planned','2','Still','missing','3','Trips']
    assert page.locator('#field').is_hidden()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.get_by_role('button',name='Use my own items').click()
    page.locator('#item').fill('Paper cards')
    page.locator('#need').fill('7');page.locator('#capacity').fill('3')
    page.locator('.count').fill('8');page.locator('.readiness').select_option('ready')
    page.locator('#calculate').click();assert 'safe' in page.locator('#notice').inner_text()
    page.locator('#load').check();page.locator('#calculate').click()
    assert page.locator('#metrics').inner_text().split()==['7','Planned','0','Still','missing','3','Trips']
    with page.expect_download() as dl:page.locator('#savePlan').click()
    x=pathlib.Path(d)/'field.json';dl.value.save_as(x);f=json.loads(x.read_text())
    assert V.direct(f)['batches']==[3,3,1]
    page.locator('#actual').fill('7');page.locator('#helpful').select_option('helped')
    with page.expect_download() as dl:page.locator('#saveWitness').click()
    x=pathlib.Path(d)/'synthetic-witness.json';dl.value.save_as(x);w=json.loads(x.read_text())
    assert w['report']['status']=='SELF_REPORTED' and not w['report']['independent_confirmation']
    page.locator('#capacity').fill('2');assert page.locator('#result').is_hidden() and page.locator('#field').is_hidden()
    page.reload();assert page.locator('#item').input_value()=='Identical sealed jugs (fictional)' and page.locator('#field').is_hidden()
    assert not reqs and not errors,(reqs,errors)
    b.close()
r={'cross_embodiment_fixtures':len(fixtures),'viewport':[390,844],'browser':'Chromium','network_requests':0,'practice_no_witness':True,'unchecked_load_refused':True,'field_export_checked':True,'synthetic_self_report_only':True,'editing_invalidates_plan':True,'reload_starts_blank_personal_data':True,'actual_human_use':False}
(R/'proof'/'browser-receipt.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))
