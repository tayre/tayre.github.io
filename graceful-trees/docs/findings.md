# Mathematical findings

See the [research notes](research-notes.md) for the recent investigation history,
reproduction links, literature limits and next question.

## Mixed-core pendant maximum — recorded 28 December 2026

**Status:** consequence of established constructions; no novelty claim.
For every integer `l>=1`, the tree with branch leaf counts `(2,3;2l,2l+1)`
has a graceful labeling with a leaf labeled zero adjacent to the maximum
`4l+11`. This closes the specific pendant-edge question left by the earlier
central-maximum construction. The general lobster question remains unresolved.

The [explicit formula and written proof](mixed-core-pendant.md) use a
diameter-four seed, a standard whole-component pair move and established star
amalgamation. The independent verifier checks the actual family and every
construction stage, including the `l=1` boundary and a 4,012-vertex control.
The written interval argument proves the universal claim; finite checks validate
its implementation. There is no Lean or external peer-review claim, no new
exhaustive bound and no counterexample to the Graceful Tree Conjecture.

## Second mixed-core center construction — recorded 14 December 2026

**Status:** proved consequence of the earlier construction and standard leaf-pair
transfers; no novelty claim. For the tree with branch leaf counts
`(4,5;2l,2l+1)`, every integer `l>=2` admits a graceful labeling whose two centers
receive `0` and `q=4l+15`. Complementation exchanges those placements.

The [written proof and reproducible evidence](mixed-core-ordinary-center-two.md)
apply three established transfers to the recorded `G(1,l+1)` labeling. Separate
interval partitions verify the resulting formula directly. Independent finite
checks verify 14 final witnesses, including complements, and all 21 intermediate
transfer stages; the largest control has 4,016 vertices. These checks validate
the implementation, while the written argument proves the all-parameter claim.

This closes the specified follow-up construction question. It does not establish
novelty, a pendant maximum, arbitrary zero placement, or greater exhaustive
coverage. No Lean formalization or external peer review is claimed.

## Ordinary center-zero construction — recorded 28 November 2026

**Status:** explicit construction and written elementary proof, independently
reviewed within this project; priority unestablished, no novelty claim.
For the same family with branch leaf counts `(2,3;2l,2l+1)`, every integer
`l>=3` admits a graceful labeling with `d=0` and `c=4l+11`, the maximum label.
Complementing gives zero at `c` instead. The maximum edge is the central edge,
so this does not settle the separate pendant-maximum question.

The [formula, proof and reproducible checks](mixed-core-ordinary-center.md)
partition the vertex labels and edge differences into explicit intervals.
The standalone verifier checks 16 witnesses, including both complements and
a 4,012-vertex example. Those finite checks validate the implementation; the
written interval argument proves the all-parameter statement. No Lean
verification or external peer review is claimed.

This resolves the ordinary center-zero question left by yesterday's alpha
obstruction: throughout the `l>=5` family, ordinary graceful labelings with
`d=0` exist, while alpha labelings with that zero do not. In plain language,
the numbering works when the two groups of vertex labels are allowed to
interleave. Ordinary diameter-five gracefulness was already known; the bounded
literature review has not settled priority for these specified center labels.
This is not a counterexample to the Graceful Tree Conjecture or an increase
in exhaustive coverage.

## Infinite prescribed-center alpha obstruction — recorded 27 November 2026

**Status:** written elementary proof, independently reviewed within this project;
priority unestablished, no novelty claim. Join centers `c,d`, give `c` two supports
with 2 and 3 leaves, and give `d` two supports with `2l` and `2l+1` leaves.
For **every integer `l >= 5`**, this tree has no alpha labeling with `d=0`.
The family has 32, 36, 40, … vertices. A checked 28-vertex example (`l=4`)
does have this placement, so the cutoff cannot be lowered to four.

The [complete proof and reproduction instructions](mixed-core-alpha-tail.md)
extend yesterday's single-tree exclusion to an infinite family. An induction
on small edge differences and a degree-sum identity reduce the argument to
ten short symbolic cases. A separate checker verifies those cases' 100 leaf
partitions and the positive boundary witness; it does not formalize the whole
infinite proof. There is no Lean verification or external peer review of this
result, and older primary-source access gaps still prevent a priority assessment.

In plain language: one especially orderly way of labeling these trees always
fails at the chosen center once the branches are large enough. This closes that
construction route. It does **not** exclude ordinary graceful labelings, disprove
the Graceful Tree Conjecture, or increase the exhaustive-search bound. Ordinary
gracefulness of diameter-five trees is established. The
[28 November construction](mixed-core-ordinary-center.md) now supplies ordinary
`d=0` for every member of this family, resolving that separate question.

## Prescribed-center alpha obstruction — recorded 26 November 2026

**Status:** independently checked finite result; priority unestablished, no
novelty claim. A 32-vertex diameter-five tree with branch leaf counts
`(2,3;10,11)` has a graceful labeling with a specified center zero, but no
**alpha** labeling with that same zero position. Alpha requires the two
bipartition classes to occupy separate label intervals.

The [exact claim, diagram and proof](mixed-core-alpha-obstruction.md) explain
the 14,860 finite cases and their local obstructions. A 52 KB certificate is
independently checked by a standalone Python verifier; an ordinary positive
witness is checked separately. This is a custom finite-domain certificate,
not a Lean proof. The original CP-SAT timeout remains unknown in its archive.

