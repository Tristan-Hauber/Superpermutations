"""Verify that six-symbol overlap is exact for the pinned 16-trail fixture."""
from pathlib import Path
from math import factorial

b = Path("base.txt").read_text().strip()
rows = [line.split() for line in Path("base.tsv").read_text().splitlines()]
rings = [b[int(start):int(start)+int(length)] for _, _, length, start in rows]
assert len(rings) == 16

def segment(r, p, length):
    return "".join(r[(p+k) % len(r)] for k in range(length))

permutations, cuts = [], []
for r in rings:
    assert len(r) >= 8 and set(r) <= set("01234567")
    valid = [i for i in range(len(r)) if len(set(segment(r, i, 8))) == 8]
    assert valid
    permutations.append({segment(r, p, 8) for p in valid})
    choices = [(p, p-(valid[i-1] if i else valid[-1]-len(r)))
               for i,p in enumerate(valid)]
    assert all(1 <= g <= 3 for _,g in choices)
    cuts.append(choices)
union = set().union(*permutations)
assert len(union) == factorial(8)
assert sum(map(len, permutations)) == len(union), "cross-trail shared permutation"
print("Distinct cyclic permutation sets partition all", len(union), "permutations")
for k in (5,6,7):
    pre = [{segment(r,p,k) for p,_ in c} for r,c in zip(rings,cuts)]
    suf = [{segment(r,p+8-g-k,k) for p,g in c} for r,c in zip(rings,cuts)]
    matches = [len(suf[i] & pre[j]) for i in range(16) for j in range(16) if i!=j]
    print(k, "overlap:", sum(bool(x) for x in matches), "ordered pairs;",
          sum(matches), "distinct matching keys counted across pairs")
    if k == 7:
        assert not any(matches), "seven-symbol join is possible"
    if k == 6:
        assert any(matches), "expected six-symbol joins"
print("All overlaps between permitted distinct trails are <= 6.")
