# Superpermutations

I wrote this code for my Summer Research Project at UQ in the summer of 2019.

This code uses the gurobi optimisation engine to search for the shortest superpermutation for each order. For more about superpermutations, see https://en.wikipedia.org/wiki/Superpermutation

## Running the search

The default remains order 6 with a maximum transition cost of 3. Set
`--order` and `--max-cost` to try another graph. For example:

```sh
python Main --order 5
python Main --order 7 --max-cost 4 --graph-only
python -m unittest -v
```

`--graph-only` prints the graph size without importing Gurobi. Omit it to
run the search (a Gurobi licence sized for the model is required).
`--keep-improper-arcs` disables proper-arc filtering. Both the cost
cap and proper-only filtering can restrict which tours are searched; an
optimum on the restricted graph is not a certificate for the unrestricted
problem.

The published [5,905-symbol order-7 word](https://superpermutations.com/w/W-0021)
uses five transitions of cost 4. Its tour is excluded at cap 3 and present
at cap 4, even with the proper-arc filter. That does not establish
that cap 4 preserves all possible better tours.


## Why the graph builds faster

All source rows are relabelings of the identity row. Generate candidate
moves once and classify each by checking for an intervening permutation
window, rather than looking for a two-hop split at every edge. The
sentinel is used only to start and end the tour; it is not a permutation
that can split an edge. In particular, at full cost cap the solver keeps
genuine cost-`n` proper arcs.

With repeats allowed, an improper edge can be expanded into an
equal-cost walk through intermediate permutations. The existing solver
finds a Hamiltonian path instead, so proper-only mode is still a
restriction. Use `--max-cost=n --keep-improper-arcs` to retain the full
real-permutation overlap graph (replace `n` with the order).
