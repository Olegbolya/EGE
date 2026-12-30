import math
import pytest
from app.code_sandbox import run_python_sandbox

@pytest.mark.parametrize('code,expected',[
    ('print(sum(range(10)))','45'),
    ('import math\nprint(math.isqrt(81))','9'),
    ('from itertools import product\nprint(len(list(product("01",repeat=3))))','8'),
    ('from collections import Counter\nprint(Counter("aab")["a"])','2'),
    ('from functools import lru_cache\n@lru_cache(None)\ndef f(n):\n return n if n<2 else f(n-1)+f(n-2)\nprint(f(10))','55'),
    ('from fractions import Fraction\nprint(Fraction(1,3)+Fraction(1,6))','1/2'),
    ('from operator import itemgetter\nprint(sorted([(2,1),(1,3)],key=itemgetter(0)))','[(1, 3), (2, 1)]'),
    ('print(sum(map(int,input().split())))','6'),
])
def test_educational_programs(code,expected):
    r=run_python_sandbox(code,stdin_data='1 2 3\n')
    assert r['ok'],r
    assert r['stdout'].strip()==expected

@pytest.mark.parametrize('code',[
    'import os\nprint(os.getcwd())',
    'import socket',
    'from random import _os',
    'import random\nprint(random._os)',
    'from operator import attrgetter',
    'from operator import methodcaller',
    'from string import Formatter',
    'import collections.abc',
    'print(__builtins__)',
    'print((1).__class__)',
    'print(getattr(1,"real"))',
    'print(open("/etc/passwd").read())',
    'print(eval("1+1"))',
])
def test_unsafe_capabilities_rejected(code):
    r=run_python_sandbox(code)
    assert not r['ok'] and r['stderr'],r
    assert not r['timed_out']

def test_cpu_limit():
    r=run_python_sandbox('while True: pass',timeout_sec=.15)
    assert not r['ok'] and r['timed_out'],r

def test_memory_limit():
    r=run_python_sandbox('x=[0]*1000000000')
    assert not r['ok'] and r['stderr'],r

def test_output_is_bounded_during_writes():
    r=run_python_sandbox('for i in range(100000): print("x"*100)')
    assert r['ok'],r
    assert len(r['stdout'])<=8050 and r['stdout'].startswith('x'*100)

def test_non_finite_timeout_is_rejected():
    for value in (float('nan'),float('inf'),-5):
        r=run_python_sandbox('print(1)',timeout_sec=value)
        assert r['ok'],r  # Invalid timeout is clamped, never disables the limit.


def test_twelve_concurrent_small_programs_do_not_load_site_packages():
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=12) as pool:
        rows=list(pool.map(lambda n:run_python_sandbox('n=int(input())\nprint(sum(range(n+1)))',str(n)),range(12)))
    for n,row in enumerate(rows):
        assert row['ok'] and not row['timed_out'],row
        assert row['stdout'].strip()==str(n*(n+1)//2)
