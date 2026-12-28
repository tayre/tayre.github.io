# A pendant maximum for the mixed-core family

Completed 28 December 2026, continuing the interrupted 22 December review.
**Status: a consequence of established constructions; no novelty claim.**
The argument below is a written proof reviewed within this project, not a Lean
formalization or external peer review.

In plain language, every tree in this particular family can put zero on a leaf
next to the largest label. This settles the leaf-edge question left open by our
earlier center-labeling constructions. It does not settle that question for all
lobsters or prove the Graceful Tree Conjecture.

## Exact statement

For an integer `l>=1`, let `G(1,l)` consist of adjacent centers `c,d`, supports
`A,B` adjacent to `c`, and supports `C,D` adjacent to `d`. Give the supports
respectively `2,3,2l,2l+1` leaves, with no other vertices or edges.

```text
  2 leaves — A                 C — 2l leaves
               \             /
                  c ——— d
               /             \
  3 leaves — B                 D — 2l+1 leaves
```

**Proposition.** For every integer `l>=1`, this tree has a graceful labeling
with `D=4l+11` and a leaf of `D` labeled zero. Thus its largest edge difference
is on a pendant edge. Complementing the labels exchanges those two extrema.

The tree has `4l+12` vertices, diameter five and matching number five. A matching
consists of `cd` and one leaf edge at each support; the five vertices
`{c,A,B,C,D}` cover every edge and certify that no larger matching exists.
Its matching deficiency is therefore `4l+2`, at least six. Removing its leaves
leaves two branching centers, so it is a non-caterpillar lobster in the nightly
study's target class. Membership of that class does not imply mathematical novelty.

## A diameter-four seed

Delete the entire `D` branch and contract `cd`. The resulting tree `R_l` has
center `d`, three supports `A,B,C`, and `s=2l+8` edges. Give it these labels:

| Vertex | Label | Labels of its leaves |
| --- | ---: | --- |
| d | `0` | none |
| A | `1` | `{2l+6,l+3}` |
| B | `s` | `{2,l+4,l+5}` |
| C | `s-1` | `[3,l+2] ∪ [l+6,2l+5]` |

Intervals are inclusive. Each interval at `C` has exactly `l` entries, including
at the boundary `l=1`. In increasing order the vertex labels are the disjoint
blocks

```text
0, 1, 2, [3,l+2], l+3, l+4, l+5,
[l+6,2l+5], 2l+6, 2l+7, 2l+8.
```

They partition `0..s`. The three center edges have differences `1,s,s-1`.
The leaf differences at `A` are `{2l+5,l+2}`, at `B` are
`{2l+6,l+4,l+3}`, and at `C` are `[2,l+1] ∪ [l+5,2l+4]`.
These disjoint blocks partition `1..s`. Hence this is a graceful seed for
every stated parameter, without a solver or an extrapolation from examples.

## Split the center, then restore the star

Add a new vertex `c` adjacent to `d` and label it `s+1`. This supplies the one
new vertex label and edge difference. Move both complete `A` and `B` branches
from `d` to `c`, keeping all labels. Their attachment differences change from
`1,s` to `s,1`, respectively. All other differences remain unchanged. Neither
component contains `c`, so the move preserves treehood. The result `H_l` has
`m=s+1=2l+9` edges, supports `A,B` at `c`, support `C` at `d`, and `d=0`.

Put `t=2l+1`. Increase every label of `H_l` by `t`, attach a new support `D`
to `d`, label `D` by `m+t+1=4l+11`, and attach `t` new leaves to `D` with labels
`0..t-1`. The old labels fill `t..m+t`, the new leaves fill `0..t-1`, and `D`
supplies the final label. Old differences remain `1..m`. The edge `dD` gives
`m+1`, while the new leaf edges give `m+2..m+t+1`.

Thus every required vertex label and edge difference occurs once. The leaf
labeled zero is adjacent to `D=4l+11`, proving the proposition.

For direct implementation, the final labels are:

| Vertex | Label | Labels of its leaves |
| --- | ---: | --- |
| c | `4l+10` | none |
| d | `2l+1` | none |
| A | `2l+2` | `{4l+7,3l+4}` |
| B | `4l+9` | `{2l+3,3l+5,3l+6}` |
| C | `4l+8` | `[2l+4,3l+3] ∪ [3l+7,4l+6]` |
| D | `4l+11` | `[0,2l]` |

The zero is on a leaf, rather than at the center used in the earlier
[prescribed-center alpha obstruction](mixed-core-alpha-tail.md). The claims are
compatible. This proof makes no assertion about every possible zero position,
alpha labelings, or pendant placement in the separate `G(2,l)` family.

## Established methods and attribution

[Mishra–Panigrahi (2010)](https://dml.cz/bitstream/handle/10338.dmlcz/140703/MathBohem_135-2010-3_3.pdf),
*Some new classes of graceful Lobsters obtained from diameter four trees*,
Mathematica Bohemica 135, 257–278, provides the relevant tools on printed p.260.
Lemma 2.4 gives a zero-center labeling for a diameter-four tree of odd center
degree, ordering its neighboring labels by odd, positive-even and zero leaf
counts. For the seed above, the branch order `B,A,C` is odd, even, even and the
neighbor labels are `s,1,s-1`. Lemma 2.3(i) permits moving two components when
their root labels sum to the old and new attachment labels and the receiver is
outside both components. Here `s+1=0+(s+1)`. Both lemmas are attributed there to
Hrnčiar–Haviar (2001). The displayed seed and difference exchange also verify
this specialization directly.

The star restoration is graceful-plus-alpha amalgamation, already used in our
[earlier pendant control](diameter-five-pendant-constructions.md).
[Wu–Lu (2012)](https://combinatorialpress.com/article/ars/Volume%20106/volume-106-paper-20.pdf),
Theorem 3.1, printed pp.239–240, has its ordinary-graceful extension on p.242.
[Bell–Cummins (2019)](https://ajc.maths.uq.edu.au/pdf/75/ajc_v75_p343.pdf), printed
pp.353–354, restates the ordinary result and displays its relabeling before and
within Proposition 4.4. We use the ordinary conclusion; that proposition's
additional gracious-labeling conclusion is unnecessary.

The accessible 2010 and 2019 statements were checked. The 2012 scan is covered
by the [recorded primary-source review](spider-priority-review.md). Original
Hrnčiar–Haviar (2001) and Huang–Kotzig–Rosa (1982) texts remain attribution gaps.
Those gaps do not establish novelty. The result follows from established methods;
a different explicit formula is not a new family theorem.

## Reproduction and verification limits

From `graceful-trees/`, using a new output path:

```sh
python3 -S scripts/check_mixed_core_pendant.py --seconds 10 --output /tmp/mixed-core-pendant.json
```

The [standalone checker](../scripts/check_mixed_core_pendant.py) uses only the
standard library. The [saved evidence](../examples/mixed-core-pendant.json)
contains small complete witnesses, parameters, software version and source hash.
It checks all construction stages and both final complements at
`l=1,2,3,4,5,10,100,1000`, including the 4,012-vertex control. Verification checks
the actual tree, branch counts, vertex and difference permutations, pendant
maximum, and matching/vertex-cover certificates independently of the formula.
Tests also reject altered witnesses and invalid construction traces.

The finite checks validate implementation and transcription. The interval
argument proves the all-parameter statement. No solver infeasibility, new
exhaustive bound, Lean verification or external peer review is claimed.

This closes the specified `G(1,l)` pendant question. The general pendant-maximum
question for non-caterpillar lobsters remains unresolved here. Future candidates
should first be checked against star deletion, the established component-pair
construction and other known control families.
