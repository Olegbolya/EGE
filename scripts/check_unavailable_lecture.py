"""Check the commercial placeholder through the normal topic opening path."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1] / 'site'


def route(req):
    path = root / req.request.url.split('localhost/')[-1].split('?')[0]
    if path.name == 'app.js':
        req.fulfill(content_type='application/javascript', body=path.read_text().replace('bootstrap();', '''
          api = async () => ({topic:{id:'oge-inf-2',title:'Логические высказывания',subject:'inf'},
            lecture:{requires_audio_release:true,segments:[{withdrawn:true,speech:''}]}});
          playSegment = () => {window.attempted = true};
          render = () => {document.body.innerHTML = renderLecturesTab()};
          window.openTest = () => openTopicLecture('oge-inf-2');
        '''))
    elif path.is_file():
        req.fulfill(path=path)
    else:
        req.fulfill(status=404, body='{}')


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which('chromium'))
    page = browser.new_page()
    page.route('**/*', route)
    page.goto('http://localhost/app/index.html')
    page.evaluate('openTest()')
    assert not page.evaluate('Boolean(window.attempted)')
    assert page.locator('[data-back-topics]').count() == 1
    assert 'Лекция пока недоступна' in page.inner_text('body')
    assert 'Пауза' not in page.inner_text('body')
    browser.close()
