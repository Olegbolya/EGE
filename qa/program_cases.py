"""Finite execution cases for reviewed, trusted source examples; not a sandbox."""
import subprocess
import sys

# Replacement applies only to the first data assignment of a reviewed program.
CASES = [
 ('inf-2-s7', None, '6'),
 ('inf-5-s2', None, '1500'),
 ('inf-5-ex2', None, '15'),
 ('inf-7-s8', None, '1'),
 ('inf-12-s1', None, '1 27'),
 ('inf-12-s1', 'a = []', '0 NO'),
 ('inf-12-s1', 'a = [1]', '0 NO'),
 ('inf-12-s1', 'a = [1, 1, 1]', '0 NO'),
 ('inf-12-s1', 'a = [-1, -2, -4]', '2 -3'),
 ('inf-13-s2', None, '3'),
 ('inf-13-s2', "s = ''", '0'),
 ('inf-13-s2', "s = 'XXX'", '0'),
 ('inf-13-s2', "s = 'ABC'", '3'),
 ('inf-13-s5', None, '5'),
 ('inf-13-s5', "s = ''", '0'),
 ('inf-13-s5', "s = 'AAAA'", '2'),
 ('inf-13-s5', "s = 'BBBB'", '4'),
 ('inf-14-s4', None, '42'),
 ('inf-14-s4', 'a = []', 'NO'),
 ('inf-14-s4', 'a = [7]', 'NO'),
 ('inf-14-s4', 'a = [7, 7]', '14'),
 ('inf-14-s4', 'a = [0, 0]', '0'),
 ('inf-14-s4', 'a = [-7, -14]', '-21'),
 ('inf-14-s4', 'a = [1, 1]', 'NO'),
]


def run_case(segments, case):
    sid, first_line, expected = case
    code = segments[sid]['formula_or_code']
    if first_line is not None:
        code = first_line + '\n' + code.split('\n', 1)[1]
    result = subprocess.run([sys.executable, '-I', '-S', '-c', code],
                            capture_output=True, text=True, timeout=3)
    observed = result.stdout.strip()
    return dict(segment_id=sid, input_override=first_line, expected=expected,
                observed=observed, returncode=result.returncode, stderr=result.stderr,
                ok=result.returncode == 0 and observed == expected)
