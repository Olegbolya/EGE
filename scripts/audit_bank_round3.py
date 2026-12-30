#!/usr/bin/env python3
"""Per-item finite bank review: independent solvers, answer formats, repetitions.

Uses the independently expressed finite solvers in tests, not the bank's own
answer field as an oracle. The template reading is a model-led source review,
not a signed human/rightsholder/FIPI approval and never creates publication grants.
"""
from collections import Counter
from pathlib import Path
import argparse, csv, hashlib, json, re, sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'backend'),str(ROOT/'backend/tests')]
from app import skill_bank,check_bank
from app.seed import TOPICS_SEED
from app.models import Task
from app.helpers import evaluate_task_answer
from test_skill_variations import solutions,games
from test_student_bank import answers

METHODS={
'math':[
'Vieta; substitute known root; double-root discriminant; symmetric expressions',
'Derivative at point; derivative sign table; minimum on a closed interval',
'Common exponential base; logarithm base domain; integer-counting after monotone logarithm',
'Trapezoid midline/area; triangle angle sum; perpendicular rhombus diagonals and Pythagoras',
'Enumeration of equally likely outcomes; changed denominator; complement and independence',
'Cube surface to edge sum; cone/cylinder ratio; square/cube scale laws; spatial Pythagoras',
'Periodicity; endpoint exclusion; trigonometric identity and angle sign',
'Dot product; midpoint; vector addition and squared length',
'Distance balance; reciprocal work rates; conserved salt mass; average-speed time comparison',
'Formula substitution and units; positive square root; integer floor under budget',
'Slope from coordinate differences; inverse proportion; parabola vertex and intersections',
'Trigonometric root series; included/excluded endpoints; sums of odd indices',
'Compound percentage; reverse percentage; debt after payment; simple-versus-compound gain',
'Degenerate coefficient; strict discriminant inequalities; coinciding roots; parameter domain'],
'oge-math':[
'Fraction units; common power base; successive percentages; part-whole ratio after addition',
'Linear equation; distance between roots; add/subtract equations; difference of squares',
'Angle sum; Pythagorean triple; isosceles sides; smaller angle between bisector LINES',
'Arithmetic difference; sum of odd numbers; geometric term/sum; first term above threshold',
'Sort for median; mean via sum; equally likely count; probability after adding objects',
'Reverse sign on division by negative; intersection; integer endpoints; sum of interval',
'Axis intersection; parabola vertex; line intersection; positive ordinate count',
'Unit-aware formula; isolate unknown; minutes to seconds; perimeter/area change',
'Coordinate differences; squared distance; rhombus diagonals; interior lattice points',
'Triangle strict inequalities; rectangle counterexample; integer angle feasibility; rhombus geometry',
'Cost/length balance; meeting speed; staggered work; mixture mass and dilution',
'Rational domain and cancellation; real fourth roots; midpoint of equal distances'],
'inf':[
'Exclusive range end; descending step; nested-loop product; branch count and accumulator',
'Positional expansion; unknown valid base; binary bit count; right shift',
'Fixed/free Boolean variables; implication truth table; choosing positions',
'Minimum bits by powers of two; sampled sound; bytes/bits/KiB conversion; channel count',
'Recurrence trace; binary call tree; ordered path dynamic programming',
'Tree edge count; multiplication of route choices; weighted path; layered directed graph',
'Finite game-state recursion; universal adversary replies; two-move horizon; subtraction game residues',
'Permutations without repetitions; fixed endpoints; multiplicative counting; repeated-symbol classification',
'Divisibility and lcm; bit mask; periodic integer count; symmetric difference',
'Prefix tree; concatenated code length; minimal uniform length; remaining prefixes',
'Binary append affine map; reverse affine map; fixed-width complement; iteration',
'Divisor exponent enumeration; adjacent pair bounds; arithmetic sum; divisor-sum factorization',
'Overlapping occurrences; block-boundary pairs; separated runs; fixed-length windows',
'Greedy smallest items; prefix-sum subtraction; parity-constrained maximum; triangular parity'],
'oge-inf':[
'Uniform bits per character; bytes per sign; space counted as a character; volume change',
'Boolean negation; intersection; complement of union; integer counting',
'Loop trace and ceiling; binary bit length; factorial accumulator; boundary equality',
'Path length subtraction; multiplication of road choices; shorter route; directed route sum',
'Command composition; inverse operations in reverse order; repeated increment count',
'IPv4 octet bounds; URL hostname/path distinction; count punctuation and full-string length',
'Inclusion-exclusion; intersection recovery; set difference; complement',
'Prefix decoding left-to-right; message length; removing last code; boundary pair count',
'Wildcard single versus arbitrary length; extension/prefix filter; directory depth',
'Inclusive cell range; relative versus absolute references; zero included in average',
'Conditional count; conditional maximum; absolute-value sum; XOR divisibility',
'Distinct visited cells; remove border; count filtered cells; closed perimeter and interior']}


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def write_csv(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)


