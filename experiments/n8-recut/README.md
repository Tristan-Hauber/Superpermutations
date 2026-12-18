# Order-8 trail-recut replay

This is a standalone research regression, not a change to the main Gurobi solver. It reuses exact dynamic-programming states for common order prefixes and tests up to two adjacent-block exchanges, including exchanges that touch either endpoint. The result matches the known order-8 record without seeding the search with the winning order. It does not improve the global upper or lower bound.

## Reproduce

Run from a scratch directory. Fetch the six fixture files listed below from [Tholsh's pinned order-8 example](https://github.com/Tholsh/superpermutation_study/tree/3eae59b061867617a3db4aaf007d047a88ecf557/data/n8/46173/examples/n8). These upstream inputs and outputs are not checked into this PR.

```sh
url=https://raw.githubusercontent.com/Tholsh/superpermutation_study/3eae59b061867617a3db4aaf007d047a88ecf557/data/n8/46173/examples/n8
for f in base.txt base.tsv reference.plan solution.plan reference.txt solution.txt; do
    curl -fsS "$url/$f" -o "$f" || exit 1
done
g++ -O3 -Wall -Wextra -std=c++17 /path/to/recut-batch.cpp -o recut-batch
./recut-batch
python3 /path/to/verify.py reference.txt solution.txt reference-recut.txt known-recut.txt found.txt
```

The known order is scored only as a positive control, not inserted into the search. The direct window verifier checks all 40,320 permutations. Measured first run: 680 single swaps, 9,120 computed states without prefix reuse vs 4,374 with prefix reuse, same one qualifying order; 0.339 vs 0.183 seconds, one measurement. Search over 182,513 distinct orders within two exchanges: 182,511 cannot reach 46,173 under this model; two can, and the best is 46,173. The known winning order is not in that set. The emitted 46,173 word covers all permutations with 56 repeats and selects an alternate trail order relative to the fixture plans.

## Scope and exactness

For each fixed order of the 16 cyclic trails, retain one piece per trail, with cuts at permutation boundaries and gap 1–3. For a given pair of five-symbol ends, retain the cheapest cut: its prefix determines the cost of joining from the previous piece, its suffix determines the next join, and opening cost is 3 minus the preceding gap. The model uses longest suffix-prefix overlap of at most five, charging 5 minus that overlap. The constant length base is 46,149 letters. This restriction is the published fixture's scoring model, not a claim about arbitrary words or trails.

The dynamic program tracks the cheapest path to each ending cut; the transition needs only the preceding suffix and next prefix. Any orders sharing a prefix therefore have identical states for that prefix. All future increments are nonnegative, so a prefix whose minimum is already above the target 24 can exclude all its extensions. Neither the duplicate-state reduction nor the prefix cutoff assumes crossing moves commute. The finite result is not a lower bound on orders outside this neighborhood, on independently split trails, or on superpermutations in general.
\n