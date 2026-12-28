"""Real local browser lifecycle and the same APK asset in mobile viewport."""
import os,pathlib,subprocess,sys,tempfile,json,zipfile,time,urllib.request,hashlib
from playwright.sync_api import sync_playwright
P=pathlib.Path;HERE=P(__file__).resolve().parent
root=P(os.environ['APPHOUSE_PROOF_DIR']).resolve();root.mkdir(exist_ok=True)
browser_bin=os.environ.get('APPHOUSE_BROWSER') or '/usr/bin/chromium'
def start(home,log=None):
 cmd=[sys.executable,'-B',str(HERE/'apphouse.py'),'--home',str(home),'--no-browser']
 if log:cmd+=['--toolshed-log',str(log)]
 p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 line=p.stdout.readline();assert line.startswith('APPHOUSE_URL='),p.stderr.read()
 return p,line.strip().split('=',1)[1]
def stop(p):
 p.terminate();p.wait(timeout=20)
def book_state(pg):
 return pg.evaluate("""()=>{const b=localStorage.getItem('windowseed-001.active-book.v1');if(!b)return null;const j=JSON.parse(b);return {book:b,garden:localStorage.getItem('windowseed-002.garden.'+j.id)}}""")
def card(page,name):return page.locator('article.card').filter(has=page.get_by_role('heading',name=name,exact=True))
def details(page,name,primary='Install / rebuild'):card(page,name).get_by_role('button',name=primary,exact=True).click();page.locator('#details').wait_for(state='visible')
def prepare(page,release,rebuild=False):
 page.locator('#details select').select_option(release)
 page.get_by_role('button',name='Rebuild from source' if rebuild else 'Prepare checked install',exact=True).click()
 page.get_by_role('button',name='Activate',exact=True).wait_for()
def close(page):page.get_by_role('button',name='Close',exact=True).click()
def main():
 proof={};external=[]
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=browser_bin,headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  c=b.new_context(viewport={'width':1280,'height':900},accept_downloads=True)
  c.route('**/*',lambda r:r.abort() if r.request.url.startswith(('https://','http://')) and not r.request.url.startswith('http://127.0.0.1:') else r.continue_())
  c.on('request',lambda r:external.append(r.url) if r.url.startswith(('https://','http://')) and not r.url.startswith('http://127.0.0.1:') else None)
  proc,url=start(root/'desktop-home')
  try:
   page=c.new_page();page.on('dialog',lambda d:d.accept());page.goto(url);page.get_by_text('Local shelf checked.').wait_for()
   assert page.locator('article.card').count()==13
   page.screenshot(path=str(root/'desktop-before.png'))
   details(page,'Windowseed');prepare(page,'002');page.get_by_role('button',name='Activate',exact=True).click();page.locator('#details').get_by_text('Ready · 002',exact=True).wait_for();close(page)
   w=c.new_page();w.goto('http://127.0.0.1:18767/');w.evaluate("""()=>{document.getElementById('title').value='Fictional Apphouse Book';document.getElementById('createForm').requestSubmit();document.querySelector('[data-add="today"]').click();document.getElementById('materialText').value='Fictional shelf memory';document.getElementById('materialForm').requestSubmit();}""");w.wait_for_function("localStorage.getItem('windowseed-001.active-book.v1')");before=book_state(w);assert 'Fictional shelf memory' in before['book']
   details(page,'Windowseed','Manage');prepare(page,'003',True);page.locator('#details').get_by_role('button',name='Activate',exact=True).click();page.locator('#details').get_by_text('Ready · 003',exact=True).wait_for();w.reload();assert book_state(w)==before
   page.get_by_role('button',name='Roll back',exact=True).click();page.locator('#details').get_by_text('Ready · 002',exact=True).wait_for();w.reload();assert book_state(w)==before
   proof['actual_windowseed_update_and_rollback_exact_book']=True
   with w.expect_download() as dl:w.locator('#exportBook').click()
   export=root/'fictional-windowseed-export.json';dl.value.save_as(export)
   page.locator('#details input[type=file]').set_input_files(export);page.get_by_role('button',name='Keep selected export').click();page.get_by_role('button',name='Download copy').wait_for()
   with page.expect_download() as d:page.get_by_role('button',name='Download copy').click()
   copy=root/'saved-recovered.json';d.value.save_as(copy);assert export.read_bytes()==copy.read_bytes();proof['native_export_copy_byte_identical']=True;close(page)
   details(page,'GOATnotes');prepare(page,'main-3d1a0ba');page.get_by_role('button',name='Activate',exact=True).click();page.locator('#details').get_by_text('Ready · main-3d1a0ba',exact=True).wait_for();close(page)
   g=c.new_page();g.goto('http://127.0.0.1:18773/');g.locator('#newNote').click();g.locator('#title').fill('Fictional shelf note');g.locator('#body').fill('A note saved at its own origin.');g.locator('#saveVersion').click();g.reload();assert g.locator('#title').input_value()=='Fictional shelf note'
   proof['native_goatnote_work_preserved']=True
   card(page,'Windowseed').get_by_role('button',name='Favorite Windowseed').click();page.screenshot(path=str(root/'desktop-ready.png'))
   with page.expect_download() as dl:page.get_by_role('button',name='Save shelf layout').click()
   layout=root/'layout.json';dl.value.save_as(layout);assert json.loads(layout.read_text())=={'schema':'static.apphouse.layout/v1','favorites':['windowseed']}
   proof['layout_contains_favorites_only']=True
  finally:stop(proc)
  proc,url=start(root/'desktop-home')
  try:
   page.goto(url);page.get_by_text('Local shelf checked.').wait_for();assert 'Ready · 002' in card(page,'Windowseed').inner_text();w.reload();assert book_state(w)==before;g.reload();assert g.locator('#title').input_value()=='Fictional shelf note';proof['cold_companion_restart_retains_both_apps_and_work']=True
  finally:stop(proc)
  c.close()
  # Exact APK payload checked in a phone-sized offline browser; not Android OS installation.
  apk=P(os.environ['APPHOUSE_APK']);withzip=zipfile.ZipFile(apk)
  asset=next(n for n in withzip.namelist() if n.endswith('/index.html'));blob=withzip.read(asset);assert blob==(HERE/'index.html').read_bytes();withzip.close()
  mobilefile=root/'mobile-asset.html';mobilefile.write_bytes(blob)
  m=b.new_context(viewport={'width':390,'height':844},is_mobile=True,device_scale_factor=2,has_touch=True,user_agent='Mozilla/5.0 (Linux; Android 15) AppleWebKit/537.36 Chrome/130 Mobile Safari/537.36',offline=True)
  mp=m.new_page();mp.on('dialog',lambda d:d.accept());mp.goto(mobilefile.as_uri());mp.get_by_text('Pocket catalog · offline',exact=False).wait_for();assert mp.locator('article.card').count()==13
  mp.locator('#layoutFile').set_input_files(layout);mp.get_by_role('button',name='Favorites',exact=True).click();assert mp.locator('article.card').count()==1 and 'Windowseed' in mp.locator('article.card').inner_text()
  mp.get_by_role('button',name='All',exact=True).click();mp.screenshot(path=str(root/'mobile.png'));assert mp.evaluate('document.documentElement.scrollWidth===innerWidth')
  assert card(mp,'Haunted Toaster').get_by_text('Desktop only').count()==1;proof['android_asset_same_catalog_layout_import_and_responsive']=True
  m.close();b.close()
 proof['unexpected_external_requests']=len(external);assert not external
 (root/'browser-proof.json').write_text(json.dumps(proof,indent=2));print(proof)
if __name__=='__main__':main()
