# Preserve published history when resuming research

Review: 28 December 2026. This records an operational failure and its repair;
it is not a mathematical finding or a solver performance claim.

## Observed failure

The [26 December run](https://github.com/tayre/tayre.github.io/actions/runs/51953931594)
hit the 75-minute job limit after its research, audit, checkpoint upload and
both evidence uploads had completed successfully. Its public dashboard update
also succeeded. This exercised the previously added late-timeout publication
path: a canceled overall run can still leave a complete, published checkpoint.

The [27 December run](https://github.com/tayre/tayre.github.io/actions/runs/52116311939)
completed its research and uploads, but its dashboard job failed. The public
check annotation identifies a rejected history rewrite. Both the raw feed and
the GitHub contents API still held the 26 December snapshot at review time.
The publisher's preservation check worked: it did not replace the public history
with an incompatible sequence.

At source revision `4095cee50f89f03ec581457554019e0fe1c44099`, checkpoint selection
accepted only workflow runs whose overall conclusion was `success`. It therefore
excluded the already published 26 December checkpoint. The exact database
restored on 27 December was not independently accessible, so that source identity
is not claimed as an observed fact. The selection defect and the rejected history
are independently visible in source and public workflow metadata.

Simply admitting canceled runs is insufficient: a newer successful run already
has a checkpoint with incompatible history. The repair must check ancestry
before installing a candidate database.

## Repair and checks

For the `nightly-v1` campaign on `master`, restoration reads the published feed
through authenticated immutable Git objects. Each candidate database must retain
the published sequence of run IDs, start timestamps and stop reasons. This check
runs on the temporary, checksum-verified SQLite database before its atomic
installation. A candidate with incompatible ancestry is rejected; corrupt files,
failed network access and other integrity errors still stop restoration.

A completed canceled, failed or timed-out workflow may supply a checkpoint only
when its attempt-specific job metadata confirms successful research, audit and
checkpoint-upload steps. Existing archive-size, database-size, disk-space,
checksum, campaign and SQLite integrity protections remain in force. If no
retained candidate preserves the published ancestry, the loader reports an error
instead of starting an empty campaign. Candidate downloads are bounded.

The ancestry check does not independently re-audit every stored witness or
recompute all historical counts. The full research audit and the publisher's
exact history comparison retain those responsibilities. The public feed's
reported cloud audit is likewise distinct from an independent local artifact
audit.

Regression tests exercise the observed sequence: a newer successful divergent
checkpoint is refused, then an older published canceled checkpoint with all
required successful steps is restored. Other tests cover a valid newer extension,
missing or reordered ancestry, altered manifest fields, failed audit/checkpoint
steps, corrupt archives, missing evidence, bounded downloads and CLI wiring.

The [small evidence record](../examples/checkpoint-continuity-2026-12-28.json)
preserves the source revision, workflow identities, public annotations, audit
scope and validation results. Hosted recovery remains pending until a run of the
repaired code restores a compatible checkpoint and publishes an extension of the
existing feed. A passing local fixture is not that hosted recovery.

## Remaining limits

The official full-artifact download endpoint returned HTTP 401 without authorized
artifact credentials. No full checkpoint, nightly witness or certificate was
downloaded or independently re-audited in this review. The complete archives
remain listed; neither their loss nor their recovery is asserted. Incompatible
run archives are preserved, not merged automatically into the authoritative
campaign. Any later recovery must reconcile their inputs and attempts explicitly.

Earlier 17, 20, 23 and 25 December runs also hit the job limit before preserving
a usable checkpoint. The 22 December working review had already identified the
first two. The ancestry repair does not fix that separate finalization bottleneck.
Auditing and archiving the growing cumulative database need a bounded storage
design; increasing a size limit alone would not solve this timing problem.

The published checkpoint archive is 876,074,150 bytes, about 81.6% of the existing
1 GiB download bound. Its expanded database size was unavailable. The nightly
60-minute research budget, 75-minute job limit, schedule and solver defaults are
unchanged. The next review should first verify hosted ancestry recovery, then
address cumulative audit/archive costs with measured evidence.
