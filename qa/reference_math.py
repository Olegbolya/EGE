"""Small independent finite reference solvers for the lecture review.

These routines consume only hand-reviewed developer test fixtures. They are NOT
an untrusted-code sandbox or a production answer generator.
"""
from collections import deque
from fractions import Fraction
from functools import lru_cache
from itertools import product, combinations
from math import sqrt, ceil, floor, factorial, comb, prod, lcm, log, sin, cos, pi
from statistics import median
from fnmatch import fnmatchcase
from ipaddress import IPv4Address
import ast
import re


def roots(a, b, c):
    if not a:
        raise ValueError('Not a quadratic')
    d = b*b - 4*a*c
    if d < 0:
        return []
    return sorted(set([(-b-sqrt(d))/(2*a), (-b+sqrt(d))/(2*a)]))


def logbase(n, base):
    x = log(n, base)
    return round(x) if abs(x-round(x)) < 1e-10 else x


def sin_deg(x):
    return sin(x*pi/180)


def cos_deg(x):
    return cos(x*pi/180)


def series_points(offset, period, lo, hi):
    o, p, left, right = map(Fraction, (offset, period, lo, hi))
    if p <= 0 or left > right:
        raise ValueError('Bad root series interval')
    return [o+p*k for k in range(ceil((left-o)/p), floor((right-o)/p)+1)]


def base_digits(n, base):
    if n < 0 or not 2 <= base <= 36:
        raise ValueError('Expected nonnegative integer and base 2..36')
    if n == 0:
        return '0'
    digits = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    out = ''
    while n:
        n, d = divmod(n, base)
        out = digits[d] + out
    return out


def loop_multiply(start, factor, bound, inclusive=False):
    n = start
    for _ in range(1000):
        if not (n <= bound if inclusive else n < bound):
            return n
        n *= factor
    raise ValueError('Non-terminating fixture')


def rewrite_eights(n):
    text = '8'*n
    while '888' in text or '222' in text:
        text = text.replace('888', '2', 1) if '888' in text else text.replace('222', '8', 1)
    return text


def fibonacci(n):
    a, b = 1, 1
    for _ in range(1, n):
        a, b = b, a+b
    return a


def paths(start, target, add, mul, bad=None):
    @lru_cache(None)
    def f(n):
        if n == bad or n > target:
            return 0
        if n == target:
            return 1
        return f(n+add) + f(n*mul)
    return f(start)


def recurrence(initial, step, target_index, start_index):
    values = list(initial)
    for i in range(start_index+len(values), target_index+1):
        values.append(step(values, i))
    return values[target_index-start_index]


def shortest(edges, start, end):
    # All fixtures list forward arcs. They also give the same minimum for the
    # undirected-road examples, with no needed reverse edge.
    links = [(s[0], s[1], int(s[2:])) for s in edges.split()]
    nodes = set(x for a,b,w in links for x in (a,b))
    dist = {x: float('inf') for x in nodes}
    dist[start] = 0
    for _ in nodes:
        for a,b,w in links:
            dist[b] = min(dist[b], dist[a]+w)
    if dist[end] == float('inf'):
        raise ValueError('Unreachable fixture')
    return dist[end]


def graph_paths(edges, start, end, bad=None):
    graph = dict(s.split(':') for s in edges.split())
    @lru_cache(None)
    def count(n):
        if n == bad:
            return 0
        if n == end:
            return 1
        return sum(count(v) for v in graph.get(n, ''))
    return count(start)


def game(s, target, add, mul):
    @lru_cache(None)
    def g(n):
        if n >= target:
            return 0
        nxt = [g(n+add), g(n*mul)]
        if 0 in nxt: return 1
        if all(x == 1 for x in nxt): return -1
        if -1 in nxt: return 2
        if all(x in (1, 2) for x in nxt): return -2
        return 99  # outside the explicitly checked two-move horizon
    return g(s)


def two_heap_bad_first(first, target):
    def moves(a,b):
        return [(a+1,b),(a*2,b),(a,b+1),(a,b*2)]
    return min(s for s in range(1,target-first)
               if any(a+b < target and any(c+d >= target for c,d in moves(a,b))
                      for a,b in moves(first,s)))


def prefix_free(words):
    return len(set(words)) == len(words) and all(
        not b.startswith(a) for i,a in enumerate(words) for j,b in enumerate(words) if i != j)


def shortest_code(occupied):
    for width in range(1, 12):
        for tup in product('01', repeat=width):
            s = ''.join(tup)
            if prefix_free(occupied+[s]):
                return s
    raise ValueError('No code found in finite fixture bound')


def optimal_two_codes(occupied, freq1, freq2):
    # Exhaustive independent search; small fixture bound, not a heuristic.
    candidates = [''.join(t) for w in range(1,8) for t in product('01',repeat=w)
                  if prefix_free(occupied+[''.join(t)])]
    return min(len(a)*freq1+len(b)*freq2 for a in candidates for b in candidates
               if prefix_free(occupied+[a,b]))


def append_parity(n, repetitions):
    s = bin(n)[2:]
    for _ in range(repetitions):
        s += str(s.count('1') % 2)
    return int(s, 2)


def divisors(n):
    return [d for d in range(2,n) if n%d == 0]


