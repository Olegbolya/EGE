"""Offline lecture QA. Run with espeakng-loader, Playwright, Chromium and backend dependencies."""

import ctypes as c
import json
import os
from pathlib import Path
import sys
from shutil import which

import espeakng_loader as loader
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.lectures import LECTURES
from app.tts_service import (
    normalize_speech_text,
    strip_stress_marks,
    _split_text_chunks,
)

lib = c.CDLL(loader.get_library_path())
rate = lib.espeak_Initialize(2, 0, os.path.dirname(loader.get_data_path()).encode(), 0)
assert rate > 0 and lib.espeak_SetVoiceByName(b"ru") == 0


class Event(c.Structure):
    _fields_ = [
        ("type", c.c_int),
        ("id", c.c_uint),
        ("pos", c.c_int),
        ("length", c.c_int),
        ("ms", c.c_int),
        ("sample", c.c_int),
        ("data", c.c_void_p),
        ("value", c.c_void_p),
    ]


@c.CFUNCTYPE(c.c_int, c.c_void_p, c.c_int, c.POINTER(Event))
def add(ptr, n, events):
    global samples
    samples += n
    i = 0
    while events[i].type:
        e = events[i]
        if e.type == 1:
            marks.append([e.pos - 1, e.ms])
        i += 1
    return 0


lib.espeak_SetSynthCallback(add)


def synth(s):
    global marks, samples
    marks = []
    samples = 0
    v = s.encode()
    assert lib.espeak_Synth(v, len(v) + 1, 0, 1, 0, 1, None, None) == 0
    return round(samples * 1000 / rate), marks


def build_timelines():
    for tid, lecture in LECTURES.items():
        for seg in lecture["segments"]:
            text = normalize_speech_text(
                seg["speech"], mascot="bayt" if "inf" in tid else "pifagor"
            )
            chunks = []
            elapsed = 0
            for part in _split_text_chunks(text, 130, per_sentence=True):
                spoken = strip_stress_marks(part)
                duration, words = synth(spoken)
                assert duration > 0
                chunks.append([elapsed, elapsed + duration, spoken, words])
                elapsed += duration
            yield [tid, seg, {"d": elapsed, "c": chunks}]


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    if not dest.exists():
        dest.write_text(json.dumps(list(build_timelines()), ensure_ascii=False))

    # Reuse only audio, never stale board anchors from a previous build.
    cache = {(tid, seg["id"], seg["speech"]): t for tid, seg, t in json.loads(dest.read_text())}
    rows = [
        [tid, seg, cache[tid, seg["id"], seg["speech"]]]
        for tid, lecture in LECTURES.items()
        for seg in lecture["segments"]
    ]
    hook = """
window.audit = ([id,s,t]) => {
  window.hits=[];
  state.activeTopic={subject:id.includes('inf')?'inf':'math',segments:[s]};
  state.activeSegmentIdx=state.lectureBoardStep=0;
  state.lectureDurations=[t.d/1000];
  currentAudio={duration:t.d/1000,currentTime:0,paused:true};
  document.body.innerHTML=renderLectureVisualBoard(s,state.activeTopic,0);
  const board=document.querySelector('#lecture-visual-board');
  const errors=[];
  for(const [a,b,text,words] of t.c){
    for(const [offset,ms] of words){
      const word=text.slice(offset).match(/^[а-яё]+/iu)?.[0];
      if(!word || _syncText(text).split(' ').filter(x=>x===_syncText(word)).length!==1) continue;
      const estimate=_findNormPhraseMs([word],[[a,b,text]],a,b);
      if(estimate>=0) errors.push(Math.abs(estimate-a-ms));
    }
  }
  if(!board) throw Error(s.id);
  _ensureMathLineTokensDOM(board);
  _calibrateBoardAndSubtitlesToTimings(s,t);
  const lines=[...board.querySelectorAll('.vb-line')];
  let bad=0;
  const cues=s._calLineCues||s.line_cues||[];
  const annotated = board.hasAttribute('data-narrated');
  if(s.line_anchors?.[0]?.narration !== undefined){
    if(!annotated) bad++;
    // Test the fallback path without an audio header independently.
    const normalized = s.narration_text;
    const fallback = _narratedRows(s.line_anchors,[[0,100000,normalized]],100000);
    if(!fallback) bad++;
    for(const [i,anchor] of s.line_anchors.entries()){
      if(!anchor.narration) continue;
      const chunk = t.c.find(c=>_syncText(c[2]).startsWith(anchor.narration));
      if(chunk && Math.abs(cues[i]*t.d/100-chunk[0])>1) bad++;
    }
  }
  const times=[...new Set(cues.filter(v=>v<=100))].sort((a,b)=>a-b);
  const points=times.map((v,i)=>(v+(times[i+1]??100))/2);
  if(annotated && times[0]>0) points.unshift(times[0]/2);
  for(const pct of [...points,...points.slice().reverse()]){
    currentAudio.currentTime=t.d*pct/100000;
    updateLectureProgressDOM();
    const focused=lines.filter(l=>l.classList.contains('is-focus'));
    const activeTime=times.filter(v=>v<=pct).at(-1);
    const intro=pct<Number(board.dataset.introUntil||0);
    const expected=lines.filter((l,i)=>!intro && cues[i]===activeTime);
    const highlighted=lines.filter(l=>l.matches('.is-focus,.is-related'));
    if(focused.length>1 || board.querySelectorAll('.is-tok-active').length>1 ||
       expected.length!==highlighted.length || expected.some(l=>!highlighted.includes(l))) bad++;
  }
  const reference=annotated ? cues.filter(x=>x>100).length : 0;
  const grouped=annotated ? cues.filter(x=>x<=100 && cues.indexOf(x)!==cues.lastIndexOf(x)).length : 0;
  const direct=annotated ? cues.length-reference-grouped : hits.filter(x=>x>=0).length;
  return [s.id,lines.length,direct,grouped,reference,lines.length-direct-reference-grouped,
    lines.filter(l=>l.querySelector('[data-vb-tok]')).length,
    lines.filter(l=>l.querySelector('[data-row-only]')).length,bad,errors];
}
"""

    def route(r):
        path = ROOT / "site" / r.request.url.split("localhost/")[-1].split("?")[0]
        if path.name == "app.js":
            marker = "const hitMs = phrases.length ? _findNormPhraseMs(phrases, chunks, cursorMs, totalMs) : -1;"
            source = path.read_text()
            assert marker in source
            r.fulfill(
                body=source.replace(marker, marker + " window.hits.push(hitMs);")
                + "\n"
                + hook,
                content_type="application/javascript",
            )
        elif path.is_file():
            r.fulfill(path=path)
        else:
            r.fulfill(status=404, body="{}")

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        p = browser.new_page()
        p.route("**/*", route)
        p.goto("http://localhost/app/index.html")
        p.wait_for_function("!!window.audit", timeout=5000)
        results = [
            p.evaluate("r=>window.audit(r)", row)
            for row in rows
        ]
        browser.close()
    import csv

    errors = sorted(e for row in results for e in row.pop())
    print(len(errors), [errors[int(len(errors) * q)] for q in (0.5, 0.95)])
    print(len(results), [sum(col) for col in list(zip(*results))[1:]])
    with open(sys.argv[2], "w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ["slide", "lines", "individual", "grouped", "reference", "estimated", "token_lines", "row_only", "focus_errors"]
        )
        writer.writerows(results)
    if any(row[-1] for row in results):
        raise SystemExit("Board focus regression")
