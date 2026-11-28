# Ordinary center-zero labelings of the mixed-core family

Recorded 28 November 2026. **Status: independently reviewed explicit
construction and elementary proof; priority unestablished, no novelty claim.**
The independent reviews were within this project. This is a written proof,
not a Lean formalization or an externally peer-reviewed result.

## Statement and scope

Let `G(1,l)` have adjacent centers `c,d`. Attach supports `A,B` to `c` and
supports `C,D` to `d`, with respectively `2,3,2l,2l+1` pendant leaves. There
are no other vertices or edges. Thus the tree has `4l+12` vertices and
`q=4l+11` edges.

```text
  2 leaves — A                 C — 2l leaves
               \             /
                  c ——— d
               /             \
  3 leaves — B                 D — 2l+1 leaves
```

**Theorem.** For every integer `l>=3`, this tree has a graceful labeling with
`f(d)=0` and `f(c)=q`.

A graceful labeling assigns the vertex labels `0..q` bijectively and induces
the edge differences `1..q` bijectively. The formula below settles the specific
ordinary center-zero question left after the
[alpha obstruction for every `l>=5`](mixed-core-alpha-tail.md). The extra alpha
condition is not imposed: the labels of the two bipartition classes interleave.

The edge of difference `q` is the **central edge `cd`**. It is not a pendant
edge. Complementing all labels, `f'(v)=q-f(v)`, preserves every edge difference
and instead gives `f'(c)=0`. Consequently either center can receive zero in
this family, using different labelings. No claim of zero placement at every
vertex, or of a construction for every diameter-five tree, is made here.

## The labeling

All intervals are inclusive intervals of integers. Assign the following core
and leaf labels; their order among leaves at the same support is immaterial.

| Vertex | Label | Labels of its pendant leaves |
| --- | ---: | --- |
| c | `4l+11` | none |
| d | `0` | none |
| A | `1` | `4l+10, 4l+7` |
| B | `4` | `4l+9, 8, 4l+4` |
| C | `2` | `{3,4l+6} ∪ [9,l+7] ∪ [3l+3,4l+1]` |
| D | `4l+8` | `{5,6,7,4l+2,4l+3,4l+5} ∪ [l+8,3l+2]` |

For `l>=3`, all displayed intervals are nonempty. The numbers of leaves at
`C,D` are respectively

```text
2 + (l-1) + (l-1) = 2l,
6 + (2l-5)       = 2l+1.
```

The labels therefore describe exactly the required graph.

## Every vertex label is used exactly once

The labels `0..8` occur once as follows:

| Labels | Vertices |
| --- | --- |
| 0,1,2,3,4 | `d,A,C`, a `C` leaf, `B`, respectively |
| 5,6,7 | three `D` leaves |
| 8 | a `B` leaf |

The three intervals

```text
[9,l+7],   [l+8,3l+2],   [3l+3,4l+1]
```

are consecutive and disjoint, and cover `9..4l+1`. They are assigned to leaves
of `C,D,C`, respectively. Finally, the ten labels `4l+2..4l+11`, in increasing
order, are assigned to

```text
D leaf, D leaf, B leaf, D leaf, C leaf,
A leaf, D,      B leaf, A leaf, c.
```

These blocks are disjoint and together cover `0..q`. Thus the vertex labels are
a bijection, including the required `f(d)=0`.

## Every edge difference is used exactly once

The five internal edges have differences

| Edge | Difference |
| --- | ---: |
| cd | `4l+11` |
| cA | `4l+10` |
| cB | `4l+7` |
| dC | `2` |
| dD | `4l+8` |

The two leaf edges at `A` have differences `4l+9,4l+6`. The three at `B` have
differences `4l+5,4,4l`. These ten edges together supply exactly

```text
{2,4,4l} ∪ [4l+5,4l+11].                            (1)
```

Every `C` leaf has label greater than `f(C)=2`, so subtracting 2 gives its
differences:

```text
{1,4l+4} ∪ [7,l+5] ∪ [3l+1,4l-1].                  (2)
```

Every `D` leaf has label less than `f(D)=4l+8`. Subtracting its label from
`4l+8` gives the differences

```text
{3,5,6,4l+1,4l+2,4l+3} ∪ [l+6,3l].                 (3)
```

The three interval blocks in (2) and (3) are consecutive and disjoint:

