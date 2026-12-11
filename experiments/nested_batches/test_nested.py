"""Brute-force exact disjoint and nested selection on deterministic random move pools."""
import itertools,random,subprocess
rng=random.Random(5905)
def fits(a,b,pad,nested):
    if a[2]*30+12+pad < b[0]*30 or b[2]*30+12+pad < a[0]*30:
        return True
    if not nested:
        return False
    for x,y in ((a,b),(b,a)):
        if any(l*30+12+pad<y[0]*30 and y[2]*30+12+pad<r*30 for l,r in zip(x,x[1:])):
            return True
    return False
for t in range(120):
    pad=t%3*9
    moves=[(list(m),rng.randrange(1,5)) for m in
           rng.sample(list(itertools.combinations(range(12),3)),rng.randrange(1,13))]
    moves=[(m,g) for m,g in moves if all(x*30+12+pad<y*30 for x,y in zip(m,m[1:]))]
    s=''.join(' '.join(map(str,[g,*(v for i in m for v in (i*30,i*30+12)),1,1,1]))+'\n' for m,g in moves)
    for nested in [False,True]:
        q=subprocess.run(['./nested',str(pad)]+([] if nested else ['disjoint']),
                         input=s,text=True,capture_output=True,check=True)
        out=[list(map(int,r.split())) for r in q.stdout.splitlines()]
        selected=[[v//30 for v in row[1:7:2]] for row in out]
        assert all(fits(a,b,pad,nested) for a,b in itertools.combinations(selected,2))
        best=0
        for mask in range(1<<len(moves)):
            sub=[pair for i,pair in enumerate(moves) if mask&(1<<i)]
            if all(fits(a,b,pad,nested) for (a,_),(b,_) in itertools.combinations(sub,2)):
                best=max(best,sum(g for _,g in sub))
        assert sum(row[0] for row in out)==best,(t,nested)
print("240 exact objective checks against exhaustive subset enumeration passed")
