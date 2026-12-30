#!/usr/bin/env python3
"""Recalculate all 968 lecture mini-questions without publishing anything."""
import argparse
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'backend')]
from qa.run_lecture_audit import review, write_report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    from app.lectures import LECTURES
    result=write_report(review(LECTURES),a.output)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if not result['failures'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
