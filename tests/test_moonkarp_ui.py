"""Check the real planner DOM, then pass its plan through the local builder."""
import html
import json
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile
from test_resurrection import ROOT, r, unpack

SMOKE=r"""
<script>
(() => {
  function expect(condition) { if(!condition) throw Error('planner mismatch') }
  expect($('out').textContent==='1. moon\n2. air');
  const original=$('json').textContent;
  expect(JSON.parse(original).purpose==='mix-tfdn');
  for (const [m,c,recipe] of [[0,0,'t'],[0,1,'tf'],[1,0,'td'],[1,1,'tfd']]) {
    $('ram').selectedIndex=m;
    $('cpu').selectedIndex=c;
    $('auto').click();
    expect($('tag').textContent==='mix-'+recipe);
  }
  $('in').value='Foo.wav|one/foo.mp3|cover.png';
  $('in').dispatchEvent(new Event('input',{bubbles:true}));
  expect($('out').textContent==='foo');
  $('in').value='a'.repeat(2047);
  draw();
  expect($('save').disabled);
  expect(document.documentElement.scrollWidth<=innerWidth);
  document.body.textContent='PASS '+original;
})();
</script>
"""

if __name__=='__main__':
    browser=shutil.which('google-chrome') or shutil.which('chromium')
    source=(ROOT/'resurrection/planner.html').read_text()
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        page=work/'check.html'
        page.write_text(source.replace('</body>',SMOKE+'</body>'))
        for width in (360,1280):
            dom=sp.run([browser,'--headless','--disable-background-networking',
                '--user-data-dir='+tmp+'/browser',f'--window-size={width},900','--dump-dom',page.as_uri()],
                capture_output=True,text=True,timeout=45,check=True).stdout
            match=re.search(r'<body>PASS (\{.*?\})',dom,re.S)
            if not match:
                raise RuntimeError(f'Chrome check failed at {width}')
            plan=json.loads(html.unescape(match.group(1)))
            print('Chrome planner passed at requested width',width)
        r.realize(Path(sys.argv[1]),plan,work/'built')
        assert unpack((work/'built/root.cpio').read_bytes())['profile']==b'mix-tfdn'
