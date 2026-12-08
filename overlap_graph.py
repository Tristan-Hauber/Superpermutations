"""Build the capped overlap graph directly, without a dense pair table."""
from itertools import permutations
from operator import itemgetter


def arc_templates(order, cap, *, proper_only=False):
    """Yield (position map, minimum overlap cost) for the canonical source.

    A proper transition has no intervening permutation window. For a
    shift of k letters from the identity, a window at shift i < k is a
    permutation exactly when the i appended symbols are {0, ..., i-1}.
    """
    identity = tuple(range(order))
    seen = {identity}
    for shift in range(1, min(cap, order) + 1):
        for tail in permutations(identity[:shift]):
            target = identity[shift:] + tail
            if target in seen:
                continue
            seen.add(target)
            if proper_only:
                used = 0
                for count, symbol in enumerate(tail[:-1], 1):
                    used |= 1 << symbol
                    if used == (1 << count) - 1:
                        break
                else:
                    yield target, shift
            else:
                yield target, shift


def overlap_costs(destinations, order, cap, *, proper_only=False):
    """Build arcs from one row template and a complete permutation set.

    Relabeling symbols preserves overlap and intermediate windows. The
    dummy node is added separately and is never a candidate intermediate
    permutation. Restricting to proper arcs is not a proof of optimality
    for a Hamiltonian-path model that forbids revisiting permutations.
    """
    lookup = {word: i for i, word in destinations.items() if i}
    templates = [(itemgetter(*target), cost)
                 for target, cost in arc_templates(order, cap, proper_only=proper_only)]
    result = {(0, i): order for i in destinations if i}
    for source, word in destinations.items():
        if not source:
            continue
        result[source, 0] = 0
        row = [(lookup[relabel(word)], cost) for relabel, cost in templates]
        for target, cost in sorted(row):
            result[source, target] = cost
    return result


def adjacency(costs, vertices):
    outgoing = {i: [] for i in vertices}
    incoming = {i: [] for i in vertices}
    for source, target in costs:
        outgoing[source].append(target)
        incoming[target].append(source)
    return outgoing, incoming


def improper_edges(costs, outgoing):
    """Replicate the legacy two-hop filter; not an optimality certificate."""
    return {
        (i, j) for (i, j), direct in costs.items()
        if any(costs[i, k] + costs[k, j] <= direct
               for k in outgoing[i] if (k, j) in costs)
    }


def cycles(edges):
    """Decompose a cycle cover. Fail rather than loop on a malformed cover."""
    successor = {}
    for a, b in edges:
        if a in successor:
            raise ValueError("cycle cover has multiple successors")
        successor[a] = b
    seen = set()
    result = []
    for seed in sorted(successor):
        if seed in seen:
            continue
        tour = []
        a = seed
        while a not in seen:
            if a not in successor:
                raise ValueError("cycle cover has a missing successor")
            seen.add(a)
            b = successor[a]
            tour.append((a, b))
            a = b
        if a != seed:
            raise ValueError("cycle cover does not close at its start")
        result.append(tour)
    return result


def strongly_connected(outgoing, incoming):
    """Iterative Kosaraju DFS, safe even for a 5,041-vertex order-7 tour."""
    seen, finishing = set(), []
    for seed in outgoing:
        if seed in seen:
            continue
        seen.add(seed)
        stack = [(seed, iter(outgoing[seed]))]
        while stack:
            vertex, neighbors = stack[-1]
            other = next(neighbors, None)
            if other is None:
                finishing.append(vertex)
                stack.pop()
            elif other not in seen:
                seen.add(other)
                stack.append((other, iter(outgoing[other])))
    seen.clear()
    result = []
    for seed in reversed(finishing):
        if seed in seen:
            continue
        seen.add(seed)
        component, stack = [], [seed]
        while stack:
            vertex = stack.pop()
            component.append(vertex)
            for other in incoming[vertex]:
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        result.append(component)
    return result
