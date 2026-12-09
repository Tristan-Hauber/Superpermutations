import random
import unittest
from itertools import combinations, permutations

from distant_reconnection import cover_check, graph, overlap_cost, repair_cuts, scan, stitch, stitch_order, trace


def recursive_word(n):
    word = "1"
    for k in range(2, n + 1):
        out = ""
        for i in range(len(word) - k + 2):
            window = word[i:i + k - 1]
            if len(set(window)) != k - 1:
                continue
            piece = window + str(k) + window
            offset = max(j for j in range(k) if out.endswith(piece[:j]))
            out += piece[offset:]
        word = out
    return word


class ReconnectTest(unittest.TestCase):
    def test_gap_index_agrees_with_direct_overlaps(self):
        route = trace(recursive_word(4), 4)
        adjacency, incoming = graph(route, cap=2, min_gap=1, separation=2)
        for i, edges in adjacency.items():
            for j in adjacency:
                cost = overlap_cost(route.windows[i - 1], route.windows[j])
                if i != j and abs(route.starts[i] - route.starts[j]) >= 2 and cost <= 2:
                    self.assertEqual(edges[j], cost - route.starts[i] + route.starts[i - 1])
                    self.assertIn(i, incoming[j])
                else:
                    self.assertNotIn(j, edges)

    def test_search_matches_brute_force_for_all_order_three_cut_cycles(self):
        original = trace("123121321", 3)
        positive = 0
        for ordering in permutations(range(2, 6)):
            wiring = stitch_order((1,) + ordering)
            if wiring is None:
                continue
            word = stitch(original, wiring)
            route = trace(word, 3)
            out, info = scan(route, cap=3, min_gap=1, separation=0, timeout=None)
            unpruned, reference = scan(route, 3, 1, 0, None, tail_pruning=False)
            self.assertEqual(len(out), len(unpruned))
            self.assertEqual(info["joined_cycles"], reference["joined_cycles"])
            options = [word]
            for cuts in combinations(range(1, len(route.windows)), 5):
                for cycle in permutations(cuts[1:]):
                    wiring = stitch_order((cuts[0],) + cycle)
                    if wiring:
                        options.append(stitch(route, wiring))
            self.assertEqual(len(out), min(map(len, options)))
            self.assertTrue(cover_check(out, "123"))
            self.assertTrue(info["complete"])
            positive += len(out) < len(word)
        self.assertGreater(positive, 0)

    def test_repair_matches_exhaustive_block_orders(self):
        cuts = (2, 8, 14, 31, 39)
        costs = {a: {b: (a * b + a + b) % 7 - 3 for b in cuts if a != b} for a in cuts}
        successor = dict(zip(cuts, cuts[1:]))
        scores = []
        for order in permutations(cuts[:-1]):
            frontier = cuts[0]
            score = 0
            for head in (*order, cuts[-1]):
                score += costs[frontier].get(head, 0)
                frontier = successor.get(head)
            scores.append(score)
        value, wiring = repair_cuts(cuts, costs)
        self.assertEqual(value, min(scores))
        self.assertEqual(sum(costs[a].get(b, 0) for a, b in wiring), value)

    def test_repeated_route_windows_are_retained(self):
        route = trace("123123121321", 3)
        self.assertGreater(len(route.windows), 6)
        out, _ = scan(route, cap=3, min_gap=1, separation=0, timeout=None)
        self.assertTrue(cover_check(out, "123"))


if __name__ == "__main__":
    unittest.main()
