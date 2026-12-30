"""Regression evidence is narrower than editorial, rights or audio approval."""
from copy import deepcopy
from pathlib import Path
import ast
import base64
import json
import re
import shutil
import subprocess
import sys
import pytest
from app.lectures import LECTURES
from app import lecture_corrections as corrections
from app.content_governance import compute_segment_hash
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from qa.run_lecture_audit import review
from qa.program_cases import CASES, run_case

SEGMENTS = {s['id']: s for lec in LECTURES.values() for s in lec['segments']}


def test_968_version_bound_independent_answers():
    rows = review(LECTURES)
    assert len(rows) == 968
    assert all(r['ok'] and r['source_version_current'] for r in rows), [r for r in rows if not r['ok']]
    assert sum(r['scope'] == 'FIPI_2027' for r in rows) == 5
    assert sum(r['scope'] == 'STATE_ARGUMENTS' for r in rows) == 1


def test_reference_rejects_unreviewed_question_revision():
    lectures = deepcopy(LECTURES)
    next(iter(lectures.values()))['segments'][0]['check']['q'] += ' changed'
    failed = [r for r in review(lectures) if not r['ok']]
    assert len(failed) == 1 and not failed[0]['source_version_current']


def test_correction_transaction_and_hash_invalidation(tmp_path, monkeypatch):
    data = {'topic': {'segments': [{'id':'s', 'speech':'old', 'check':{'q':'old question'}, 'content_hash':'obsolete'}]}}
    rows = [{'segment_id':'s','path':path,'before':before,'before_sha256':corrections.value_hash(before),'after':after}
            for path,before,after in [('speech','old','new'),('check.q','old question','new question')]]
    file = tmp_path/'patch.json'
    monkeypatch.setattr(corrections, 'MANIFEST', file)
    broken = deepcopy(rows);broken[-1]['before_sha256'] = 'bad'
    file.write_text(json.dumps(broken))
    original = deepcopy(data)
    with pytest.raises(RuntimeError, match='Stale'):
        corrections.apply_lecture_corrections(data)
    assert data == original
    file.write_text(json.dumps(rows))
    corrections.apply_lecture_corrections(data)
    seg = data['topic']['segments'][0]
    assert seg['speech'] == 'new' and seg['check']['q'] == 'new question'
    assert seg['content_hash'] == compute_segment_hash({k:v for k,v in seg.items() if k != 'content_hash'})
    assert not any('approv' in k or 'grant' in k for k in seg)
    with pytest.raises(RuntimeError, match='Stale'):
        corrections.apply_lecture_corrections(data)


@pytest.mark.parametrize('case', CASES, ids=[f'{r[0]}-{i}' for i,r in enumerate(CASES)])
def test_corrected_trusted_python_programs(case):
    row = run_case(SEGMENTS, case)
    assert row['ok'], row


def test_fenced_python_questions_are_syntactically_complete():
    count = 0
    for seg in SEGMENTS.values():
        for question in (seg['check'], seg['check']['transfer']):
            for code in re.findall(r'```python\s*\n(.*?)```', question['q'], re.S):
                ast.parse(code)
                count += 1
    assert count >= 17


def test_all_board_lines_and_cue_bounds():
    long_boards = []
    for sid, seg in SEGMENTS.items():
        lines = [ln for ln in seg['formula_or_code'].splitlines() if ln.strip()]
        assert len(seg['line_anchors']) == len(lines), sid
        assert len(seg['line_cues']) == len(lines), sid
        assert all(0 <= p <= 100 for p in seg['line_cues']), sid
        assert all(a <= b for a,b in zip(seg['line_cues'], seg['line_cues'][1:])), sid
        if len(lines) > 10: long_boards.append(sid)
    assert {'inf-7-s8','inf-14-s4'} <= set(long_boards)


def test_browser_accepts_all_independent_answers():
    node = shutil.which('node')
    if not node: pytest.skip('Node required for browser marking parity')
    rows = [[r['expected'], r['key'], r['answer_type']] for r in review(LECTURES)]
    module = 'data:text/javascript;base64,' + base64.b64encode((ROOT/'site/app/modules/utils.js').read_bytes()).decode()
    script = """import {readFileSync} from 'node:fs';
const {checkTypedAnswer}=await import(process.argv[1]);
for(const r of JSON.parse(readFileSync(0,'utf8'))){
 if(!checkTypedAnswer(...r).ok)throw Error(JSON.stringify(r));}
"""
    result = subprocess.run([node,'--input-type=module','-e',script,module], input=json.dumps(rows),
                            capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr


def test_visual_board_does_not_truncate_code():
    node = shutil.which('node')
    if not node: pytest.skip('Node required')
    source = (ROOT/'site/app/app.js').read_text()
    function = source[source.index('function renderLectureVisualBoard('):source.index('function checkBeforeAttempt(')]
    script = """const isInf=()=>true, _buildBoardTips=()=>['tip'],
 _computeBoardLineCues=(s,l)=>l.map((_,i)=>i),
 _computeBoardTokenPlan=(s,l)=>l.map(()=>[]),renderBoardVisualDiagram=()=>'',
 _renderBoardMiniDiagram=()=>'',_spokenBoardPlan=()=>null,esc=String,
 _renderTokenizedCodeLine=String;
""" + function + """
const html=renderLectureVisualBoard({id:'long',formula_or_code:Array.from({length:14},(_,i)=>'line_'+i).join('\\n')},{subject:'inf'},0);
if((html.match(/data-vb-line=/g)||[]).length!==14 || !html.includes('line_13')) throw Error('Code truncated');
"""
    result = subprocess.run([node,'-e',script], capture_output=True,text=True,timeout=10)
    assert result.returncode == 0, result.stderr
