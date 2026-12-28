# Research notes

Published 29 November 2026. These notes summarize the completed investigations
of 26–28 November; they do not describe a new experiment run.

The recent result is a distinction between ordinary graceful labelings and
alpha labelings for one infinite family. For its members with 32, 36, 40, …
vertices, ordinary labelings with a chosen center zero exist, while the extra
alpha condition makes that placement impossible. The proofs and reproducible
evidence are linked below. Priority remains unestablished: no novelty claim
is made.

## The family and the question

Join two centers `c,d`. Attach supports `A,B` to `c` and `C,D` to `d`. Give
the supports respectively `2,3,2l,2l+1` leaves, with no other vertices or edges.
Call this tree `G(1,l)`. It has `4l+12` vertices and `q=4l+11` edges.

```text
  2 leaves — A                 C — 2l leaves
               \             /
                  c ——— d
               /             \
  3 leaves — B                 D — 2l+1 leaves
```

A graceful labeling uses every vertex label `0..q` and every edge difference
`1..q` exactly once. An **alpha labeling** additionally puts the two bipartition
classes into separate low and high label ranges. The question was whether a
labeling could give the specified center `d` the label zero.

## Completed investigations

| Date | Precise result | Evidence and scope |
| --- | --- | --- |
| 26 November | `G(1,5)`, with 32 vertices, has an ordinary graceful labeling with `d=0`, but no alpha labeling with `d=0`. | A [finite certificate](mixed-core-alpha-obstruction.md) covers all 14,860 cases in the reduced domain. The ordinary positive witness is checked separately. The earlier solver timeout remains unknown. |
| 27 November | For every integer `l>=5`, `G(1,l)` has no alpha labeling with `d=0`. | A [written proof](mixed-core-alpha-tail.md) uses a degree-sum identity, induction and ten remaining symbolic cases. A checker verifies the finite table and a positive `l=4` boundary witness; it does not formalize the whole infinite proof. |
| 28 November | For every integer `l>=3`, `G(1,l)` has an ordinary graceful labeling with `d=0,c=q`. | An [explicit formula and interval proof](mixed-core-ordinary-center.md) establish the label and difference permutations for all parameters. Complementation gives `c=0,d=q` in a different labeling. |

For `l>=5`, these results establish both sides of the distinction: ordinary
graceful labelings with `d=0` exist, but alpha labelings with that zero do not.
The successful formula lets the labels of the two bipartition classes interleave.
It also labels the family directly, without a solver search.

The ordinary formula puts the maximum difference on the **central edge**.
It does not settle the pendant-maximum question or establish zero placement
at every vertex.
None of these results is a counterexample to the Graceful Tree Conjecture or
an increase in general exhaustive coverage.

## What was checked

The finite 32-vertex exclusion has a custom certificate checked by a standalone
program. The two infinite statements have written elementary proofs reviewed
within this project, including separate AI-assisted checks. They have not had
external peer review and are not Lean-formalized. Successful CI checks of the
project's existing Lean files do not establish formal verification of these
new arguments.

For the ordinary formula, the public checks verify 16 witnesses on eight
parameters, including both complements and a 4,012-vertex tree. They check the
actual graph, tree structure, vertex labels, edge differences and center labels.
Those finite checks validate the implementation; the interval proof supplies
the universal conclusion. The latest local validation passed 35 relevant tests,
and the associated GitHub test workflow passed.

From `graceful-trees/`, with Python 3.11 or later, run the independent checks:

```sh
python3 -S scripts/check_mixed_core_alpha.py
python3 -S scripts/check_mixed_core_alpha_tail.py
python3 -S scripts/check_mixed_core_ordinary.py --seconds 10
```