def is_prime(n):
    return n >= 2 and not any(n%d == 0 for d in range(2, int(sqrt(n))+1))


def adjacent_pairs(items, modulus):
    return sum((a+b)%modulus == 0 for a,b in zip(items,items[1:]))


def max_run(s, char):
    best = cur = 0
    for c in s:
        cur = cur+1 if c == char else 0
        best = max(best,cur)
    return best


def longest_without(s, forbidden):
    return max([0]+[j-i for i in range(len(s)) for j in range(i+1,len(s)+1)
                    if forbidden not in s[i:j]])


def overlapping(s, sub):
    return sum(s.startswith(sub,i) for i in range(len(s)))


def max_allowed(s, alphabet):
    return max([0]+[j-i for i in range(len(s)) for j in range(i+1,len(s)+1)
                    if all(c in alphabet for c in s[i:j])])


def max_files(sizes, cap):
    return max(k for k in range(len(sizes)+1)
               if any(sum(c) <= cap for c in combinations(sizes,k)))


def max_intervals(intervals):
    def valid(rows):
        rows = sorted(rows)
        return all(a[1] <= b[0] for a,b in zip(rows,rows[1:]))
    return max(k for k in range(len(intervals)+1)
               if any(valid(rows) for rows in combinations(intervals,k)))


def pair_count(items, modulus):
    return sum((a+b)%modulus == 0 for a,b in combinations(items,2))


def max_pair_sum(items, modulus):
    return max(a+b for a,b in combinations(items,2) if (a+b)%modulus == 0)


def min_commands(start, target, add, mul):
    dist = {start: 0}
    queue = deque([start])
    while queue:
        n = queue.popleft()
        if n == target:
            return dist[n]
        for k in (n+add, n*mul):
            if k <= target and k not in dist:
                dist[k] = dist[n]+1
                queue.append(k)
    raise ValueError('Unreachable target')


def valid_ipv4(text):
    try:
        IPv4Address(text)
        return True
    except ValueError:
        return False


def decode_unique(bits, codes):
    @lru_cache(None)
    def decode(offset):
        if offset == len(bits):
            return ('',)
        return tuple(letter+rest for letter,code in codes.items()
                     if bits.startswith(code,offset) for rest in decode(offset+len(code)))
    solutions = decode(0)
    if len(solutions) != 1:
        raise ValueError(f'Expected unique decoding, found {solutions}')
    return solutions[0]


def translate_formula(formula, origin, target):
    def col(s):
        n = 0
        for c in s: n = n*26+ord(c)-64
        return n
    def letters(n):
        s = ''
        while n:
            n,r = divmod(n-1,26); s = chr(65+r)+s
        return s
    def cell(s):
        m = re.fullmatch(r'([A-Z]+)([1-9][0-9]*)',s)
        return col(m[1]), int(m[2])
    a,b = cell(origin); c,d = cell(target)
    def shift(m):
        ca,cs,ra,rs = m.groups()
        cn = col(cs)+(0 if ca else c-a)
        rn = int(rs)+(0 if ra else d-b)
        if cn < 1 or rn < 1: raise ValueError('Invalid shifted reference')
        return ca+letters(cn)+ra+str(rn)
    return re.sub(r'(\$?)([A-Z]+)(\$?)([1-9][0-9]*)',shift,formula)


def robot_trace(commands):
    x = y = 0; visited = {(x,y)}
    for direction,n in commands:
        dx,dy = {'R':(1,0),'L':(-1,0),'D':(0,1),'U':(0,-1)}[direction]
        for _ in range(n):
            x+=dx; y+=dy; visited.add((x,y))
    return visited


# Developer-controlled local reference expressions only. Deny imports, dunder
# access and arbitrary attribute/call lookup. This is NOT a security sandbox.
_ALLOWED_METHODS = {'count','replace','split','encode'}
_FUNCTIONS = {k:v for k,v in globals().copy().items()
              if callable(v) and not k.startswith('_') and k not in ('lru_cache','deque','IPv4Address')}
_FUNCTIONS.update({f.__name__:f for f in (abs,all,any,bin,bool,chr,int,len,list,map,max,min,range,round,set,sorted,str,sum,tuple,zip)})


def calculate(expression):
    tree = ast.parse(expression, mode='eval')
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id.startswith('_'):
            raise ValueError('Private names not permitted in fixtures')
        if isinstance(node, ast.Attribute) and node.attr not in _ALLOWED_METHODS:
            raise ValueError('Unreviewed attribute in fixture')
        if isinstance(node, (ast.NamedExpr,ast.Await,ast.Yield,ast.YieldFrom)):
            raise ValueError('Unsupported fixture syntax')
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id not in _FUNCTIONS:
            raise ValueError(f'Unreviewed function: {node.func.id}')
    return eval(compile(tree, '<reviewed-lecture-reference>', 'eval'), {'__builtins__':{}, **_FUNCTIONS})


def answer_text(value):
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (list, tuple, set)):
        return '; '.join(answer_text(x) for x in value)
    if isinstance(value, Fraction):
        return str(value.numerator) if value.denominator == 1 else str(value)
    if isinstance(value, float):
        if abs(value-round(value)) < 1e-9:
            return str(round(value))
        return format(value, '.12g')
    return str(value)
