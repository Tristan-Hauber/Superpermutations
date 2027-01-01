"""Experimental residual overlap lower bound; not wired into the Gurobi model.

For an endpoint and distinct required permutations, any completion induces an
ordered sequence of first visits; direct minimum positive overlap shifts are
no greater than the actual distances. For each threshold k, a path must spend
an edge of weight > k entering each source SCC other than the initial vertex.
Its cheap edges also form a bipartite matching (unique source and target).
Taking the stronger of these counts at each k and adding them is admissible
because each integer edge weight equals 1 + the number of thresholds it exceeds.
The argument allows repetitions of already visited permutations in the word.

This is an occupancy-sensitive residual relaxation, not Cesur's disjoint-row
repricing, and cannot establish the full order-8 bound by itself. Intended for\nsmall residual panels: dense reachability and recursive matching are not suitable\nfor a full factorial-sized graph. Benchmark n>=5 draws residual fixtures from\na fixed random 100-permutation pool; these are not representative of incumbent\nneighborhoods. Run: python3 experiments/residual_overlap_bound.py
"""
from itertools import permutations
from functools import lru_cache
from time import perf_counter


def overlap_cost(a, b):
    return next(d for d in range(1, len(a)+1) if a[d:] == b[:-d])


def threshold_bound(endpoint, required):
    """Lower bound on additional letters. Equal-length distinct permutations."""
    v = (endpoint, *required)
    if not required:
        return 0
    if len(set(v)) != len(v) or not endpoint or any(
        len(x) != len(endpoint) or set(x) != set(endpoint) for x in v
    ) or len(set(endpoint)) != len(endpoint):
        raise ValueError("expected distinct permutations of one nonempty alphabet")
    w = [[overlap_cost(a,b) for b in v] for a in v]
    m = len(v)
    lb = m - 1
    for k in range(1, len(endpoint)):
        adj = [[j for j in range(1,m) if i != j and w[i][j] <= k]
               for i in range(m)]
        reach = [sum(1 << j for j in row) | (1 << i) for i,row in enumerate(adj)]
        for a in range(m):
            for i in range(m):
                if reach[i] & (1 << a):
                    reach[i] |= reach[a]
        # SCCs are mutual-reachability classes. Count only non-root classes
        # with no incoming edge from another class.
        unseen = set(range(1,m))
        sources = 0
        while unseen:
            i = min(unseen)
            group = [j for j in unseen if reach[i] & (1 << j) and reach[j] & (1 << i)]
            mask = sum(1 << j for j in group)
            if not any(reach[j] & mask for j in range(m) if j not in group):
                sources += 1
            unseen.difference_update(group)
        match = [-1]*m
        def augment(i, seen):
            for j in adj[i]:
                if j not in seen:
                    seen.add(j)
                    if match[j] < 0 or augment(match[j], seen):
                        match[j] = i
                        return True
            return False
        count = sum(augment(i,set()) for i in range(m))
        lb += max(sources,m-1-count)
    return lb


def simple_bound(p, u):
    if not u:
        return 0
    # rotation components joined by weight-one edges, with one free initial run
    remaining = set(u)
    components = 0
    while remaining:
        components += 1
        x = next(iter(remaining))
        remaining.remove(x)
        for step in (1,-1):
            y = x[step:] + x[:step]
            while y in remaining:
                remaining.remove(y)
                y = y[step:] + y[:step]
    rot = len(u) + components - (p[1:]+p[:1] in u)
    inc = sum(min(overlap_cost(w,v) for w in (p,*u) if w!=v) for v in u)
    outs = sorted(min((overlap_cost(v,w) for w in u if w!=v),default=float('inf')) for v in u)
    out = min(overlap_cost(p,w) for w in u) + sum(outs[:-1])
    return max(rot,inc,out)


