"""Open the guest player without any identity provider or API session."""
import sys
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1] / 'site'
requests = []
errors = []


def route(req):
    path = root / req.request.url.split('localhost/')[-1].split('?')[0]
    if '/api/' in req.request.url:
        requests.append(req.request.url)
        req.fulfill(json={'providers': [], 'demo': False})
    elif path.is_file():
        req.fulfill(path=path)
    else:
        req.fulfill(status=404, body='{}')


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which('chromium'))
    page = browser.new_page(viewport={'width':390,'height':844})
    page.set_default_timeout(4000)
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.route('**/*',route)
    page.goto('http://localhost/app/index.html')
    page.locator('[data-guest-player]').click()
    page.locator('[data-next]').first.click()
    assert page.locator('#guest-player .vb-line').count()==2, errors
    page.locator('#guest-player select').first.select_option(index=1)
    assert 'True' in page.locator('.guest-board').inner_text()
    if len(sys.argv)>1:
        page.locator('#guest-player input[type=file]').set_input_files(sys.argv[1])
        page.wait_for_function("document.querySelector('#guest-player select').length===52")
        count=page.evaluate("""()=>{
          const [topics,slides]=document.querySelectorAll('#guest-player select');
          let count=0;
          for(const t of topics.options){
            topics.selectedIndex=t.index;topics.onchange();
            for(const s of slides.options){
              slides.selectedIndex=s.index;slides.onchange();
              const seek=document.querySelector('#guest-player input[type=range]');
              seek.value=50;seek.oninput();
              if(!document.querySelector('#guest-player .vb-line')) throw Error(t.text);
              count++;
            }
          }
          return count;
        }""")
        assert count==484
    page.locator('#guest-player [data-exit]').click()
    page.wait_for_selector('#guest-player',state='detached')
    assert not errors, errors
    assert not page.evaluate("localStorage.getItem('bezshpor_token')")
    assert requests == ['http://localhost/api/auth/id/options'],requests
    browser.close()
    print('Guest player passed')
