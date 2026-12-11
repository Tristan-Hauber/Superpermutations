# Nested three-cut batching

A three-cut move reorders the two blocks between its three cuts. The move
preserves the original permutation windows when each cut is between consecutive
windows and the new joins have valid suffix/prefix overlaps. Each candidate's
gain is assumed to have been checked by its generator.

Comparing entire footprints, disjoint interval scheduling rejects a valid
family: a second move can sit entirely inside either retained block of the
first. Such an inner move leaves the outer block's endpoints unchanged. A batch
of moves can be composed inside-out, so gains add and no subtour is introduced.
Crossing footprints are not considered.

For an interval of candidate cuts `[i,r)`, either skip cut `i`, or choose a
move whose cuts are `i,j,k`. In the second case add the gain to the optima of
the interior intervals `(i,j)`, `(j,k)` and remaining suffix `(k,r)`;
exclude cuts within the requested coordinate padding of the bounding cuts.
For fixed `i,k`, the best rooted move is independent of `r`. The recurrence
optimizes exactly over the supplied disjoint-or-nested family. It does not
optimize across every possible three-cut batch, record, or superpermutation.

With `m` distinct input cuts and `p` moves, the implementation uses
O(m² + p) memory and O(m³ + p log m) time; this is an experimental tool aimed
at a filtered move pool. The disjoint-only mode is a paired baseline.

```sh
c++ -O3 -std=c++17 nested.cc -o nested
python3 test_nested.py
./nested 14 < moves.txt > chosen.txt
./nested 14 disjoint < moves.txt > disjoint.txt
```

The first argument is a nonnegative spacing guard in the original word's
coordinate system. The input is ten integers per row as documented in the
source; each cut is a pair of original permutation-window start positions.
The tool selects rows; it does not render or verify the resulting word.
The Python control compares both modes to exhaustive enumeration of
compatible subsets on 120 deterministic small pools.
