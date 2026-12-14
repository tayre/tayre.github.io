# Central extremes for the four/five-branch family

Recorded 14 December 2026. **Status: a proved consequence of the existing
construction and standard leaf-pair transfers; no novelty claim.** This is a
written proof reviewed within the project, not a Lean formalization or external
peer review.

In plain language, the two middle vertices can receive zero and the largest
number for every member of this family. Three familiar moves turn our earlier
labeling into the required one while keeping every edge difference. This closes
the specific construction question left in the November notes.

## Exact statement

Let `G(2,l)` have adjacent centers `c,d`, supports `A,B` adjacent to `c`, and
supports `C,D` adjacent to `d`. Give these supports respectively `4,5,2l,2l+1`
pendant leaves, with no other vertices or edges. The tree has `4l+16` vertices
and `q=4l+15` edges.

```text
  4 leaves — A                 C — 2l leaves
               \             /
                  c ——— d
               /             \
  5 leaves — B                 D — 2l+1 leaves
```

**Proposition.** For every integer `l>=2`, `G(2,l)` has an ordinary graceful
labeling with `f(c)=q` and `f(d)=0`. Complementation also gives a labeling with
`f(c)=0` and `f(d)=q`.

The edge with maximum difference is the **central edge `cd`**. This does not
settle the pendant-maximum question, zero placement at every vertex, or any
alpha-labeling classification. It does not increase exhaustive-search coverage.

## The established move

Suppose a gracefully labeled tree has distinct pendant leaves with labels
`x,y` at a support labeled `a`. Let a different vertex, outside those leaves,
have label `b`. If `x+y=a+b`, detach the two leaves from the first support and
attach them to the second, retaining all vertex labels. The graph remains a
tree, and

```text
|b-x| = |a-y|,       |b-y| = |a-x|.
```

The two affected differences are exchanged; every other difference is unchanged.
Thus the new labeling is graceful. This is the leaf case of
[Mishra–Panigrahi (2010), Lemma 2.3(i), printed p.260](https://dml.cz/bitstream/handle/10338.dmlcz/140703/MathBohem_135-2010-3_3.pdf),
which attributes the rule to Hrnčiar–Haviar. Its component formulation requires
the receiving vertex to lie outside both moved components.

[Superdock, arXiv:1403.1564v1, Lemma 2.44, printed p.17](https://arxiv.org/pdf/1403.1564v1)
states the distinct-leaf version with the same attribution. Definition 2.47,
p.18, reserves first-type transfers for consecutive intervals. The pairs below
need not be consecutive; we use the general leaf-pair rule.

## Three transfers prove the proposition

Start with the [proved `G(1,L)` construction](mixed-core-ordinary-center.md),
taking `L=l+1>=3`. It has the same `q` and core labels

```text
c=q, d=0, A=1, B=4, C=2, D=q-3.
```

Its leaf counts are `(2,3;2l+2,2l+3)`. The source formula explicitly puts
`6,7,q-8,q-6` at `D`. It puts `9,q-10` at `C`, as the first and last members
of the intervals `[9,l+8]` and `[3l+6,q-10]`. Apply these moves in order:

| Move | Leaf labels | Leaf sum = support sum | Counts at `A,B;C,D` afterward |
| --- | --- | --- | --- |
| `D → A` | `6,q-8` | `q-2 = (q-3)+1` | `4,3;2l+2,2l+1` |
| `D → B` | `7,q-6` | `q+1 = (q-3)+4` | `4,5;2l+2,2l-1` |
| `C → D` | `9,q-10` | `q-1 = 2+(q-3)` | `4,5;2l,2l+1` |

All six selected labels are distinct: `q>=23` gives
`6<7<9<q-10<q-8<q-6`. None is a core label. The first two pairs are present
at `D` initially and are disjoint; neither move touches the third pair at `C`.
Both `C` intervals are nonempty for `l>=2`. Each receiving support is outside
the moved leaves, so every hypothesis of the transfer rule holds at every step.

The final graph is exactly `G(2,l)`, and its labeling remains graceful. No core
edge or core label changed, so `c=q,d=0`. The complementary labeling `q-f`
preserves all differences and exchanges the two extrema. This proves the
proposition for all the stated parameters, including `l=2`.

## Explicit formula and direct check

For convenient reproduction, all intervals below are inclusive integer intervals.
Keep the core labels above and assign these leaf labels:

| Support | Leaf labels |
| --- | --- |
| A | `{q-1,q-4,6,q-8}` |
| B | `{q-2,8,q-7,7,q-6}` |
| C | `{3,q-5} ∪ [10,l+8] ∪ [3l+6,q-11]` |
| D | `{5,9,q-10,q-9} ∪ [l+9,3l+5]` |

The counts at `C,D` are `2+(l-1)+(l-1)=2l` and `4+(2l-3)=2l+1`.
The three variable intervals partition `10..4l+4`; the remaining labels are
exactly `0..9` and `4l+5..4l+15`, each once. Thus the vertex labels form the
required bijection.

The actual edge differences give a separate direct check:

| Edges | Differences |
| --- | --- |
| `cd,cA,cB,dC,dD` | `q,q-1,q-4,2,q-3` |
| Leaves at A | `q-2,q-5,5,q-9` |
| Leaves at B | `q-6,4,q-11,3,q-10` |
| Leaves at C | `{1,q-7} ∪ [8,l+6] ∪ [3l+4,q-13]` |
| Leaves at D | `{q-8,q-12,7,6} ∪ [l+7,3l+3]` |

The three variable difference intervals partition `8..4l+2`. The fixed
differences are exactly `1..7` and `4l+3..4l+15`, each once. All intervals are
nonempty for `l>=2`. These disjoint blocks prove directly that every difference
in `1..q` occurs exactly once.

This particular labeling is non-alpha: `d=0` and `B=4` lie in one bipartition
class, while `C=2` lies in the other, preventing separation into low and high
label intervals. This observation does not exclude other alpha labelings of
`G(2,l)`. The earlier alpha exclusion for `G(1,l)` does not transfer automatically.

## Reproduction and limits

The [constructor and independent checker](../scripts/check_mixed_core_transfer.py)
use only the Python standard library. They check the source, each intermediate
tree and the final tree, with finite controls at `l=2,3,4,5,10,100,1000` and both
final complements. The verifier reconstructs the family from adjacency and
checks treehood, the vertex-label permutation, the edge-difference permutation
and the central extrema. These controls validate transcription; the proofs
above establish the statement for every `l>=2`.

From `graceful-trees/`, run:

```sh
python3 -S scripts/check_mixed_core_transfer.py --seconds 10 --output /tmp/mixed-core-transfer.json
```

The output path must not already exist. The
[saved evidence](../examples/mixed-core-transfer.json) records the fixed inputs,
checks and environment. No solver search or random seed is needed.

Ordinary gracefulness of all diameter-five trees was established by
[Hrnčiar–Haviar (2001)](https://doi.org/10.1016/S0012-365X(00)00233-8);
Superdock's Theorem 2.58, printed p.23, gives an abbreviated account. This
note makes the two simultaneous center labels explicit for the stated family.
The original 2001 case proof and the previously identified Mishra–Panigrahi 2007
construction remain uninspected attribution gaps. No priority conclusion follows
from those gaps. The method is established, and the present result is recorded
as a consequence of that method and the existing formula, without a claim of
mathematical novelty, Lean verification or external peer review.
