#!/usr/bin/env python3
"""Execute only eight explicitly reviewed source programs and finite edge cases."""
import argparse
import csv
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'backend')]
from app.lectures import LECTURES
from qa.program_cases import CASES, run_case

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    output=parser.parse_args().output; output.mkdir(parents=True,exist_ok=True)
    segments={s['id']:s for lec in LECTURES.values() for s in lec['segments']}
    rows=[run_case(segments,case) for case in CASES]
    with (output/'python-programs.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    result={'programs':len({r['segment_id'] for r in rows}),'cases':len(rows),
            'failures':sum(not r['ok'] for r in rows),'python':sys.version,
            'scope':'Only the listed trusted source programs; not all Python fragments in 484 segments; not the student sandbox',
            'all_programs_reviewed':False,'publication_approval':False}
    (output/'python-programs-summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2));return 2 if result['failures'] else 0
if __name__=='__main__':raise SystemExit(main())