```text
[7,l+5],   [l+6,3l],   [3l+1,4l-1].
```

They cover `7..4l-1`. Together with their displayed exceptional differences,
(2) and (3) therefore cover exactly

```text
[1,4l+4] minus {2,4,4l}.
```

There are no repetitions within or between these blocks. Adding (1) completes
`1..q` exactly once. This proves gracefulness for every integer `l>=3`, with
the stated center labels.

## Why this is not an alpha labeling

The bipartition class containing `d` also contains `B`, with label 4. The other
class contains `C`, with label 2. Since `d` has label 0, its class would have
to be the lower class in an alpha labeling, but `4>2` prevents separation.
Thus this explicit construction is non-alpha, including at the smaller
parameters where a different alpha labeling might exist.

For `l>=5`, the
[independently reviewed alpha obstruction](mixed-core-alpha-tail.md) excludes
every alpha labeling with `d=0`. The present construction shows directly that
ordinary graceful labelings with that zero still exist throughout the same
infinite family. These are distinct requirements, and their two conclusions
are consistent.

## Derivation and validation

The construction began with useful core labels from the archived ordinary
`G(1,5)` witness: `c=q,d=0,A=1,B=4,C=2,D=q-3`. For an available leaf label `x`
between 3 and `q-5`, its candidate differences at `C,D` are `x-2` and
`q-3-x`, which sum to `q-5`. When `x,q-1-x` are distinct and both available,
the pair can be assigned to either large support while contributing the same
pair of differences. Self-complementary labels and pairs with an already used
mate are excluded from this observation. Choosing available pairs in intervals
leads to the displayed formula.
The proof above verifies the final construction directly and does not depend
on how it was found.

This pair move is the **standard leaf-pair transfer**, not a new technique:
the pair sum `x+(q-1-x)` equals the support sum `2+(q-3)`. It is a special case
of [Mishra–Panigrahi (2010), Lemma 2.3(i), printed p.260](https://dml.cz/bitstream/handle/10338.dmlcz/140703/MathBohem_135-2010-3_3.pdf),
attributed there to Hrnčiar–Haviar; see also
[Superdock, Lemma 2.44, printed p.17](https://arxiv.org/pdf/1403.1564v1).
An arbitrary pair need not be a consecutive interval, so the narrower
"type-1 transfer" terminology is not assumed here.

Fixed transcription controls at `l=3,4,5,6,7,8,100` independently checked the
actual graph, both permutations, the chosen zero, and failure of the alpha
condition using only the Python standard library. They used no solver or
parameter search. Source, exact inputs, hashes and environment were preserved
in the working archive. Those controls check the implementation of the
formula; the interval partitions prove the statement for all parameters.

The [public evidence record](../examples/mixed-core-ordinary-center.json) and
[standalone constructor and checker](../scripts/check_mixed_core_ordinary.py)
provide reproducible controls without graph or solver dependencies. The public
check also includes `l=1000` and both complements: 16 independently verified
witnesses in total. From
`graceful-trees/`, run:

```sh
python3 -S scripts/check_mixed_core_ordinary.py --seconds 10
```

The command prints a verification summary. To save a separate result, add
`--output /tmp/mixed-core-ordinary.json`; an existing output file is not
overwritten.

## Relation to prior work

Ordinary gracefulness of all diameter-five trees is established by
[Hrnčiar and Haviar (2001)](https://doi.org/10.1016/S0012-365X(00)00233-8);
see also the account in
[Superdock's thesis, arXiv:1403.1564v1](https://arxiv.org/pdf/1403.1564v1),
Theorem 2.58, printed p.23. That passage is an abbreviated account of the older
result, not its original proof. Superdock's own Theorems 4.1–4.5, pp.64–67,
have odd-child hypotheses not satisfied here when rooted at `d`, because `c`
has two children. This is a limit of those sufficient conditions, not evidence
against any other construction. The present note records the specified center
labels explicitly.
The bounded literature review has not verified whether all relevant cases of
the full Hrnčiar–Haviar construction already supply these placements. Thus
neither the formula nor its center-placement consequence is claimed to be new.

The earlier [single-input certificate](mixed-core-alpha-obstruction.md) and
[infinite alpha obstruction](mixed-core-alpha-tail.md) concern the additional
alpha restriction. They remain valid; this ordinary construction resolves the
remaining placement question for this particular family without extending
their negative claims to ordinary gracefulness.
