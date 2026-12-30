"""Publish aggregate numbers only. The full report remains in private storage."""
import hashlib
import json
from pathlib import Path
import re
import sys


def projection(data):
    def channels(item):
        return {key: {k: re.sub(r'#\d+', '#', v) if isinstance(v, str) else v
                      for k, v in info.items()} for key, info in item['channels'].items()}

    tasks = [[t['topic_id'], t['template_version'], t['raw_hash'], t['status'], channels(t)]
             for t in data['tasks']]
    segments = [[s['topic_id'], s['segment_id'], s['source_sha256'], s['source_matches'], channels(s)]
                for s in data['segments']]
    readiness = data['readiness']
    return dict(counts=data['counts'], blocked=readiness['blocked_topics'],
                exams=sorted([e['track'], e['mode'], e['ready']] for e in readiness['exams']),
                tasks=sorted(tasks, key=lambda x: json.dumps(x, sort_keys=True)),
                segments=sorted(segments, key=lambda x: x[1]))


if __name__ == '__main__':
    data = json.loads(Path(sys.argv[1]).read_text())
    summary = projection(data)
    digest = hashlib.sha256(json.dumps(summary, sort_keys=True).encode()).hexdigest()
    counts = summary['counts']
    versions = counts['tasks_by_template']
    practice = versions.get('skill-2026-12-v2', 0)
    checks = versions.get('checks-2026-12-v2', 0)
    print(counts['topics'], counts['segments'], practice, checks,
          counts['tasks'] - practice - checks, len(summary['blocked']),
          sum(row[-1] for row in summary['exams']), digest)
    if (counts['topics'], counts['segments'], practice, checks) != (52, 484, 624, 936):
        raise SystemExit("Unexpected active template counts")
