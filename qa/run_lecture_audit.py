"""Version-bound answer review; does not assert rights or release readiness."""
from pathlib import Path
import csv
import hashlib
import json
from .reference_math import calculate, answer_text

ROOT = Path(__file__).resolve().parents[1]
# Evidence and scope in FIPI_2027.md. Bind both question and answer.
VERIFIED = {
    '38d8fa391c56771d6b8cf3120cb5584a7f8eafef6daebe341b3517520cf01e24': ['3', 'FIPI_2027'],
    '1de409b525eacbff769b490c3c9b7e21d4536aa61449fef1deb4a856a16cfa03': ['3', 'STATE_ARGUMENTS'],
    '61ab18ff1938ffa2e861a8d66df8c21a2c05f81db2938ea888485675eee17aaf': ['3', 'FIPI_2027'],
    '0f7a9e3024eb21b2f13b70b46bd0859bd4804724abb5dffef118d037c20c3d00': ['2', 'FIPI_2027'],
    'cc4c12df68a4155308db6e154b193101b1a103c3b350be5f95d47ed012533f63': ['2', 'FIPI_2027'],
    'f27ddb0614236a565f69461a9189a0e10d771f0ed16e66fc08f75b44e1a8a6ff': ['4', 'FIPI_2027'],
}
EXTERNAL_FACTS = {'inf-7-s9', 'oge-inf-10-s6', 'oge-inf-12-s4'}


def question_hash(question):
    payload = {'q':question['q'],'answer_type':question.get('answer_type')}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def review(lectures, enforce_hash=True):
    from app.helpers import evaluate_typed_answer
    reference = json.loads((ROOT/'qa/lecture_oracles.json').read_text(encoding='utf-8'))
    segments = {s['id']:(tid,s) for tid,lec in lectures.items() for s in lec['segments']}
    if set(reference) != set(segments):
        raise AssertionError('Reference coverage mismatch: '+str(set(reference)^set(segments)))
    rows = []
    for sid,(tid,seg) in segments.items():
        for slot,q in [('check',seg['check']),('transfer',seg['check']['transfer'])]:
            ref = reference[sid][slot]
            row = dict(topic_id=tid,segment_id=sid,slot=slot,question=q['q'],answer_type=q.get('answer_type'),
                       key=q['answer'],reference_expression=ref['reference_expression'],question_sha256=question_hash(q),
                       expected='',ok=False,source_version_current=False,error='',
                       scope='EXAM_FACT_UNVERIFIED' if sid in EXTERNAL_FACTS else 'MODEL_LED_FINITE_REFERENCE')
            try:
                row['source_version_current'] = row['question_sha256'] == ref['question_sha256']
                if enforce_hash and not row['source_version_current']:
                    raise AssertionError('Question/type changed: independent reference must be reviewed')
                row['expected'] = answer_text(calculate(ref['reference_expression']))
                row['ok'] = evaluate_typed_answer(row['expected'],str(q['answer']),q.get('answer_type'),q.get('answer_spec'))['ok']
                if sid in EXTERNAL_FACTS:
                    evidence = VERIFIED.get(row['question_sha256'])
                    if evidence and row['ok'] and evidence[0] == row['expected']:
                        row['scope'] = evidence[1]
                    else:
                        row['ok'] = False
                if not row['ok']: row['error'] = 'Reference answer rejected or stored key differs'
            except Exception as exc:
                row['error'] = f'{type(exc).__name__}: {exc}'
            rows.append(row)
    return rows


def write_report(rows, output):
    output = Path(output); output.mkdir(parents=True,exist_ok=True)
    with (output/'lecture-checks-968.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    summary = dict(lectures=len({x['topic_id'] for x in rows}),segments=len({x['segment_id'] for x in rows}),
        questions=len(rows),reference_matches=sum(x['ok'] for x in rows),failures=sum(not x['ok'] for x in rows),
        changed_question_versions=sum(not x['source_version_current'] for x in rows),
        external_fact_questions_pending=sum(x['scope']=='EXAM_FACT_UNVERIFIED' for x in rows),
        full_editorial_approval=False,legal_approval=False,publication_grants_created=0,
        scope='Offline model-led mini-question review; not a full lecture/visual/audio/FIPI approval')
    (output/'lecture-audit-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (output/'lecture-failures.json').write_text(json.dumps([r for r in rows if not r['ok']],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return summary
