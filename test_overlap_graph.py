from itertools import permutations
import unittest

from overlap_graph import adjacency, cycles, improper_edges, overlap_costs, strongly_connected


def dense_reference(vertices, order, cap):
    result = {}
    for i, source in vertices.items():
        for j, target in vertices.items():
            if i == j:
                continue
            if not i:
                result[i, j] = order
            elif not j:
                result[i, j] = 0
            else:
                cost = next(k for k in range(1, order + 1)
                            if source[k:] == target[:order-k])
                if cost <= cap:
                    result[i, j] = cost
    return result


class OverlapGraphTest(unittest.TestCase):
    def test_against_dense_reference(self):
        for order in (3, 4, 5):
            vertices = {0: 0, **dict(enumerate(permutations(range(order)), 1))}
            for cap in range(1, order + 1):
                with self.subTest(order=order, cap=cap):
                    expected = dense_reference(vertices, order, cap)
                    costs = overlap_costs(vertices, order, cap)
                    self.assertEqual(list(costs.items()), list(expected.items()))
                    outgoing, incoming = adjacency(costs, vertices)
                    self.assertEqual({(i, j) for i in outgoing for j in outgoing[i]}, costs.keys())
                    self.assertEqual({(i, j) for j in incoming for i in incoming[j]}, costs.keys())
                    self.assertEqual(improper_edges(costs, outgoing), {
                        (i, j) for (i, j), cost in expected.items()
                        if any((i, k) in expected and (k, j) in expected
                               and expected[i, k] + expected[k, j] <= cost
                               for k in vertices)
                    })


    def test_proper_templates_against_real_two_hop_oracle(self):
        for order in (3, 4, 5):
            vertices = {0: 0, **dict(enumerate(permutations(range(order)), 1))}
            dense = dense_reference(vertices, order, order)
            proper = {edge: weight for edge, weight in dense.items()
                      if 0 in edge or not any(
                          (edge[0], k) in dense and (k, edge[1]) in dense
                          and dense[edge[0], k] + dense[k, edge[1]] == weight
                          for k in vertices if k != 0)}
            for cap in range(1, order + 1):
                with self.subTest(order=order, cap=cap):
                    expected = {edge: weight for edge, weight in proper.items()
                                if 0 in edge or weight <= cap}
                    result = overlap_costs(vertices, order, cap, proper_only=True)
                    self.assertEqual(list(result.items()), list(expected.items()))

    def test_dummy_does_not_prune_proper_full_cost_edges(self):
        vertices = {0: 0, **dict(enumerate(permutations(range(4)), 1))}
        costs = overlap_costs(vertices, 4, 4, proper_only=True)
        full_cost = {(i, j) for (i, j), w in costs.items() if i and j and w == 4}
        self.assertEqual(len(full_cost), 96)

    def test_order_seven_length_tour_does_not_recurse(self):
        count = 5041
        edges = [(i, (i + 1) % count) for i in range(count)]
        self.assertEqual(cycles(edges), [edges])
        outgoing, incoming = adjacency(edges, range(count))
        self.assertEqual(list(map(len, strongly_connected(outgoing, incoming))), [count])

    def test_disconnected_and_malformed_covers(self):
        edges = [(0, 1), (1, 0), (2, 3), (3, 2)]
        self.assertEqual(cycles(reversed(edges)), [edges[:2], edges[2:]])
        with self.assertRaises(ValueError):
            cycles([(0, 1)])
        outgoing, incoming = adjacency(edges + [(1, 2)], range(5))
        result = {frozenset(c) for c in strongly_connected(outgoing, incoming)}
        self.assertEqual(result, {frozenset((0, 1)), frozenset((2, 3)), frozenset((4,))})


if __name__ == "__main__":
    unittest.main()
