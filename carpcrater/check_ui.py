"""Exercise real DOM clicks against a disposable, instrumented copy in Chrome."""
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

SMOKE = """
<script>
(() => {
  function click(action) {
    const button = document.querySelector('[data-act="'+action+'"]');
    if(!button || button.disabled) throw Error(action);
    button.click();
  }
  click('os');
  if(document.querySelector('[data-act="plan"]').disabled) throw Error('plan');
  const arch=document.getElementById('arch');
  arch.value='arm64';
  arch.dispatchEvent(new Event('change',{bubbles:true}));
  if(!document.querySelector('[data-act="plan"]').disabled) throw Error('unsupported target');
  click('tools');
  click('learn');
  click('keep');
  click('chain');
  click('learn');
  const field=document.querySelector('#trial-text');
  field.value='album/Moon Tune.flac';
  field.dispatchEvent(new Event('input',{bubbles:true}));
  if(document.querySelector('#trial-out').value!=='moon_tune') throw Error('output');
  const expected=document.querySelector('#trial-expected');
  expected.closest('details').open=true;
  expected.value='moon_tune';
  expected.dispatchEvent(new Event('input',{bubbles:true}));
  click('pinCheck');
  if(!document.querySelector('#checks').innerText.includes('Trial 1: Pass')) throw Error('check pass');
  const wrong=document.querySelector('#trial-expected');
  wrong.value='not the title';
  wrong.dispatchEvent(new Event('input',{bubbles:true}));
  click('pinCheck');
  if(!document.querySelector('[data-act="keep"]').disabled) throw Error('mismatch gate');
  document.querySelector('[data-act="dropCheck"][data-i="1"]').click();
  click('keep');
  if(document.querySelectorAll('[data-act="reuse"]').length!==2) throw Error('shelf');
  click('run');
  click('no');
  if(!document.querySelector('.probe').innerText.includes('Missing runtime')) throw Error('reasoning');
  click('undo');
  click('tools');
  if(document.documentElement.scrollWidth>innerWidth) throw Error('viewport');
  document.body.setAttribute('data-ui-test','pass');
})();
</script>
"""


def main():
    browser = shutil.which('google-chrome') or shutil.which('chromium')
    if not browser:
        raise SystemExit('Chrome or Chromium is required for the UI check.')
    html = Path(__file__).with_name('CarpCrater-002.html').read_text(encoding='utf-8')
    with TemporaryDirectory() as tmp:
        page = Path(tmp)/'check.html'
        page.write_text(html.replace('</body>', SMOKE+'</body>'), encoding='utf-8')
        for width in (390, 1280):
            args = [browser, '--headless', '--disable-background-networking',
                    '--user-data-dir='+tmp+'/profile', '--window-size='+str(width)+',900',
                    '--dump-dom', page.as_uri()]
            output = subprocess.run(args, capture_output=True, timeout=45, check=True)
            if b'<body data-ui-test="pass">' not in output.stdout:
                raise SystemExit(f'UI check failed at {width}')
            print('Chrome interface passed at requested width',width)


if __name__ == '__main__':
    main()
