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


## Full-overlap and admissible suffix bound (25 December 2026)

`recut-bound.cpp` is a separate experimental version; the earlier five-symbol implementation is retained for comparison. Run in the same scratch directory:

```sh
python3 /path/to/check_overlap.py
g++ -O3 -Wall -Wextra -std=c++17 /path/to/recut-bound.cpp -o recut-bound
./recut-bound 6 plain     # exact prefix DP, no suffix bound
cp found.txt witness-plain.txt
./recut-bound 6           # same model and orders, admissible suffix bound
cp found.txt witness-bound.txt
python3 /path/to/verify.py witness-plain.txt witness-bound.txt reference-recut.txt known-recut.txt
```

### Exact scope

The independent Python checker enumerates the cyclic valid 8-symbol windows of each trail. They partition all 40,320 permutations across the 16 trails. Every permitted cut is a valid-window start, with the preceding gap g in {1,2,3}. Its piece length is R+8-g for cyclic length R, its prefix begins at the cut, and its k-symbol suffix begins at cut+8-g-k (modulo R). Overlap of at least eight between distinct trails would put the destination's first permutation in both cyclic window sets, which is impossible. The checker explicitly intersects all permitted 7-symbol suffix/prefix sets across distinct trails, with zero matches; 92 directed pairs admit six-symbol joins. Thus six, not five, suffices for full overlaps on this fixture. This does not establish a six-symbol cap on arbitrary fixtures or split trails.

For cap c, the join charge is c minus the longest overlap, the opening charge is 3-g, and the constant base is 46,149-15(c-5). At c=6 the 46,173 target is an extra-cost budget of 39. The opening charge does not depend on the predecessor. For each adjacent trail pair i,j define L(i,j) as the minimum join charge plus j's opening charge over all independent cuts of i and j. Every feasible continuation pays at least each L(i,j), even if the independently minimising cuts disagree. Summing those minima over the unvisited suffix (including the boundary from the last visited trail) gives an admissible lower bound. For orders sharing a prefix, use the cheapest current prefix DP state plus the minimum such suffix bound over the group. Prune only when strictly above the budget; ties remain eligible. This is exact within the stated fixed-order/one-piece-per-trail model.

### Paired results

Both runs enumerated the same 182,513 orders, with the known winning order absent. Both excluded 182,511 and reached two ties of length 46,173, no shorter word. Independent direct-window verification of both emitted witnesses found 40,320 distinct permutations and 56 repeats; both witnesses are byte-identical, with SHA-256 (excluding newline) `4077d83a2f9b8e2ffeaa73d9a53947a443f3cd168b9af42ada27f2e03e85aa58`.

| Metric | Prefix reuse only | With suffix bound |
|---|---:|---:|
| Exact DP transitions, single exchanges | 5,064 | 1,843 |
| Exact DP transitions, two-exchange neighborhood | 720,534 | 49,768 |
| Full search elapsed seconds, illustrative single run | 43.09 | 3.84 |

The full search uses 93.09% fewer exact DP transitions. Times exclude shared initialisation and include suffix-array construction; this is one sequential run, not a statistical timing claim. Literal string overlap controls compare the packed transition against direct enumeration on three trail pairs; a negative-offset encoding regression tests wraparound at all 16 rings. The source uses signed modulo arithmetic to handle cuts near the cyclic boundary. The bound is proved for the stated model, not a global lower bound. No new record. Next test: ways of splitting trails or changing the neighborhood while retaining independent coverage and proof-safe pruning.