The small public evidence consists of the
[32-vertex input and witness](../examples/mixed-core-alpha-obstruction.json),
[compressed finite certificate](../examples/mixed-core-alpha-certificate.json.gz),
[alpha proof's finite supporting cases](../examples/mixed-core-alpha-tail.json),
and [ordinary construction witnesses and provenance](../examples/mixed-core-ordinary-center.json).
The proof notes give the full reproduction instructions and verification limits.

## Literature and priority

Ordinary gracefulness of diameter-five trees was already established by
[Hrnčiar–Haviar (2001)](https://doi.org/10.1016/S0012-365X(00)00233-8).
The present construction records particular center labels. The bounded review
has not determined whether all relevant cases of the original construction
already supply those placements; its full case proof was unavailable.

The pair move used to derive our formula is established mathematics. For large
supports with labels `2` and `q-3`, an available distinct leaf pair with labels
`x,q-1-x` has the same sum as the support labels. Moving that pair between
the supports preserves its two differences. This is the standard leaf-pair
transfer in [Mishra–Panigrahi (2010), Lemma 2.3(i), p.260](https://dml.cz/bitstream/handle/10338.dmlcz/140703/MathBohem_135-2010-3_3.pdf),
also stated in [Superdock, arXiv:1403.1564v1, Lemma 2.44, p.17](https://arxiv.org/pdf/1403.1564v1),
and attributed there to Hrnčiar–Haviar. The transfer rule is not a new technique.

The alpha proof note compares the precise claim against balanced-lobster
constructions, known joint-center placement obstructions and conditional leaf
insertion. Original Huang–Kotzig–Rosa (1982) and Mishra–Panigrahi (2007) texts
remain gaps in that priority review. Search misses and different formulas do
not establish novelty.

The earlier five- and seven-edge symmetric-spider results are already classified
as consequences of established constructions. See the
[spider priority correction](spider-priority-review.md) and
[seven-edge derivation](seven-spider-amalgamation.md). They should not be
presented as new theorems.

## Nightly evidence reviewed on 28 November

The [last reviewed nightly run](https://github.com/tayre/tayre.github.io/actions/runs/46161000136)
completed successfully. Its public feed passed `site/data.mjs`'s `validateFeed`
and 293 metadata consistency checks. It reports a passed cloud audit, with no
unrestricted infeasible trees or errors. That reported audit is distinct from
our independent review of the public metadata.

The [full results artifact](https://github.com/tayre/tayre.github.io/actions/runs/46161000136/artifacts/15272133029)
required authentication and was not downloaded. Individual nightly witnesses,
restricted proof certificates and benchmark pairs were therefore not independently
re-audited in that review. No mathematical claim here relies on those inaccessible
records: the family proofs and small supporting evidence are public separately.

## Operational follow-up — 7 December

The 29 November workflow's check annotation
confirmed that it exceeded the 75-minute job limit after research, auditing,
checkpoint preservation and full-evidence upload. Public metadata packaging was
skipped. Later runs published successfully, including
[the run reviewed on 7 December](https://github.com/tayre/tayre.github.io/actions/runs/47904364860).

The [publication workflow](public-dashboard.md#unattended-publication) now saves
compact audited metadata before the full archive, retains the checkpoint-first
order, and reduces the full archive's compression level. Publication requires a
successful audit and both artifacts, even after a late job failure. The research
budget and job limit are unchanged. Hosted recovery under the revised workflow
still needs confirmation; this is an operational repair, not a mathematical
finding or a measured solver speedup.

## Follow-up resolved — 14 December

For branch leaf counts `(4,5;2l,2l+1)`, the two centers can simultaneously
receive `0` and `q=4l+15` for every integer `l>=2`, including the previously
proposed range `l>=3`. The [proof and reproduction notes](mixed-core-ordinary-center-two.md)
give three standard leaf-pair transfers from the earlier formula and a separate
direct interval proof. Fourteen finite witnesses and all intermediate transfers
were independently checked; those checks validate transcription rather than
establishing the universal claim by extrapolation.

This is a consequence of known methods and the existing construction, with no
claim of novelty, Lean verification or external peer review. Its maximum edge
is central, so the separate pendant-maximum question remains open here.

## Pendant question resolved — 28 December

The tree with branch leaf counts `(2,3;2l,2l+1)` admits a graceful labeling
whose largest difference lies on a leaf edge, for **every integer `l>=1`**.
The [proof, complete formula and checker](mixed-core-pendant.md) finish the
investigation begun on 22 December. They remove this particular family from
the unresolved placement targets.

The construction starts with a known type of diameter-four labeling, moves
two whole branches using the established component-transfer rule, then restores
a star. The proof checks every label and difference by interval partitions.
Finite controls independently check the actual graphs and all construction
stages. This is a consequence of established methods, without a novelty claim,
Lean formalization or external peer review. It does not resolve the broader
lobster question or increase exhaustive coverage.

## Next question

The [28 December continuity review](checkpoint-continuity.md) found that a
published late-canceled run's checkpoint was excluded by the next restoration.
The next dashboard publication was correctly rejected for incompatible history.
The loader now requires candidate ancestry to preserve the published prefix and
admits a late-canceled checkpoint only after confirming its successful research,
audit and upload steps. Local regression tests cover this recovery path; hosted
recovery is pending. Separate timeouts during cumulative auditing and checkpoint
preservation still need attention.

The [14 December checkpoint diagnosis](validation.md#checkpoint-database-cap--14-december-2026)
found the retained database just beyond the loader's 4 GiB bound. The bound is
now 8 GiB, with integrity and disk-space checks retained. The short recovery run
passed restoration, research, audit, uploads and publication on 14 December.
The validated public feed preserves the complete prior history. This confirms
operational recovery; its reported cloud audit was not independently repeated
against the full artifact locally. The nightly budget remains 60 minutes.

Check the next full nightly run and plan bounded archival storage before the
cumulative ledger reaches its next storage limit.
The broader pendant-maximum question still needs structural evidence beyond
the central-maximum constructions and the now resolved `G(1,l)` pendant family.
Keep known-class controls separate from inputs for which the proposed placement
remains unsettled.

For future reviews, keep exact statements, proof status, verification scope
and priority assessments separate. The [findings ledger](findings.md) records
material conclusions; [the investigation procedure](automated-investigation.md)
describes the bounded review process.
