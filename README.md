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
`--keep-improper-arcs` disables the original two-hop filter. Both the cost
cap and the two-hop filter can restrict which tours are searched; an
optimum on the restricted graph is not a certificate for the unrestricted
problem.

The published [5,905-symbol order-7 word](https://superpermutations.com/w/W-0021)
uses five transitions of cost 4. Its tour is excluded at cap 3 and present
at cap 4, even with the legacy two-hop filter. That does not establish
that cap 4 preserves all possible better tours.
