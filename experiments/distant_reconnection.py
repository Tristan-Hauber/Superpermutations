"""Search distant five- or seven-cut reconnections without a TSP solver.

On a selected odd cycle of cut-to-cut assignments, keep every permutation
window occurrence, as well as the intervening letters inside each block.
Rebuild one path from the unchanged prefix to the unchanged suffix. The
cuts may be far apart, and new bridges can cross rotation-run boundaries.
"""
from argparse import ArgumentParser
from dataclasses import dataclass
from functools import lru_cache
from itertools import permutations
from math import factorial
from pathlib import Path
from time import monotonic


@dataclass(frozen=True)
class Route:
    word: str
    order: int
    starts: tuple
    windows: tuple


def trace(word, order):
    symbols = set(word)
    if not 2 <= order <= 8 or len(symbols) != order:
        raise ValueError("expected a compact word with exactly 2–8 distinct symbols")
    matches = [(i, word[i:i + order]) for i in range(len(word) - order + 1)
               if len(set(word[i:i + order])) == order]
    if len({p for _, p in matches}) != factorial(order):
        raise ValueError("input is missing permutations")
    return Route(word, order, tuple(i for i, _ in matches), tuple(p for _, p in matches))


def cover_check(word, alphabet):
    """Independent direct coverage check; do not trust route score or tracing."""
    target = set(map("".join, permutations(alphabet)))
    n = len(alphabet)
    for i in range(len(word) - n + 1):
        target.discard(word[i:i + n])
    return not target


def stitch_order(cycle):
    """Give the path of cuts, or None when the bridges leave detached blocks."""
    cuts = sorted(cycle)
    bridge = dict(zip(cycle, cycle[1:] + cycle[:1]))
    next_cut = dict(zip(cuts, cuts[1:]))
    cut = cuts[0]
    seen = set()
    path = []
    while cut not in seen:
        seen.add(cut)
        head = bridge[cut]
        path.append((cut, head))
        if head == cuts[-1]:
            return path if len(path) == len(cuts) else None
        cut = next_cut[head]
    return None


def overlap_cost(a, b):
    return next(d for d in range(len(a) + 1) if a[d:] == b[:len(b) - d])


def stitch(route, wiring):
    lo, hi = min(a for a, _ in wiring), max(a for a, _ in wiring)
    nxt = dict(zip(sorted(a for a, _ in wiring), sorted(a for a, _ in wiring)[1:]))
    word, n, starts, p = route.word, route.order, route.starts, route.windows
    pieces = [word[:starts[lo - 1] + n]]
    for cut, head in wiring:
        d = overlap_cost(p[cut - 1], p[head])
        pieces.append(p[head][n - d:])
        if head == hi:
            pieces.append(word[starts[head] + n:])
        else:
            pieces.append(word[starts[head] + n:starts[nxt[head] - 1] + n])
    return ''.join(pieces)


def graph(route, cap, min_gap, separation):
    p, starts = route.windows, route.starts
    cuts = [i for i in range(1, len(p)) if starts[i] - starts[i - 1] >= min_gap]
    ids = {}
    for cut in cuts:
        ids.setdefault(p[cut], []).append(cut)

    @lru_cache(maxsize=None)
    def endings(s):
        return tuple(map(''.join, permutations(s)))

    adjacency = {}
    incoming = {cut: set() for cut in cuts}
    for cut in cuts:
        seen = set()
        a = p[cut - 1]
        old = starts[cut] - starts[cut - 1]
        row = {}
        for d in range(cap + 1):
            for end in endings(a[:d]):
                for other in ids.get(a[d:] + end, ()):
                    if other == cut or other in seen:
                        continue
                    seen.add(other)
                    if abs(starts[cut] - starts[other]) < separation:
                        continue
                    row[other] = d - old
                    incoming[other].add(cut)
        adjacency[cut] = row
    return adjacency, incoming


def repair_cuts(cuts, adjacency):
    """Exactly reorder the original blocks for a promising set of cuts."""
    cuts = tuple(sorted(cuts))
    full = (1 << (len(cuts) - 1)) - 1

    def cost(a, b):
        return 0 if a == b else adjacency[a].get(b)

    @lru_cache(maxsize=None)
    def solve(mask, tail):
        start = cuts[tail]
        if mask == full:
            value = cost(start, cuts[-1])
            return (value, ((start, cuts[-1]),)) if value is not None else None
        best = None
        for i in range(len(cuts) - 1):
            if mask & (1 << i):
                continue
            head = cuts[i]
            direct = cost(start, head)
            if direct is None:
                continue
            rest = solve(mask | (1 << i), i + 1)
            if rest is not None:
                value = direct + rest[0]
                if best is None or value < best[0]:
                    best = (value, ((start, head),) + rest[1])
        return best

    return solve(0, 0)


