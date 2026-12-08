"""Build the capped overlap graph directly, without a dense pair table."""
from itertools import permutations


def overlap_costs(destinations, order, cap):
    """Match the original costs, including the dummy node 0."""
    lookup = {word: i for i, word in destinations.items() if i}
    result = {(0, i): order for i in destinations if i}
    for source, word in destinations.items():
        if not source:
            continue
        result[source, 0] = 0
        successors = {}
        for cost in range(1, cap + 1):
            suffix = word[cost:]
            for tail in permutations(word[:cost]):
                target = lookup[suffix + tail]
                if target != source:
                    successors.setdefault(target, cost)
        for target in sorted(successors):
            result[source, target] = successors[target]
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
