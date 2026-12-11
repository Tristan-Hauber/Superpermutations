# Crossing three-cut batches

`crossing.cc` reads the same weighted moves as `nested.cc`, with columns
`gain x0 x1 y0 y1 z0 z1 new_cost_xy new_cost_yz new_cost_zx`.
The three cuts replace the original outgoing joins by a forward rotation
of their destinations. The candidate generator must already have checked
the new overlaps and that every original cut is between consecutive
permutation windows. This selector does not render or verify the word.

The solver uses each cut at most once and keeps a single path through all
retained pieces. It does not exclude moves simply because their spans
cross. For an additional three-cut move on an already connected path,
the forward rotation keeps the path connected precisely when the three
tails occur in that cyclic order on the current path. Traversal checks
the invariant after each accepted move. Greedy trials start from the
given seed, the unchanged path, or a sampled subset of the seed, and
try unused moves in descending gain with deterministic shuffled ties.
An initially disconnected seed subset is skipped, not proven impossible.
The reported greedy gain is a feasible solution, not an upper bound.

With zero trials, exact mode enumerates compatible subsets for up to 12
distinct cuts, checks each completed path, and does **not** prune on a
disconnected partial path. A later move can reconnect its cycles.
Exactness is limited to the supplied **positive** three-cut move pool
and spacing guard. It is not an optimality claim for arbitrary word
rearrangements or for crossing batches that require nonpositive moves.

```sh
c++ -std=c++17 -O3 -Wall -Wextra crossing.cc -o crossing
python3 test_crossing.py
./crossing 14 8 nested-seed.txt < moves.txt > crossing-batch.txt
```

The nine-cut fixture checks that an invalid pair can be repaired by a
third move. It independently renders the result and checks all 120
permutations at order five.
