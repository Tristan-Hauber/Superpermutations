# Distant reconnection experiment

This dependency-free experiment is separate from the Gurobi solver. It was
inspired by [Karl Mielnicki's W-0295 write-up](https://superpermutations.com/w/W-0295):
look for cheaper joins across distant cuts and check the resulting word.
This is a small-order adaptation, not a reproduction of his order-14 search.

```sh
curl -fsSL https://superpermutations.com/w/W-0021/download/text -o w0021.txt
python experiments/distant_reconnection.py w0021.txt --order 7 --cap 5 --min-gap 2
python experiments/distant_reconnection.py w0021.txt --order 7 --cycle-size 7 --passes 3
python -m unittest discover -s experiments -v
```

Each cut lies between consecutive permutation-window starts. A directed
bridge joins the tail before one cut to the head after another. Its cost
difference is the added overlap cost minus the original gap at its source.
A negative-cost cycle of bridges is useful only if it joins the original
blocks into one path. Detached subtours are rejected. Overlapping
permutation windows, including duplicate ones, are retained; untouched
letters within each block are copied exactly. The final string is always
checked for coverage against all permutations, independent of the graph.

With five or seven cuts the search enumerates a *single* directed cycle
of bridge assignments. It skips cycles without a negative edge, because
they cannot shorten the word. It doesn't exhaust disconnected
combinations of cycles, different cut placements outside the bounds,
or all superpermutations. A completed scan is exhaustive only in the
reported neighbourhood. `joined_cycles` counts directed cycle visits
rooted at a negative arc before deduplication and path validation.
`--seconds` gives a soft per-pass limit checked between root arcs.
The cached closing-arc test skips nonnegative totals; `--unpruned` provides
a reference run. `examined_cycles` counts the cycles left after closing-cost
pruning. Optional `--repair` exactly reorders the blocks on each promising
cut support with a subset DP, including disconnected bridge assignments.
That still does not enumerate all possible cut supports.

A positive control uses W-0021 and applies a legal five-cut permutation
at occurrence indices `(346, 2318, 984, 3289, 1865)`. The independent
reconstruction has length 5,933 and contains all 5,040 permutations.
The default search finds a valid length 5,905 word from that control
in one pass. Search did not improve either original 5,905 seed.