def scan(route, cap, min_gap, separation, timeout, cycle_size=5, tail_pruning=True, repair=False):
    begin = monotonic()
    adj, incoming = graph(route, cap, min_gap, separation)
    negative = sorted((a, b) for a, links in adj.items() for b, score in links.items() if score < 0)
    best = 0
    selected = None
    tested = examined = signed = connected = 0
    complete = True
    repaired_cuts = set()
    repair_improvements = 0
    def examine(path, score):
        nonlocal examined, signed, connected, best, selected, repair_improvements
        examined += 1
        if score >= 0:
            return
        cycle = tuple(path)
        edges = tuple(zip(cycle, cycle[1:] + cycle[:1]))
        if edges[0] != min(edge for edge in edges if adj[edge[0]][edge[1]] < 0):
            return
        positions = sorted(route.starts[i] for i in cycle)
        if any(y - x < separation for x, y in zip(positions, positions[1:])):
            return
        signed += 1
        wiring = stitch_order(cycle)
        if wiring is not None:
            connected += 1
            if score < best:
                best, selected = score, wiring

        key = tuple(sorted(cycle))
        if repair and key not in repaired_cuts:
            repaired_cuts.add(key)
            alternative = repair_cuts(key, adj)
            if alternative and alternative[0] < best:
                repair_improvements += 1
                best, selected = alternative

    @lru_cache(maxsize=4096)
    def closing_arcs(first, last):
        return tuple(sorted((adj[last][a] + adj[a][first], a)
                            for a in adj[last].keys() & incoming[first]))

    def extend(path, score):
        nonlocal tested
        first, last = path[0], path[-1]
        if len(path) == cycle_size - 1:
            if not tail_pruning:
                for a in adj[last].keys() & incoming[first]:
                    if a not in path:
                        tested += 1
                        examine(path + [a], score + adj[last][a] + adj[a][first])
                return
            suffix = closing_arcs(first, last)
            tested += len(suffix) - sum(a in adj[last] and a in incoming[first] for a in path)
            for val, a in suffix:
                if score + val >= 0:
                    break
                if a not in path:
                    examine(path + [a], score + val)
        else:
            for a, val in adj[last].items():
                if a not in path:
                    extend(path + [a], score + val)

    previous = None
    for a, b in negative:
        if timeout is not None and monotonic() - begin > timeout:
            complete = False
            break
        if a != previous:
            closing_arcs.cache_clear()
            previous = a
        extend([a, b], adj[a][b])
    result = stitch(route, selected) if selected else route.word
    if len(result) != len(route.word) + best or not cover_check(result, sorted(set(route.word))):
        raise RuntimeError("reconstruction disagrees with model or fails coverage")
    return result, dict(
        eligible_cuts=len(adj), directed_arcs=sum(map(len, adj.values())),
        negative_arcs=len(negative), joined_cycles=tested, examined_cycles=examined,
        unique_negative_cycles=signed, improving_paths=connected,
        repaired_supports=len(repaired_cuts), added_repair_incumbents=repair_improvements,
        saved=-best, wiring=selected, complete=complete, seconds=round(monotonic() - begin, 3),
    )


def main():
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path, help="text file containing the word")
    ap.add_argument("--order", type=int, required=True)
    ap.add_argument("--cap", type=int, default=4, help="maximum cost for each newly inserted bridge")
    ap.add_argument("--min-gap", type=int, default=2, help="minimum original gap to select a cut")
    ap.add_argument("--separation", type=int, default=14, help="minimum character distance between cuts")
    ap.add_argument("--seconds", type=float, default=30, help="per-pass soft timeout; 0 means no limit")
    ap.add_argument("--cycle-size", choices=(5, 7), type=int, default=5,
                    help="number of cuts in the single cyclic bridge assignment")
    ap.add_argument("--passes", type=int, default=1, help="retrace and search again after improvement")
    ap.add_argument("--repair", action="store_true",
                    help="also exactly reorder blocks on each promising cut support")
    ap.add_argument("--unpruned", action="store_true", help="do not skip nonnegative closing pairs")
    ap.add_argument("--output", type=Path, help="optional reconstructed word")
    args = ap.parse_args()
    if (not 0 <= args.cap <= args.order or args.min_gap < 1 or args.separation < 0
            or args.passes < 1 or args.seconds < 0):
        ap.error("require 0 <= cap <= order, positive gap/passes and non-negative separation/seconds")
    word = args.input.read_text().strip()
    count = len(trace(word, args.order).windows)
    print(f"input={args.input.name} length={len(word)} permutation_windows={count}", flush=True)
    for step in range(args.passes):
        out, stats = scan(trace(word, args.order), args.cap, args.min_gap,
                          args.separation, args.seconds or None, args.cycle_size, not args.unpruned, args.repair)
        print(f"pass={step + 1} length={len(out)} {stats}", flush=True)
        if out == word:
            break
        word = out
    if args.output:
        args.output.write_text(word + "\n")


if __name__ == "__main__":
    main()
