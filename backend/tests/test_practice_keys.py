"""Cross-check the 52 versioned skill families without reading their answer in the solver."""
import itertools
import math
import re
from fractions import Fraction

from app.seed import TOPICS_SEED
from app.skill_bank import archived_variants


def expected(n, prompts):
    k = 2 + n % 4
    x = range(-80, 201)
    # Evaluate equations and constraints directly instead of reconstructing the generator key.
    yield "math", [
        min(i for i in x if i*i-(2*n+4)*i+(n+1)*(n+3) == 0),
        min(x, key=lambda i: i*i-2*n*i+n+3),
        next(i for i in x if i>n and math.log2(i-n)==k),
        math.isqrt((5*n)**2-(3*n)**2),
        Fraction(math.comb(n, 2), math.comb(4*n, 2))*4*(4*n-1),
        (n**2)*(3*k)//3,
        round(2*n*math.sin(math.radians(30+360*n))),
        sum(i*j for i,j in zip([n,-k],[n+3,n+1])),
        Fraction(2)/(Fraction(1,n)-Fraction(1,3*n)),
        next(i for i in x if i>=0 and i*i==k*k*n*n),
        next(i+n for i in x if (n+1)*i-n*k == i+n),
        len([i for i in x if 1 <= i < 2*n]),
        (22*n-10*n)+11*n-20*n,
        next(a for a in range(201) if (2*n)**2-4*a==0),
    ]
    yield "oge-math", [
        80*n*100//80,
        next(i for i in x if (n+1)*(i-k)==i+n*n-(n+1)*k),
        180-(180-90-n)-2*n,
        list(itertools.islice(itertools.count(n,k),9))[-1],
        100*(20-n)//20,
        max(i for i in x if k*i-n<k*n-n),
        ((n+k*(n+1))-n)//k,
        next(i for i in x if (2*n+2)*i==2*k*(n+1)),
        abs(2*n*(n+3-1))//2,
        sum([max(2*n,(180-2*n)/2)<90,(180-2*n)/2>80,True]),
        next(i for i in range(3,60) if Fraction(3*(n+2),i+2)+Fraction(3*(n-2),i-2)==6),
        next(i for i in x if i!=n and Fraction(i*i-n*n,i-n)==2*n+k),
    ]
    def winning(i):
        return max(i+1,i*2)>=2*n+1
    m = n*5+2
    for _ in range(2):
        m = int(bin(m)[2:]+str(bin(m).count("1")%2),2)
    line = prompts["inf-13"].split()[2]
    ways_zero, ways_one = 1, 0
    for _ in range(n):
        ways_zero, ways_one = 2*ways_zero, 2*ways_one+ways_zero
    yield "inf", [
        sum(range(k,k*(n+1),k)),
        int("102",next(i for i in range(3,36) if int("21",i)==2*n+1)),
        sum((not r[0] or r[1]) and r[2] for r in itertools.product((0,1), repeat=n)),
        16*n*128*((2**k-1).bit_length())//8,
        sum(range(2,2*n+1,2)),
        min(n+k,n+1+3,n+1+3),
        max(i for i in range(1,2*n+1) if not winning(i) and winning(i+1) and winning(2*i)),
        ways_one,
        next(a for a in range(1,256) if all(not (i&n) or (i&a) for i in range(256))),
        len("111"*n+"10"*k+"0"),m,
        sum(i%3==0 and i%6!=0 for i in range(n,10*n+1)),
        max(j-i for i in range(len(line)) for j in range(i+1,len(line)+1) if line[i:j].count("Б")<=1),
        sum(i<=n*(n+1)//2+k-2 for i in itertools.accumulate(range(1,n+5))),
    ]
    text = prompts["oge-inf-1"].split("«")[1].split("»")[0]
    v = n
    while v<10*n:
        v=2*v+1
    parts = re.findall(r"`([^`]+)`",prompts["oge-inf-6"])
    url = f"https://node{n}.example/f{k}.txt"
    key = next("".join(str(j+1) for j in perm) for perm in itertools.permutations(range(6))
               if "".join(parts[j] for j in perm)==url)
    bits = re.search(r"[01]{4,}",prompts["oge-inf-8"])[0]
    blocks = re.findall("0|10|11",bits)
    assert "".join(blocks)==bits
    cells = {(i,0) for i in range(n)} | {(n-1,j) for j in range(k)} | {(i,k-1) for i in range(n)}
    yield "oge-inf", [
        (len(text)-len("берег, маяк"))*(2 if "16 бит" in prompts["oge-inf-1"] else 1),
        min(i for i in x if not i<=n and i<n+6 and i%2==0),
        v,min(n+k,n+1+3,n+2+3,n+1+2+k),
        next(i for i in range(1,30) if 2*(k+i)+i==2*k+3*n),
        key,10*n+8*n-15*n,blocks.count("10"),
        sum(bool(re.fullmatch(r"t.5[.]csv",f"t{i}.csv")) for i in range(1,10*n+6)),
        (n+1)*2+n,
        sum(i for i in map(int,re.findall(r"[0-9]+",prompts["oge-inf-11"])) if i>n and not i%2),
        len(cells),
    ]


def test_independent_archived_keys():
    rows = {(r["topic_id"], r["seed_value"]):r for topic in TOPICS_SEED for r in archived_variants(topic)}
    checked = set()
    for n in range(3,15):
        prompts = {t:r["statement_md"] for (t,s),r in rows.items() if s==n}
        for prefix, keys in expected(n,prompts):
            for i, key in enumerate(keys,1):
                ref = (f"{prefix}-{i}",n)
                assert rows[ref]["answer"]==str(key), ref
                checked.add(ref)
    assert checked == rows.keys()
