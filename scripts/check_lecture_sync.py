"""Headless Chromium regression check. Run with Python Playwright and system Chromium."""
from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright


app = (Path(__file__).resolve().parents[1] / "site/app/app.js").read_text()


def block(start, end):
    return app[app.index("function " + start + "("):app.index("function " + end + "(")]


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium"))
    page = browser.new_page()
    page.set_content("""
    <div id="lecture-visual-board">
      <div class="vb-line is-focus"><span data-vb-tok data-tok-match="число">1</span></div>
      <div class="vb-line"><span data-vb-tok data-tok-match="число">2</span></div>
    </div>""")
    page.add_script_tag(content="""
        const seg = {line_anchors:[{phrases:['число']},{phrases:['число']}]};
        const state = {activeTopic:{segments:[seg]}, activeSegmentIdx:0, lectureBoardStep:0,
                       lectureDurations:[10], lecturePausedAt:0};
        const updateMascotDOM = () => {};
        const getSegments = topic => topic.segments;
        window.speechSynthesis.speak = u => window.spoken = u;
    """ + block("_vowelWeightRatio", "_fmtTime")
        + block("_speakBrowserFallback", "getLectureTimeline")
        + block("getLectureTimeline", "_buildSpeechWeightTable")
        + block("_ensureMathLineTokensDOM", "_handleSegmentEnded"))
    page.evaluate("""() => {
        currentAudio = {duration:10, currentTime:0, paused:false, playbackRate:1.75};
        _calibrateBoardAndSubtitlesToTimings(seg, {d:10000,c:[
            [0,6000,'Число один'], [6000,10000,'число два']]});
    }""")
    for position, expected in [(5.9, "1"), (6, "2"), (8, "2"), (0, "1")]:
        page.evaluate("""t => {
            currentAudio.paused = t === 0;
            currentAudio.currentTime = t;
            updateLectureProgressDOM();
        }""", position)
        assert page.locator(".is-tok-active").all_text_contents() == [expected]
    assert page.evaluate("""_findNormPhraseMs(['ещё один'], [[0,500,'Ещё'],[500,950,'один']])""") == 0
    assert page.evaluate("""_findNormPhraseMs(['два'], [[0,3000,'два плюс два']], 500)""") > 500
    page.evaluate("""() => {
        _speakBrowserFallback('число один число два', () => {});
        window.spoken.onboundary({charIndex: 16});
    }""")
    assert page.locator(".is-tok-active").all_text_contents() == ["2"]
    page.evaluate("""() => {
        document.querySelector('.vb-line').insertAdjacentHTML('beforeend',
            '<span data-vb-tok data-tok-match="ответ">42</span>');
        _calibrateBoardAndSubtitlesToTimings(seg, {d:10000,c:[
            [0,6000,'Число один'], [6000,10000,'число два']]});
        currentAudio = {duration:10, currentTime:4, paused:true};
        updateLectureProgressDOM();
    }""")
    assert page.locator(".vb-line.is-focus [data-row-only]").count() == 2
    assert page.locator(".is-tok-active").count() == 0
    # Missing middle row must not displace a later measured cue.
    assert page.evaluate("""() => {
        const slide = {line_anchors:[{phrases:['начало']},{phrases:[],pct:90},
                                    {phrases:['ответ']}]};
        _calibrateBoardAndSubtitlesToTimings(slide, {d:10000,c:[
            [0,3500,'Начало.'],[3500,8000,'Объяснение.'],[8000,10000,'Ответ.']]});
        return slide._calLineCues;
    }""") == [0, 35, 80]
    page.evaluate("""() => {
        const board = document.querySelector('#lecture-visual-board');
        board.innerHTML = ['а','б','в','г'].map(x=>'<div class="vb-line">'+x+'</div>').join('');
        const slide = {line_anchors:['конец','начало','начало',null].map(narration=>({narration}))};
        state.activeTopic.segments = [slide];
        state.lectureBoardStep = 0;
        currentAudio = {duration:10,currentTime:0,paused:true};
        _calibrateBoardAndSubtitlesToTimings(slide,{d:10000,c:[
          [0,2000,'Вступление.'],[2000,6000,'Начало.'],[6000,10000,'Конец.']
        ]});
    }""")
    for sec, expected in [(0, []), (2, ['б','в']), (5.99, ['б','в']), (6, ['а']), (3, ['б','в']), (1, [])]:
        page.evaluate("t=>{currentAudio.currentTime=t;updateLectureProgressDOM()}", sec)
        assert page.locator('.is-focus,.is-related').all_text_contents() == expected
    assert page.evaluate("""_narratedRows([{narration:'устарело'}],[[0,100,'Новый текст']],100)""") is None
    browser.close()
    print("Audio clock, reverse seek, repeated and split anchors, browser speech passed")