This disproves one proposed alpha construction for the mixed-branch family.
It does not refute the ordinary center-zero property, the pendant-maximum
question, or the Graceful Tree Conjecture. The literature comparison distinguishes
known joint-center placement obstructions, and records unresolved priority gaps.

## Five-edge symmetric spiders — recorded 14 November 2026

**Status, corrected 14 November 2026:** consequence of established constructions;
not claimed as a new theorem. Our explicit formula was obtained on
9 November 2026 and its arithmetic remains universally checked.

**Correction to the earlier assessment.** The initial review found no matching
construction and left novelty unconfirmed. The
[deeper priority review](spider-priority-review.md) now derives the same strong
interior-zero and maximum-edge property using established α-amalgamation and
known hub-zero labelings of symmetric spiders. This positive derivation replaces
the earlier inconclusive assessment. It does not invalidate our formula or its proof.

**Statement.** Let `S(k,5)` consist of a central vertex and `k` disjoint legs,
each five edges long, for any positive integer `k`. For every vertex `v`, there
exists a graceful labeling assigning zero to `v`. This property is called
**0-rotatability**; different choices of `v` may require different labelings.

**Relation to prior work.** Our explicit formula places zero
two edges from the center and the maximum label `5k` at the adjacent vertex
three edges from the center. Complementing labels supplies zero at depth three.
Permuting equal legs covers every vertex at these depths. Rofa's Corollary 2
covers depths zero, one, four and five for proper spiders; the one- and two-leg
path cases use known path results. For `k >= 3`, the same interior-extreme property
also follows by amalgamating a fixed α-labeled ten-edge path with a known hub-zero
labeling of `S(k−2,5)`. The review gives the complete derivation and locates the
underlying construction in Wu–Lu (2012) and Bell–Cummins (2019).

Our formula has hub label one; the prior-construction route has hub label four.
The priority of the particular formula is not established, but a different formula
is not evidence that the resulting family theorem is new. Ordinary gracefulness
of these trees was already known as well.

**Verification.** Lean checks the exact vertex-label and actual adjacent
edge-difference permutations for every positive `k`, including the interior
extremes and complementation. The full graph-level corollary also uses the written
graph argument and Rofa's theorem. Treehood, leg permutation, the Python code and
Rofa's theorem are outside this formalization. Separately, 270 five-edge witnesses
and 68 four-edge controls were independently verified, with the largest input
having 50,001 vertices. Those finite checks validate instances and implementation;
the universal conclusion comes from the proof.

**Research significance and limits.** This is an infinite-family structural
result, separate from the nightly exhaustive-search bound. It neither proves the
Graceful Tree Conjecture nor improves the general exhaustive bound. The retained
contribution is an explicit implementation, proof and formal arithmetic
verification of a consequence of established constructions. Historical experiments
and evidence archives are preserved as records of the work, not claims of priority.

**Next action.** Check further construction targets against existing amalgamation,
path-labeling and subdivision results before treating them as open. Any future
novelty claim needs a precise statement that is not already implied by those
methods, followed by specialist review.

Evidence: [priority review and prior-work derivation](spider-priority-review.md),
[complete formula proof](spider_formula_five.md),
[Lean source](../formal/Graceful/FiveSpider.lean),
[validation record](validation.md#five-edge-spider-construction--9-november-2026),
[formal audit](../examples/five-spider-proof.json), and
[reproducible evidence archive](../examples/five-spider-evidence.zip).

## Seven-edge symmetric spiders — recorded 15 November 2026

**Status:** consequence of established constructions; no novelty claim. For every
positive `k`, every vertex of the equal-seven-edge-leg spider `S(k,7)` can receive
zero in a graceful labeling. More precisely, for each even depth `0,2,4,6` on a
chosen leg, a labeling puts zero there and the maximum `7k` at the next depth.
Complementation supplies the odd depths.

Two explicit α-labeled fourteen-edge path seeds, combined with the established
ordinary-graceful-plus-α amalgamation, supply the interior pairs. Known hub-zero
labelings and a seven-edge endpoint seed supply the outer pairs. The
[complete derivation and reproduction instructions](seven-spider-amalgamation.md)
include the one- and two-leg cases, interval and difference proofs, and precise
primary-source references. This is a construction consequence removed from the
project's proposed new-result targets, not a new discovery or an improved
exhaustive-search bound. The note does not claim Lean verification.

## Diameter-five pendant control family — recorded 23 November 2026

**Status:** consequence of established constructions; no novelty claim. Join
two centers, give them two and three star branches respectively, and put `b`
leaves on every branch support. For every `b >= 1`, this tree has a graceful
labeling with a pendant maximum. For `b >= 2` its matching deficiency is
`5b-5`, so it belongs to the focused study's target while already being covered
by known methods.

The [proof, primary references and reproduction instructions](diameter-five-pendant-constructions.md)
combine the established delta construction with star amalgamation. This closes
a proposed construction gap for that uniform family; the broader pendant
question remains unresolved. The saved 17-vertex example and 408 finite witness
checks validate the implementation. They do not raise the exhaustive bound.
The [separate audit](../examples/diameter-five-pendant-independent-audit.json)
checks the saved example's structure, labeling and matching certificate without
importing the constructor or the project verifier.

The [24 November fixed-core follow-up](fixed-core-pendant-control.md) records
a nonuniform 20-vertex seed and its standard star extensions. It is another
known-construction control, with no novelty claim; the original timed-out
attempt remains unknown and is retained alongside the verified follow-up.