def exact(p,u):
    """Independent exact DP, using direct overlap tests, not the cut."""
    def cost(a,b):
        return len(a)-max(i for i in range(len(a)) if a[len(a)-i:]==b[:i])
    @lru_cache(None)
    def rec(q, rem):
        return min((cost(q,v)+rec(v,tuple(x for x in rem if x!=v)) for v in rem),default=0)
    return rec(p,tuple(u))


def search(p,u,budget,enhance):
    nodes = 0
    def dfs(q,rem,left):
        nonlocal nodes
        nodes += 1
        if not rem:
            return left >= 0
        if simple_bound(q,rem)>left or (enhance and threshold_bound(q,rem)>left):
            return False
        return any(dfs(x,tuple(y for y in rem if y!=x),left-overlap_cost(q,x))
                   for x in sorted(rem,key=lambda v:overlap_cost(q,v)))
    return dfs(p,u,budget),nodes


def fixtures(n):
    p = [''.join(x) for x in permutations(map(str,range(n)))]
    if n==3:
        return [(v,tuple(x for j,x in enumerate(p) if mask>>j&1))
                for i,v in enumerate(p) for mask in range(1<<len(p)) if not mask>>i&1]
    def rng(seed):
        while True:
            seed = (seed*1664525+1013904223)&0xffffffff
            yield seed / 2**32
    if n>4:
        g=rng(20270101+n)
        pool=[]
        while len(pool)<min(100,len(p)):
            v=p[int(next(g)*len(p))]
            if v not in pool:
                pool.append(v)
        p=pool
    g=rng(20270101)
    states=[]
    for _ in range(1200):
        v=p[int(next(g)*len(p))]
        k=1+int(next(g)*9)
        u=set()
        while len(u)<k:
            w=p[int(next(g)*len(p))]
            if w!=v: u.add(w)
        states.append((v,tuple(sorted(u,key=p.index))))
    return list(dict.fromkeys(states))


def literal_word_cost(p,u):
    """Breadth-first over letter append operations; revisits allowed."""
    from collections import deque
    wanted={x:i for i,x in enumerate(u)}
    full=(1<<len(u))-1
    todo=deque([(p,0,0)])
    seen={(p,0)}
    while todo:
        suffix,mask,d=todo.popleft()
        if mask==full:
            return d
        for a in p:
            q=suffix[1:]+a
            nxt=mask | (1<<wanted[q] if q in wanted else 0)
            if (q,nxt) not in seen:
                seen.add((q,nxt))
                todo.append((q,nxt,d+1))


def benchmark():
    for n in range(3,9):
        cases=fixtures(n)
        t=perf_counter()
        e=[exact(p,u) for p,u in cases]
        et=perf_counter()-t
        t=perf_counter()
        b=[simple_bound(p,u) for p,u in cases]
        bt=perf_counter()-t
        t=perf_counter()
        c=[threshold_bound(p,u) for p,u in cases]
        ct=perf_counter()-t
        d=[max(x,y) for x,y in zip(b,c)]
        assert all(x<=z and y<=z for x,y,z in zip(b,c,e))
        if n==3:
            assert all(literal_word_cost(p,u)==z for (p,u),z in zip(cases,e))
        jobs=[(p,u,v-1) for (p,u),v in zip(cases,e) if len(u)>=7][:200]
        results=[]
        for mode in (False,True):
            t=perf_counter()
            rr=[search(*job,mode) for job in jobs]
            elapsed=perf_counter()-t
            assert not any(ok for ok,_ in rr)
            results.append((sum(nodes for _,nodes in rr),round(elapsed,4)))
        print(n,len(cases),sum(x>y for x,y in zip(d,b)),
              sum(x==z for x,z in zip(b,e)),sum(x==z for x,z in zip(d,e)),
              "seconds exact/simple/cut",round(et,4),round(bt,4),round(ct,4),
              "negative queries",len(jobs),results,flush=True)
    assert threshold_bound("40213",("01342","42301","21304","03124","01423","01324","20143","10324"))==31


if __name__ == "__main__":
    benchmark()
