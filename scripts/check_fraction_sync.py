"""Render real KaTeX slides in Chromium. Pass an optional 51.57 s reference WAV (16 kHz)."""
import base64
import io
import subprocess
import sys
import wave
import json
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
python = Path(sys.argv[1]) if len(sys.argv) > 1 else sys.executable
rows = json.loads(subprocess.check_output([python, "-c", """
from app.lectures import LECTURES
from app.tts_service import normalize_speech_text, _split_text_chunks
import json
print(json.dumps([[s, _split_text_chunks(normalize_speech_text(s['speech']), 130, per_sentence=True)]
                  for s in LECTURES['oge-math-1']['segments']]))
"""], cwd=root / "backend"))

# Recording starts part way through slide 1. Sentence boundaries measured from
# the gaps in the Russian narration. No student media is stored in this repo.
boundaries = [
    [-3500, 1539, 4409, 7140, 11453, 14066, 19937, 21973],
    [21973, 26409, 29483, 35769, 38999, 43168, 46809, 51000],
]
checks = [
    [(400, None), (2300, "1/2"), (3700, "+ 1/3"), (7800, "(1 · 3)/(2 · 3)"),
     (10500, "(1 · 2)/(3 · 2)"), (12500, "3/6"), (13300, "+ 2/6"),
     (17300, "(3 + 2)/6"), (20500, "5/6"), (2300, "1/2")],
    [(31000, None), (37000, "3/4"), (38500, "9/8"), (42700, "8/9"),
     (44300, "(3 · 8)/(4 · 9)"), (47400, "(1 · 2)/(1 · 3)"), (50500, "2/3")],
]


def route(request):
    path = root / "site" / request.request.url.split("localhost/")[1].split("?")[0]
    if path.name == "app.js":
        hook = """
        window.checkBoard = async ([seg, timings, wav]) => {
          state.activeTopic = {subject:'math', segments:[seg]};
          state.activeSegmentIdx = state.lectureBoardStep = 0;
          state.lectureDurations = [timings.d / 1000];
          document.body.innerHTML = renderLectureVisualBoard(seg, state.activeTopic, 0);
          _ensureMathLineTokensDOM(document.querySelector('#lecture-visual-board'));
          _calibrateBoardAndSubtitlesToTimings(seg, timings);
          if (wav) {
            currentAudio = new Audio('data:audio/wav;base64,' + wav);
            await new Promise((ok, fail) => {currentAudio.onloadedmetadata=ok;currentAudio.onerror=fail;});
          } else currentAudio = {duration:timings.d/1000, paused:true};
          window.seekTo = async t => {
            currentAudio.currentTime = t/1000;
            if (currentAudio.seeking) await new Promise(ok => currentAudio.onseeked=ok);
            updateLectureProgressDOM();
            return document.querySelector('.is-tok-active')?.dataset.tokLabel ?? null;
          };
        };
        """
        request.fulfill(body=path.read_text() + hook, content_type="application/javascript")
    elif path.is_file():
        request.fulfill(path=path)
    else:
        request.fulfill(status=404, body="{}")


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium"))
    page = browser.new_page()
    page.route("http://localhost/**", route)
    page.goto("http://localhost/app/index.html")
    for (seg, parts), times, samples in zip(rows[:2], boundaries, checks, strict=True):
        assert len(parts) == len(times) - 1
        start = times[0]
        chunks = [[times[i]-start, times[i+1]-start, text] for i, text in enumerate(parts)]
        data = None
        if len(sys.argv) > 2:
            stream = io.BytesIO()
            with wave.open(sys.argv[2]) as src, wave.open(stream, "wb") as target:
                assert src.getframerate() == 16000 and src.getnchannels() == 1
                target.setparams(src.getparams())
                src.setpos(max(0, start)*16)
                target.writeframes(bytes(max(0, -start)*32))
                target.writeframes(src.readframes((times[-1]-max(start, 0))*16))
            data = base64.b64encode(stream.getvalue()).decode()
        page.evaluate("arg => window.checkBoard(arg)", [seg, {"d": times[-1]-start, "c": chunks}, data])
        for ms, expected in samples:
            actual = page.evaluate("t => window.seekTo(t)", ms-start)
            assert actual == expected, (seg["id"], ms, expected, actual)
        print(seg["id"], len(samples), "checks passed")
        # Missing timing metadata: intro stays clear and the last fraction waits for the conclusion.
        relative_clock = {"d": 100000, "c": [[0, 100000, seg["speech"]]]}
        page.evaluate("arg => window.checkBoard(arg)", [seg, relative_clock, None])
        assert page.evaluate("window.seekTo(1000)") is None
        assert page.evaluate("window.seekTo(99000)") == max(samples)[1]
    for seg, parts in rows[2:]:
        chunks = [[i*5000, (i+1)*5000, part] for i, part in enumerate(parts)]
        page.evaluate("arg => window.checkBoard(arg)", [seg, {"d": len(parts)*5000, "c": chunks}, None])
        assert not page.locator("[data-row-only]").count(), seg["id"]
        cues = page.evaluate("""() => [...document.querySelectorAll('[data-vb-tok]')]
            .map(t=>[Number(t.dataset.tokPct),t.dataset.tokLabel])
            .filter(([pct])=>pct<=100).sort((a,b)=>a[0]-b[0])""")
        assert cues, seg["id"]
        if seg["id"].endswith("-s3"):
            assert [label for _,label in cues[:3]] == ["√a", "√b", "√(ab)"]
        for pct, expected in cues + cues[::-1]:
            actual = page.evaluate("t=>window.seekTo(t)", (pct+0.01)*len(parts)*50)
            assert actual == expected, (seg["id"], pct, expected, actual)
        print(seg["id"], len(cues), "spoken terms checked in both directions")
    browser.close()