def run(output):
    output.mkdir(parents=True,exist_ok=True)
    practice_keys={n:dict(solutions(n)) for n in range(3,7)}
    check_keys={n:answers(n) for n in range(3,9)}
    game_keys=games();rows=[];diversity=[];replacements=[];total_probes=0
    for topic in TOPICS_SEED:
        tid=topic['id'];track,number=tid.rsplit('-',1);num=int(number)-1
        topic_rows=[]
        for bank in (skill_bank,check_bank):
            for item in bank.variants(topic):
                seed=item['seed_value'];level=item['difficulty']
                if bank is check_bank: expected=check_keys[seed][track][num][level-1]
                elif tid=='inf-7': expected=game_keys[seed-3]
                else:
                    block,kind=divmod(seed-3,3);n=3+(block+2*kind)%4
                    expected=practice_keys[n][track][num][kind]
                assert int(expected)==expected and str(expected)==item['answer'],(tid,seed,level,expected,item['answer'])
                task=Task(**item);key=int(expected)
                valid=[str(key),'  '+str(key)+'  ',f'{key}.0',f'{key},0',f'{2*key}/2',str(key).replace('-','\u2212')]
                valid.append(('+' if key>=0 else '-')+'000'+str(abs(key)))
                invalid=['',str(key+1),f'{key};{key}',f'{key} cm','NaN','Infinity','1/0',f'{2*key+1}/2','<script>1</script>']
                for value in valid: assert evaluate_task_answer(value,task)['ok'],(tid,seed,level,value)
                for value in invalid: assert not evaluate_task_answer(value,task)['ok'],(tid,seed,level,value)
                total_probes+=len(valid)+len(invalid)
                assert item['statement_md'].strip() and item['solution_md'].strip()
                assert not item['kim_number'] and not item['external_ai_allowed'] and not item['commercial_publish_allowed']
                assert not any(re.search(r'\u041e\u0442\u0432\u0435\u0442\s*[:=]',h,re.I) for h in item['hints'])
                row=dict(topic_id=tid,bank='practice' if bank is skill_bank else 'control',version=item['template_version'],
                    difficulty=level,seed=seed,statement_sha256=digest(item['statement_md']),payload_sha256=digest(item),
                    independently_solved_answer=str(expected),stored_answer=item['answer'],answer_type=item['answer_type'],
                    accepted_form_probes=len(valid),rejected_form_probes=len(invalid),result='PASS',
                    statement_solution_units_hint_review='MODEL_LED_TEMPLATE_REVIEW_2026-12-30; all emitted variants checked',
                    difficulty_review='INTERNAL_TRAINING_LEVEL; not an official KIM difficulty or exam score',
                    publication_approval='NONE; no licence or human sign-off created')
                rows.append(row);topic_rows.append(item)
                if bank is skill_bank and tid=='inf-7':
                    replacements.append(dict(report_id=885+seed,canonical_version=item['template_version'],seed=seed,
                        statement_sha256=digest(item['statement_md']),answer=str(expected),independent_game_tree='PASS',
                        original_live_task='NOT_PROVIDED; original wording/rights not verified',external_bank_match='NOT_VERIFIED'))
        assert len(topic_rows)==30
        literal=Counter(r['norm_hash'] for r in topic_rows)
        assert max(literal.values())==1
        diversity.append(dict(topic_id=tid,methods_reviewed=METHODS[track][num],practice_items=12,control_items=18,
            practice_patterns='12 questions / 4 game-rule families' if tid=='inf-7' else '3 question forms x 4 parameter sets',
            control_patterns='3 questions on one topic data model x 6 parameter sets',
            parameter_repetition='EXPECTED; numerical variations are NOT separate teaching methods',
            hints='Method-only, no full solution in practice hints; control hints absent',
            ambiguity='Bisector lines distinguished from rays in checks-2026-12-v2' if tid=='oge-math-3' else 'No blocking ambiguity found in current emitted templates',
            scope_limit='Small local skill bank, not full FIPI coverage or independent human acceptance'))
    assert len(rows)==1560 and len(diversity)==52 and len(replacements)==12
    assert Counter(r['bank'] for r in rows)=={'practice':624,'control':936}
    write_csv(output/'bank-review-1560.csv',rows)
    write_csv(output/'diversity-52.csv',diversity)
    write_csv(output/'replacements-888-899.csv',replacements)
    summary=dict(scope='Current emitted bank; model-led source template review plus independent finite solvers',
        topics=52,practice=624,control=936,answer_format_probes=total_probes,failures=0,
        statements_and_solutions_read_at_template_level=True,all_parameterized_variants_independently_solved=True,
        internal_difficulty_not_fipi=True,external_corpus_items_available=0,external_match_result='NOT_VERIFIED',
        licences_approved=0,human_signoffs=0,versions={'practice':skill_bank.VERSION,'control':check_bank.VERSION},
        code_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in
            [ROOT/'backend/app/skill_variations.py',ROOT/'backend/app/game_replacements.py',ROOT/'backend/app/check_bank.py',
             ROOT/'backend/tests/test_skill_variations.py',ROOT/'backend/tests/test_student_bank.py']})
    (output/'bank-review-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
    print(json.dumps(summary,indent=2))
    return summary

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,default=ROOT/'delivery/round3/evidence/content')
    run(parser.parse_args().output)
