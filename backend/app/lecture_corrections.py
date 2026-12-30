"""Version-bound editorial errata applied after authored pedagogy, before sync.

The manifest is auditable (before/after/reason). A source change causes a hard
failure instead of silently reapplying an obsolete correction. No grants,
approvals or publication state are created here.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from typing import Any
from app.content_governance import compute_segment_hash

MANIFEST = Path(__file__).with_name('lecture_corrections_round4.json')


def value_hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def apply_lecture_corrections(lectures: dict[str, dict[str, Any]]) -> None:
    rows = json.loads(MANIFEST.read_text(encoding='utf-8'))
    segments = {s['id']:s for lec in lectures.values() for s in lec['segments']}
    targets = []
    seen = set()
    # Validate the ENTIRE transaction before mutating any segment.
    for row in rows:
        sid, path = row['segment_id'], row['path']
        if (sid,path) in seen:
            raise RuntimeError(f'Duplicate editorial correction: {sid}/{path}')
        seen.add((sid,path))
        if sid not in segments:
            raise RuntimeError(f'Correction references missing segment: {sid}')
        parent = segments[sid]
        keys = path.split('.')
        try:
            for k in keys[:-1]:
                parent = parent[int(k)] if isinstance(parent,list) else parent[k]
            key = int(keys[-1]) if isinstance(parent,list) else keys[-1]
            actual = parent[key]
        except (KeyError,IndexError,ValueError,TypeError) as exc:
            raise RuntimeError(f'Invalid correction path: {sid}/{path}') from exc
        if value_hash(actual) != row['before_sha256']:
            raise RuntimeError(f'Stale editorial correction: {sid}/{path}; review source version')
        if value_hash(row['before']) != row['before_sha256']:
            raise RuntimeError(f'Corrupt correction evidence: {sid}/{path}')
        targets.append((sid,parent,key,row['after']))
    changed = set()
    for sid,parent,key,value in targets:
        parent[key] = deepcopy(value)
        changed.add(sid)
    for sid in changed:
        segments[sid].pop('content_hash',None)
        segments[sid]['content_hash'] = compute_segment_hash(segments[sid])
